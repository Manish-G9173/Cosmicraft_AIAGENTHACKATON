"""Deterministic extraction of explicitly printed crop-policy metadata."""

from __future__ import annotations

import re
from datetime import date, datetime
from typing import Any

MONTHS = {
    name.casefold(): number
    for number, names in enumerate(
        (
            ("jan", "january"), ("feb", "february"), ("mar", "march"),
            ("apr", "april"), ("may",), ("jun", "june"),
            ("jul", "july"), ("aug", "august"), ("sep", "sept", "september"),
            ("oct", "october"), ("nov", "november"), ("dec", "december"),
        ),
        start=1,
    )
    for name in names
}


def _parse_date_token(token: str) -> str | None:
    value = token.strip(" .,:;()[]")
    for fmt in ("%Y-%m-%d", "%Y/%m/%d", "%d-%m-%Y", "%d/%m/%Y", "%d.%m.%Y"):
        try:
            return datetime.strptime(value, fmt).date().isoformat()
        except ValueError:
            pass

    named = re.fullmatch(r"(\d{1,2})\s+([A-Za-z]+)\.?\s+(\d{4})", value)
    if named:
        month = MONTHS.get(named.group(2).casefold())
        if month:
            try:
                return date(int(named.group(3)), month, int(named.group(1))).isoformat()
            except ValueError:
                return None
    return None


def _dates_from_line(line: str) -> list[str]:
    date_pattern = re.compile(
        r"\b(?:\d{4}[-/]\d{1,2}[-/]\d{1,2}|\d{1,2}[./-]\d{1,2}[./-]\d{4}|"
        r"\d{1,2}\s+[A-Za-z]{3,9}\.?\s+\d{4})\b"
    )
    dates = []
    for match in date_pattern.finditer(line):
        parsed = _parse_date_token(match.group())
        if parsed and parsed not in dates:
            dates.append(parsed)
    return dates


def _money_amount(value: str) -> float | None:
    cleaned = re.sub(r"[^\d.]", "", value)
    try:
        amount = float(cleaned)
    except ValueError:
        return None
    return amount if amount >= 0 else None


def _metadata_lines(text: str, pattern: str, limit: int = 3) -> list[str]:
    lines: list[str] = []
    for raw in text.splitlines():
        line = re.sub(r"^\s*[•●▪*\-]+\s*", "", raw).strip()
        if line and re.search(pattern, line, flags=re.IGNORECASE):
            if line not in lines:
                lines.append(line[:300])
        if len(lines) >= limit:
            break
    return lines


def parse_policy_metadata_from_text(
    text: str, fallback_crop: str | None = None
) -> dict[str, Any]:
    """Extract only policy facts explicitly present in text; never synthesize clauses."""
    source = text or ""
    policy_number_match = re.search(
        r"(?im)^\s*(?:policy\s*(?:number|no\.?|#)|policy\s*id)\s*[:#-]\s*([^|\n\r]+)",
        source,
    )
    policy_number = policy_number_match.group(1).strip(" .;,") if policy_number_match else None

    if re.search(r"\b(?:PMFBY|Pradhan\s+Mantri\s+Fasal\s+Bima\s+Yojana)\b", source, re.I):
        scheme_name = "PMFBY"
    elif re.search(r"\b(?:RWBCIS|Restructured\s+Weather\s+Based\s+Crop\s+Insurance)\b", source, re.I):
        scheme_name = "RWBCIS"
    elif re.search(r"\b(?:crop\s+insurance|insurance\s+policy|policy\s+schedule)\b", source, re.I):
        scheme_name = "Generic Crop Insurance"
    else:
        scheme_name = "Generic Crop Insurance"

    hours_match = re.search(
        r"(?i)(?:intimat\w*|report\w*|notifi\w*|claim\s+window)[^\n\r]{0,100}?"
        r"(\d{1,3}(?:\.\d+)?)\s*(hours?|hrs?|days?)\b",
        source,
    )
    intimation_window_hours: int | None = None
    if hours_match:
        amount = float(hours_match.group(1))
        unit = hours_match.group(2).casefold()
        converted = amount * 24 if unit.startswith("day") else amount
        if converted.is_integer() and 1 <= converted <= 24 * 365:
            intimation_window_hours = int(converted)

    coverage_start_date = None
    coverage_end_date = None
    for line in source.splitlines():
        if re.search(r"coverage|policy\s+period|validity|insurance\s+period", line, re.I):
            dates = _dates_from_line(line)
            if len(dates) >= 2:
                coverage_start_date, coverage_end_date = dates[:2]
                break
    if not coverage_start_date:
        for match in re.finditer(
            r"(?im)^\s*(?:from|effective\s+from)\s+([^\n]{5,45}?)\s+(?:to|through|until|till)\s+([^\n]{5,45})",
            source,
        ):
            starts, ends = _dates_from_line(match.group(1)), _dates_from_line(match.group(2))
            if starts and ends:
                coverage_start_date, coverage_end_date = starts[0], ends[0]
                break

    sum_insured_inr = None
    sum_match = re.search(
        r"(?i)(?:sum\s+insured|insured\s+amount|sum\s+assured)\s*[:#-]?\s*"
        r"(?:INR|Rs\.?|₹)?\s*([\d,]+(?:\.\d{1,2})?)",
        source,
    )
    if sum_match:
        sum_insured_inr = _money_amount(sum_match.group(1))

    crop_match = re.search(r"(?im)^\s*crop(?:\s+name)?\s*[:#-]\s*([^|\n\r,]+)", source)
    crop_name = crop_match.group(1).strip(" .;") if crop_match else fallback_crop
    season_match = re.search(r"(?im)^\s*season\s*[:#-]\s*([^|\n\r]+)", source)
    season = season_match.group(1).strip(" .;") if season_match else None
    insured_area_match = re.search(
        r"(?im)^\s*(?:insured\s+area|land\s+area|parcel\s+area)\s*[:#-]\s*"
        r"([\d,.]+)\s*(?:ha|hectares?)\b",
        source,
    )
    insured_area_hectares = (
        _money_amount(insured_area_match.group(1)) if insured_area_match else None
    )

    return {
        "scheme_name": scheme_name,
        "policy_number": policy_number,
        "intimation_window_hours": intimation_window_hours,
        "coverage_start_date": coverage_start_date,
        "coverage_end_date": coverage_end_date,
        "sum_insured_inr": sum_insured_inr,
        "coverage_risks": _metadata_lines(
            source,
            r"\b(?:covers?|covered|coverage(?!\s*(?:period|dates|start|end|from|until)\b)|insured\s+against)\b",
        ),
        "exclusions": _metadata_lines(source, r"\b(?:excludes?|excluded|exclusions?)\b"),
        "crop_name": crop_name,
        "season": season,
        "insured_area_hectares": insured_area_hectares,
    }
