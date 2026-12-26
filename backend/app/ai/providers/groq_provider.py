"""Optional Groq provider for lightweight conversational/summary tasks only."""

from app.ai.providers.base import (
    AIProvider,
    AIProviderError,
    AIQuotaExhaustedError,
    AIResponse,
    AIUnavailableError,
)
from app.core.config import Settings


class GroqProvider(AIProvider):
    name = "groq"
    supports_complex_reasoning = False  # Never silently downgrade complex policy/agent tasks.

    def __init__(self, settings: Settings) -> None:
        self._api_key = (
            settings.groq_api_key.get_secret_value().strip()
            if settings.groq_api_key
            else ""
        )
        self._model = settings.groq_model.strip()

    def is_configured(self) -> bool:
        return bool(self._api_key and self._model)

    def generate_text(
        self,
        prompt: str,
        *,
        system_instruction: str | None = None,
        previous_interaction_id: str | None = None,
    ) -> AIResponse:
        if not self.is_configured():
            raise AIUnavailableError("Groq provider is not configured.")
        try:
            from groq import Groq
        except ImportError as exc:
            raise AIUnavailableError("Optional 'groq' package is not installed.") from exc

        messages = []
        if system_instruction:
            messages.append({"role": "system", "content": system_instruction})
        messages.append({"role": "user", "content": prompt})

        try:
            client = Groq(api_key=self._api_key)
            resp = client.chat.completions.create(model=self._model, messages=messages)
            text = (resp.choices[0].message.content or "").strip()
            return AIResponse(text=text, provider=self.name, model=self._model)
        except Exception as exc:
            lower = str(exc).lower()
            if "429" in lower or "rate" in lower or "quota" in lower:
                raise AIQuotaExhaustedError("Groq API rate limit/quota reached.") from exc
            raise AIProviderError(f"Groq request failed: {str(exc)[:200]}") from exc
