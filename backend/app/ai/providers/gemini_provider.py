"""Google Gemini provider using the official google-genai Interactions API."""

import logging
import base64

from app.ai.providers.base import (
    AIProvider,
    AIProviderError,
    AIQuotaExhaustedError,
    AIResponse,
    AIUnavailableError,
)
from app.core.config import Settings

logger = logging.getLogger(__name__)


class GeminiProvider(AIProvider):
    name = "gemini"
    supports_complex_reasoning = True

    def __init__(self, settings: Settings) -> None:
        self._api_key = (
            settings.gemini_api_key.get_secret_value().strip()
            if settings.gemini_api_key
            else ""
        )
        self._model = settings.gemini_model.strip()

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
            raise AIUnavailableError(
                "Gemini provider is not configured. Set GEMINI_API_KEY and GEMINI_MODEL in backend/.env."
            )

        try:
            from google import genai
        except ImportError as exc:
            raise AIUnavailableError(
                "The 'google-genai' SDK is not installed in the backend environment."
            ) from exc

        try:
            client = genai.Client(
                api_key=self._api_key,
                http_options={"timeout": 45_000},
            )
            kwargs: dict = {
                "model": self._model,
                "input": prompt,
            }
            if system_instruction:
                kwargs["system_instruction"] = system_instruction
            if previous_interaction_id:
                kwargs["previous_interaction_id"] = previous_interaction_id

            interaction = client.interactions.create(**kwargs)
            text = getattr(interaction, "output_text", None) or ""
            return AIResponse(
                text=text.strip(),
                provider=self.name,
                model=self._model,
                interaction_id=getattr(interaction, "id", None),
            )
        except Exception as exc:
            msg = str(exc)
            lower = msg.lower()
            if "429" in lower or "quota" in lower or "resource_exhausted" in lower or "rate limit" in lower:
                raise AIQuotaExhaustedError(
                    "Gemini API quota or rate limit was reached. Please wait briefly or check your Google AI Studio quota."
                ) from exc
            if "401" in lower or "403" in lower or "api key" in lower or "unauthenticated" in lower:
                raise AIUnavailableError(
                    "Gemini API authentication failed. Verify GEMINI_API_KEY in backend/.env."
                ) from exc
            logger.warning("Gemini interaction failed: %s", type(exc).__name__)
            raise AIProviderError(f"Gemini request failed: {msg[:240]}") from exc

    def analyze_image(self, image_bytes: bytes, mime_type: str, prompt: str) -> AIResponse:
        """Analyze an uploaded image through Gemini's multimodal Interactions API."""
        if not self.is_configured():
            raise AIUnavailableError("Gemini provider is not configured for photo analysis.")
        if mime_type not in {"image/jpeg", "image/png"}:
            raise AIUnavailableError("Photo analysis supports JPEG and PNG images only.")
        try:
            from google import genai
        except ImportError as exc:
            raise AIUnavailableError("The 'google-genai' SDK is not installed.") from exc

        try:
            client = genai.Client(
                api_key=self._api_key,
                http_options={"timeout": 45_000},
            )
            interaction = client.interactions.create(
                model=self._model,
                input=[
                    {
                        "type": "image",
                        "data": base64.b64encode(image_bytes).decode("ascii"),
                        "mime_type": mime_type,
                    },
                    {"type": "text", "text": prompt},
                ],
            )
            return AIResponse(
                text=(getattr(interaction, "output_text", None) or "").strip(),
                provider=self.name,
                model=self._model,
                interaction_id=getattr(interaction, "id", None),
            )
        except Exception as exc:
            message = str(exc)
            lowered = message.casefold()
            if "429" in lowered or "quota" in lowered or "resource_exhausted" in lowered:
                raise AIQuotaExhaustedError("Gemini photo analysis quota was reached.") from exc
            if "401" in lowered or "403" in lowered or "api key" in lowered or "unauthenticated" in lowered:
                raise AIUnavailableError("Gemini photo analysis authentication failed.") from exc
            logger.warning("Gemini image interaction failed: %s", type(exc).__name__)
            raise AIProviderError(f"Gemini photo analysis failed: {message[:240]}") from exc
