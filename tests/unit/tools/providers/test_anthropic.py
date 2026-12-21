"""Testes unitários para o adaptador ``AnthropicProvider``."""

from types import SimpleNamespace
from typing import Any

import httpx2
import pytest
from anthropic import APIError

from shell_ia.core.exceptions import LLMToolingError
from shell_ia.core.registry import COMMAND_MAP
from shell_ia.tools.providers.anthropic import AnthropicProvider


def _all_schemas() -> list[dict[str, Any]]:
    return [cmd.get_tool_schema() for cmd in COMMAND_MAP.values()]


def test_anthropic_provider_converts_tools_and_extracts_tool_use_blocks() -> None:
    """Valida conversão de ``input_schema``, ``max_tokens`` e blocos ``tool_use`` múltiplos."""
    captured: dict[str, Any] = {}

    def fake_create(**kwargs: Any) -> Any:
        captured.update(kwargs)
        return SimpleNamespace(
            content=[
                SimpleNamespace(type="text", text="Vou criar a pasta e o arquivo."),
                SimpleNamespace(type="tool_use", name="mkdir", input={"path": "docs"}),
                SimpleNamespace(type="tool_use", name="pwd", input=None),
            ]
        )

    fake_client = SimpleNamespace(messages=SimpleNamespace(create=fake_create))
    provider = AnthropicProvider(
        api_key="sk-ant-teste",
        model="claude-sonnet-4-5",
        max_tokens=2048,
        client=fake_client,
    )

    result = provider.generate("crie docs", "sistema", _all_schemas())

    assert [call.to_dict() for call in result.command_calls] == [
        {"command_name": "mkdir", "arguments": {"path": "docs"}},
        {"command_name": "pwd", "arguments": {}},
    ]
    assert captured["model"] == "claude-sonnet-4-5"
    assert captured["max_tokens"] == 2048
    assert captured["system"] == "sistema"
    assert captured["messages"] == [{"role": "user", "content": "crie docs"}]
    assert len(captured["tools"]) == len(COMMAND_MAP)
    assert all("input_schema" in tool for tool in captured["tools"])


def test_anthropic_provider_concatenates_text_blocks_when_no_tool_use() -> None:
    """Sem blocos ``tool_use``, concatena os blocos ``text`` não vazios da resposta."""
    fake_client = SimpleNamespace(
        messages=SimpleNamespace(
            create=lambda **kwargs: SimpleNamespace(
                content=[
                    SimpleNamespace(type="text", text="Primeira parte."),
                    SimpleNamespace(type="text", text="   "),
                    SimpleNamespace(type="text", text="Segunda parte."),
                ]
            )
        )
    )
    provider = AnthropicProvider(
        api_key="sk-ant-teste",
        model="claude-sonnet-4-5",
        client=fake_client,
    )

    result = provider.generate("explique", "sys", _all_schemas())
    assert result.command_calls == []
    assert result.text == "Primeira parte.\n\nSegunda parte."


def test_anthropic_provider_maps_api_error_and_network_error() -> None:
    """``anthropic.APIError`` e erros de rede devem ser convertidos em ``LLMToolingError``."""
    request = httpx2.Request("POST", "https://api.anthropic.com/v1/messages")

    def raise_api_error(**kwargs: Any) -> Any:
        raise APIError("créditos insuficientes", request=request, body=None)

    api_client = SimpleNamespace(messages=SimpleNamespace(create=raise_api_error))
    provider = AnthropicProvider(
        api_key="sk-ant-teste",
        model="claude-sonnet-4-5",
        client=api_client,
    )
    with pytest.raises(LLMToolingError, match="Erro na API Anthropic"):
        provider.generate("oi", "sys", _all_schemas())

    def raise_network_error(**kwargs: Any) -> Any:
        raise ConnectionError("sem rota")

    net_client = SimpleNamespace(messages=SimpleNamespace(create=raise_network_error))
    provider_net = AnthropicProvider(
        api_key="sk-ant-teste",
        model="claude-sonnet-4-5",
        client=net_client,
    )
    with pytest.raises(LLMToolingError, match="Erro de rede/conexão"):
        provider_net.generate("oi", "sys", _all_schemas())


def test_anthropic_provider_sends_multi_turn_history_and_summarizes() -> None:
    """Valida envio de histórico multi-turno em ``messages`` e ``summarize()``."""
    from shell_ia.tools.providers.base import ConversationMessage

    captured: list[dict[str, Any]] = []

    def fake_create(**kwargs: Any) -> Any:
        captured.append(kwargs)
        return SimpleNamespace(content=[SimpleNamespace(type="text", text="  - Resumo Claude  ")])

    fake_client = SimpleNamespace(messages=SimpleNamespace(create=fake_create))
    provider = AnthropicProvider(
        api_key="sk-ant-teste", model="claude-sonnet-4-5", client=fake_client
    )

    history = [
        ConversationMessage(role="user", content="ls"),
        ConversationMessage(role="assistant", content="arquivo.txt"),
    ]
    provider.generate("leia esse arquivo", "sistema", _all_schemas(), history=history)

    assert captured[0]["messages"] == [
        {"role": "user", "content": "ls"},
        {"role": "assistant", "content": "arquivo.txt"},
        {"role": "user", "content": "leia esse arquivo"},
    ]

    summary = provider.summarize("compacte", "resuma")
    assert summary == "- Resumo Claude"
    assert "tools" not in captured[1]

    empty_client = SimpleNamespace(
        messages=SimpleNamespace(create=lambda **kwargs: SimpleNamespace(content=[]))
    )
    provider_empty = AnthropicProvider(
        api_key="sk-ant-teste",
        model="claude-sonnet-4-5",
        client=empty_client,
    )
    with pytest.raises(LLMToolingError, match="Resposta vazia"):
        provider_empty.summarize("compacte", "resuma")
