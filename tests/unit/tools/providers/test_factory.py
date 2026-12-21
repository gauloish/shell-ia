"""Testes unitários para a fábrica ``create_provider``."""

from collections.abc import Callable
from types import SimpleNamespace

import pytest

from shell_ia.config import Settings
from shell_ia.core.exceptions import ConfigurationError
from shell_ia.tools.providers import (
    AnthropicProvider,
    GeminiProvider,
    LLMProvider,
    OpenAIProvider,
    create_provider,
)


def test_create_provider_instantiates_gemini_openai_and_anthropic(
    make_settings: Callable[..., Settings],
) -> None:
    """Verifica que a fábrica cria o adaptador concreto correto para cada provedor suportado."""
    gemini = create_provider(make_settings(provider="gemini"))
    assert isinstance(gemini, GeminiProvider)
    assert isinstance(gemini, LLMProvider)
    assert gemini.provider_name == "gemini"
    assert gemini.model == "gemini-2.5-flash"

    openai_provider = create_provider(
        make_settings(
            provider="openai",
            model="llama3.2",
            base_url="http://localhost:11434/v1",
        )
    )
    assert isinstance(openai_provider, OpenAIProvider)
    assert isinstance(openai_provider, LLMProvider)
    assert openai_provider.provider_name == "openai"
    assert openai_provider.model == "llama3.2"
    assert openai_provider.base_url == "http://localhost:11434/v1"

    anthropic_provider = create_provider(make_settings(provider="anthropic"))
    assert isinstance(anthropic_provider, AnthropicProvider)
    assert isinstance(anthropic_provider, LLMProvider)
    assert anthropic_provider.provider_name == "anthropic"
    assert anthropic_provider.model == "claude-sonnet-4-5"


def test_llm_provider_abc_prevents_incomplete_instantiation() -> None:
    """``LLMProvider`` como ABC impede instanciação direta ou de subclasses sem ``generate()``."""
    with pytest.raises(TypeError):
        LLMProvider()  # type: ignore[abstract]

    class IncompleteProvider(LLMProvider):
        provider_name = "incompleto"
        model = "teste"

    with pytest.raises(TypeError):
        IncompleteProvider()  # type: ignore[abstract]


def test_create_provider_rejects_unknown_provider_and_missing_keys() -> None:
    """Defesa em profundidade: fábrica rejeita provedor desconhecido ou chave ausente."""
    fake_unknown = SimpleNamespace(
        llm_provider="desconhecido",
        active_model="x",
        active_api_key="k",
        llm_timeout=10.0,
        llm_max_tokens=256,
        llm_base_url=None,
    )
    with pytest.raises(ConfigurationError, match="não suportado"):
        create_provider(fake_unknown)  # type: ignore[arg-type]

    fake_gemini_no_key = SimpleNamespace(
        llm_provider="gemini",
        active_model="gemini-2.5-flash",
        active_api_key=None,
        llm_timeout=10.0,
    )
    with pytest.raises(ConfigurationError, match="GEMINI_API_KEY"):
        create_provider(fake_gemini_no_key)  # type: ignore[arg-type]

    fake_anthropic_no_key = SimpleNamespace(
        llm_provider="anthropic",
        active_model="claude-sonnet-4-5",
        active_api_key=None,
        llm_timeout=10.0,
        llm_max_tokens=256,
    )
    with pytest.raises(ConfigurationError, match="ANTHROPIC_API_KEY"):
        create_provider(fake_anthropic_no_key)  # type: ignore[arg-type]
