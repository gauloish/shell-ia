"""Testes unitários para o adaptador ``GeminiProvider``."""

from types import SimpleNamespace
from typing import Any

import pytest
from google.genai.errors import APIError

from shell_ia.core.exceptions import LLMToolingError
from shell_ia.core.registry import COMMAND_MAP
from shell_ia.tools.providers.gemini import GeminiProvider


def _all_schemas() -> list[dict[str, Any]]:
    return [cmd.get_tool_schema() for cmd in COMMAND_MAP.values()]


def test_gemini_provider_builds_valid_declarations_and_disables_afc() -> None:
    """Valida tradução de todos os 18 schemas, desabilitação de AFC e retorno de chamadas."""
    captured: dict[str, Any] = {}

    def fake_generate_content(**kwargs: Any) -> Any:
        captured.update(kwargs)
        return SimpleNamespace(
            function_calls=[
                SimpleNamespace(name="pwd", args=None),
                SimpleNamespace(name="ls", args={"path": ".", "detailed": True}),
            ],
            text=None,
        )

    fake_client = SimpleNamespace(models=SimpleNamespace(generate_content=fake_generate_content))
    provider = GeminiProvider(api_key="chave", model="gemini-2.5-flash", client=fake_client)

    result = provider.generate(
        user_input="liste a pasta atual",
        system_instruction="instruções",
        tool_schemas=_all_schemas(),
    )

    assert len(result.command_calls) == 2
    assert result.command_calls[0].to_dict() == {"command_name": "pwd", "arguments": {}}
    assert result.command_calls[1].to_dict() == {
        "command_name": "ls",
        "arguments": {"path": ".", "detailed": True},
    }
    assert captured["model"] == "gemini-2.5-flash"
    config = captured["config"]
    assert config.automatic_function_calling.disable is True
    assert len(config.tools[0].function_declarations) == len(COMMAND_MAP)

    # Funções sem parâmetros não devem enviar parameters_json_schema vazio.
    pwd_decl = next(d for d in config.tools[0].function_declarations if d.name == "pwd")
    assert pwd_decl.parameters_json_schema is None


def test_gemini_provider_returns_text_response() -> None:
    """Quando o Gemini retorna texto sem ``function_calls``, devolve ``ProviderResult.text``."""
    fake_client = SimpleNamespace(
        models=SimpleNamespace(
            generate_content=lambda **kwargs: SimpleNamespace(
                function_calls=None,
                text="  Resposta útil em português.  ",
            )
        )
    )
    provider = GeminiProvider(api_key="chave", model="gemini-2.5-flash", client=fake_client)

    result = provider.generate("olá", "sys", _all_schemas())
    assert result.command_calls == []
    assert result.text == "Resposta útil em português."


def test_gemini_provider_maps_api_error_and_network_error() -> None:
    """``APIError`` do SDK e erros de rede devem ser convertidos em ``LLMToolingError``."""

    def raise_api_error(**kwargs: Any) -> Any:
        raise APIError(403, {"error": {"message": "chave inválida"}})

    api_client = SimpleNamespace(models=SimpleNamespace(generate_content=raise_api_error))
    provider = GeminiProvider(api_key="chave", model="gemini-2.5-flash", client=api_client)

    with pytest.raises(LLMToolingError, match="Erro na API Gemini"):
        provider.generate("oi", "sys", _all_schemas())

    def raise_network_error(**kwargs: Any) -> Any:
        raise ConnectionError("sem internet")

    net_client = SimpleNamespace(models=SimpleNamespace(generate_content=raise_network_error))
    provider_net = GeminiProvider(api_key="chave", model="gemini-2.5-flash", client=net_client)

    with pytest.raises(LLMToolingError, match="Erro de rede/conexão"):
        provider_net.generate("oi", "sys", _all_schemas())


def test_gemini_provider_sends_multi_turn_history_and_summarizes() -> None:
    """Valida envio de histórico multi-turno (``user``/``model``) e ``summarize()``."""
    from shell_ia.tools.providers.base import ConversationMessage

    captured: list[dict[str, Any]] = []

    def fake_generate_content(**kwargs: Any) -> Any:
        captured.append(kwargs)
        return SimpleNamespace(function_calls=None, text="  - Resumo Gemini  ")

    fake_client = SimpleNamespace(models=SimpleNamespace(generate_content=fake_generate_content))
    provider = GeminiProvider(api_key="chave", model="gemini-2.5-flash", client=fake_client)

    history = [
        ConversationMessage(role="user", content="ls"),
        ConversationMessage(role="assistant", content="[comando direto] ls({}) -> executed"),
    ]
    provider.generate("leia o arquivo", "sys", _all_schemas(), history=history)

    contents = captured[0]["contents"]
    assert len(contents) == 3
    assert [c.role for c in contents] == ["user", "model", "user"]

    summary = provider.summarize("compacte isso", "resuma")
    assert summary == "- Resumo Gemini"
    assert captured[1]["config"].tools is None

    empty_client = SimpleNamespace(
        models=SimpleNamespace(
            generate_content=lambda **kwargs: SimpleNamespace(function_calls=None, text="  ")
        )
    )
    provider_empty = GeminiProvider(api_key="chave", model="gemini-2.5-flash", client=empty_client)
    with pytest.raises(LLMToolingError, match="Resposta vazia"):
        provider_empty.summarize("compacte", "resuma")
