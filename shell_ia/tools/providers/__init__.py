"""Fábrica e exportação pública dos adaptadores de provedores de LLM."""

from shell_ia.config import Settings
from shell_ia.core.exceptions import ConfigurationError

from .anthropic import AnthropicProvider
from .base import CommandCall, ConversationMessage, LLMProvider, ProviderResult
from .gemini import GeminiProvider
from .openai import OpenAIProvider


def create_provider(settings: Settings) -> LLMProvider:
    """Instancia o adaptador correspondente ao ``LLM_PROVIDER`` configurado.

    Args:
        settings (Settings): Configurações validadas da aplicação.

    Returns:
        LLMProvider: Instância concreta pronta para traduzir intenções em comandos.

    Raises:
        ConfigurationError: Se o provedor configurado não for suportado ou estiver sem chave.
    """
    provider_name = settings.llm_provider
    model = settings.active_model
    api_key = settings.active_api_key

    if provider_name == "gemini":
        if not api_key:
            raise ConfigurationError("GEMINI_API_KEY é obrigatória para o provedor gemini.")
        return GeminiProvider(
            api_key=api_key,
            model=model,
            timeout=settings.llm_timeout,
        )

    if provider_name == "openai":
        return OpenAIProvider(
            api_key=api_key,
            model=model,
            base_url=settings.llm_base_url,
            max_tokens=settings.llm_max_tokens,
            timeout=settings.llm_timeout,
        )

    if provider_name == "anthropic":
        if not api_key:
            raise ConfigurationError("ANTHROPIC_API_KEY é obrigatória para o provedor anthropic.")
        return AnthropicProvider(
            api_key=api_key,
            model=model,
            max_tokens=settings.llm_max_tokens,
            timeout=settings.llm_timeout,
        )

    raise ConfigurationError(
        f'Provedor LLM "{provider_name}" não suportado. Valores aceitos: gemini, openai, anthropic.'
    )


__all__ = [
    "AnthropicProvider",
    "CommandCall",
    "ConversationMessage",
    "GeminiProvider",
    "LLMProvider",
    "OpenAIProvider",
    "ProviderResult",
    "create_provider",
]
