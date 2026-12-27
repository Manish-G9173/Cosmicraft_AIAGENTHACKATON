"""Gemini plan generation and Python validation for orchestrator tools."""

import json
from typing import Any

from app.ai.tools.registry import TOOL_SPECS
from app.core.config import Settings

PLANNER_INTENTS = {
    "PREPARE_CLAIM",
    "MONITORING",
    "POLICY_ANALYSIS",
    "REJECTION_APPEAL",
    "GENERAL_REQUEST",
}
TOOL_AGENTS = {
    "get_farmer_profile": "orchestrator",
    "get_claim_details": "orchestrator",
    "list_claim_documents": "evidence",
    "analyze_policy": "policy",
    "extract_evidence": "evidence",
    "compare_claim_facts": "evidence",
    "detect_missing_evidence": "evidence",
    "detect_contradictions": "evidence",
    "verify_claim_requirements": "eligibility",
    "calculate_deadline": "monitoring",
    "generate_claim_draft": "claim",
}
REQUIRED_STEPS = {
    "detect_missing_evidence": "Always check for missing evidence before summarizing the claim.",
    "calculate_deadline": "Always check the applicable policy deadline.",
}


def _tool_allow_list() -> list[dict[str, str]]:
    for name, agent in TOOL_AGENTS.items():
        if name not in TOOL_SPECS or agent not in TOOL_SPECS[name].allowed_agents:
            raise RuntimeError(f"Planner tool mapping is not allowed: {name}")
    return [
        {"name": name, "description": TOOL_SPECS[name].description}
        for name in TOOL_AGENTS
    ]


def _request_plan(
    settings: Settings,
    farmer_request: str,
    claim_state: dict[str, Any],
    max_steps: int,
) -> str:
    if not settings.gemini_configured:
        raise ValueError("Gemini API key or model is not configured.")
    from google import genai
    from google.genai import types

    prompt = (
        "Plan the requested claim workflow and prioritize the farmer's request. "
        "Use claim status as context only; never let REJECTED override an explicit request. "
        "Choose tools only from the supplied allow-list. "
        "Do not request status changes or invent tools. Always include detect_missing_evidence and "
        "calculate_deadline. Return only JSON with fields intent and steps. Use exactly one intent from "
        "PREPARE_CLAIM, MONITORING, POLICY_ANALYSIS, REJECTION_APPEAL, GENERAL_REQUEST. "
        "Steps is an ordered array; each step has only tool and reason, like "
        '{"tool":"detect_missing_evidence",'
        '"reason":"Check which evidence is missing."}. '
        f"Use at most {max_steps} steps. Keep reasons short and in English.\n\n"
        f"Farmer request:\n{farmer_request}\n\n"
        f"Claim state:\n{json.dumps(claim_state, ensure_ascii=False)}\n\n"
        f"Tool allow-list:\n{json.dumps(_tool_allow_list(), ensure_ascii=False)}"
    )
    with genai.Client(
        api_key=settings.gemini_api_key.get_secret_value().strip(),
        http_options={"timeout": 20_000},
    ) as client:
        response = client.models.generate_content(
            model=settings.gemini_model.strip(),
            contents=prompt,
            config=types.GenerateContentConfig(
                response_mime_type="application/json",
                temperature=0,
            ),
        )
        return response.text or ""


def _validated_plan(raw_plan: str, max_steps: int) -> tuple[str, list[dict[str, str]]]:
    payload = json.loads(raw_plan)
    if not isinstance(payload, dict) or set(payload) != {"intent", "steps"}:
        raise ValueError("Gemini plan must contain only intent and steps.")
    intent = payload["intent"]
    if not isinstance(intent, str) or intent not in PLANNER_INTENTS:
        raise ValueError("Gemini plan contains an invalid intent.")
    if not isinstance(payload["steps"], list) or not payload["steps"]:
        raise ValueError("Gemini plan must contain at least one step.")

    steps = []
    seen_tools = set()
    for item in payload["steps"]:
        if not isinstance(item, dict) or set(item) != {"tool", "reason"}:
            raise ValueError("Gemini plan steps must contain a tool and reason.")
        tool = item["tool"]
        reason = item["reason"]
        if not isinstance(tool, str) or tool not in TOOL_AGENTS:
            raise ValueError("Gemini plan selected a tool outside the allow-list.")
        if tool in seen_tools:
            raise ValueError("Gemini plan contains a duplicate tool.")
        if not isinstance(reason, str) or not reason.strip() or len(reason.strip()) > 240:
            raise ValueError("Gemini plan contains an invalid reason.")
        agent = TOOL_AGENTS[tool]
        if agent not in TOOL_SPECS[tool].allowed_agents:
            raise ValueError("Gemini plan selected a tool without a permitted agent.")
        steps.append({
            "agent": agent,
            "title": TOOL_SPECS[tool].description,
            "tool": tool,
            "reason": reason.strip(),
        })
        seen_tools.add(tool)

    required = set(REQUIRED_STEPS)
    for tool, reason in REQUIRED_STEPS.items():
        if tool not in seen_tools:
            agent = TOOL_AGENTS[tool]
            steps.append({
                "agent": agent,
                "title": TOOL_SPECS[tool].description,
                "tool": tool,
                "reason": reason,
            })
    budget = max(2, max_steps)
    while len(steps) > budget:
        removable = next(
            (index for index in range(len(steps) - 1, -1, -1)
             if steps[index]["tool"] not in required),
            None,
        )
        if removable is None:
            break
        steps.pop(removable)
    return intent, steps


def build_gemini_plan(
    settings: Settings,
    farmer_request: str,
    claim_state: dict[str, Any],
    max_steps: int,
) -> tuple[str, list[dict[str, str]]]:
    return _validated_plan(
        _request_plan(settings, farmer_request, claim_state, max(2, max_steps)),
        max(2, max_steps),
    )
