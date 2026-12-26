"""AIProviderFactory managing Gemini primary and optional Groq secondary providers."""

from app.ai.providers.base import (
    AIProvider,
    AIProviderError,
    AIResponse,
    AIUnavailableError,
)
from app.ai.providers.gemini_provider import GeminiProvider
from app.ai.providers.groq_provider import GroqProvider
from app.core.config import Settings


class AIProviderFactory:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.gemini = GeminiProvider(settings)
        self.groq = GroqProvider(settings)

    def get_primary(self) -> AIProvider:
        if self.settings.ai_primary_provider == "groq":
            return self.groq
        return self.gemini

    def get_secondary(self) -> AIProvider | None:
        if self.settings.ai_primary_provider == "gemini" and self.groq.is_configured():
            return self.groq
        if self.settings.ai_primary_provider == "groq" and self.gemini.is_configured():
            return self.gemini
        return None

    def generate(
        self,
        prompt: str,
        *,
        system_instruction: str | None = None,
        requires_complex_reasoning: bool = False,
        previous_interaction_id: str | None = None,
    ) -> AIResponse:
        primary = self.get_primary()
        if requires_complex_reasoning and not primary.supports_complex_reasoning:
            if self.gemini.is_configured():
                primary = self.gemini
            else:
                raise AIUnavailableError(
                    "Complex reasoning requires configured Gemini provider."
                )

        try:
            return primary.generate_text(
                prompt,
                system_instruction=system_instruction,
                previous_interaction_id=previous_interaction_id,
            )
        except AIProviderError:
            # Never silently use a weaker fallback for complex reasoning tasks.
            secondary = self.get_secondary()
            if (
                not requires_complex_reasoning
                and secondary is not None
                and secondary.is_configured()
            ):
                return secondary.generate_text(
                    prompt, system_instruction=system_instruction
                )
            raise
