"""Provider-independent AI interface and structured error types."""

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Any


class AIProviderError(RuntimeError):
    """Base error for AI provider failures."""


class AIUnavailableError(AIProviderError):
    """Raised when a provider is unconfigured or unreachable."""


class AIQuotaExhaustedError(AIProviderError):
    """Raised when API quota or rate limit is exhausted."""


@dataclass
class AIResponse:
    text: str
    provider: str
    model: str
    interaction_id: str | None = None
    raw_metadata: dict[str, Any] | None = None


class AIProvider(ABC):
    name: str
    supports_complex_reasoning: bool = False

    @abstractmethod
    def is_configured(self) -> bool:
        """Return True when credentials and configurable model ID are ready."""

    @abstractmethod
    def generate_text(
        self,
        prompt: str,
        *,
        system_instruction: str | None = None,
        previous_interaction_id: str | None = None,
    ) -> AIResponse:
        """Generate a text response from the configured model."""
