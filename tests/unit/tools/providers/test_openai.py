"""Testes unitários para o adaptador ``OpenAIProvider``."""

from types import SimpleNamespace
from typing import Any

import httpx2
import pytest
from openai import APIError

from shell_ia.core.exceptions import LLMToolingError
from shell_ia.core.registry import COMMAND_MAP
from shell_ia.tools.providers.openai import OpenAIProvider


def _all_schemas() -> list[dict[str, Any]]:
    return [cmd.get_tool_schema() for cmd in COMMAND_MAP.values()]


def test_openai_provider_converts_tools_and_parses_tool_calls() -> None:
    """Valida conversão de schemas para Chat Completions e parsing JSON de ``tool_calls``."""
    captured: dict[str, Any] = {}

    def fake_create(**kwargs: Any) -> Any:
        captured.update(kwargs)
        message = SimpleNamespace(
            tool_calls=[
                SimpleNamespace(
                    function=SimpleNamespace(name="mkdir", arguments='{"path": "relatorios"}')
                ),
                SimpleNamespace(function=SimpleNamespace(name="pwd", arguments="")),
            ],
            content=None,
        )
        return SimpleNamespace(choices=[SimpleNamespace(message=message)])

    fake_client = SimpleNamespace(
        chat=SimpleNamespace(completions=SimpleNamespace(create=fake_create))
    )
    provider = OpenAIProvider(
        api_key="sk-teste",
        model="gpt-4o-mini",
        base_url="http://localhost:11434/v1",
        max_tokens=512,
        client=fake_client,
    )

    result = provider.generate("crie relatorios", "sistema", _all_schemas())

    assert [call.to_dict() for call in result.command_calls] == [
        {"command_name": "mkdir", "arguments": {"path": "relatorios"}},
        {"command_name": "pwd", "arguments": {}},
    ]
    assert captured["model"] == "gpt-4o-mini"
    assert captured["max_tokens"] == 512
    assert captured["tool_choice"] == "auto"
    assert captured["messages"][0] == {"role": "system", "content": "sistema"}
    assert captured["messages"][1] == {"role": "user", "content": "crie relatorios"}
    assert len(captured["tools"]) == len(COMMAND_MAP)
    assert all(tool["type"] == "function" for tool in captured["tools"])


def test_openai_provider_returns_text_and_handles_empty_choices() -> None:
    """Retorna texto livre quando não há ``tool_calls`` e resultado vazio sem ``choices``."""
    text_client = SimpleNamespace(
        chat=SimpleNamespace(
            completions=SimpleNamespace(
                create=lambda **kwargs: SimpleNamespace(
                    choices=[
                        SimpleNamespace(
                            message=SimpleNamespace(tool_calls=None, content="  Olá OpenAI! ")
                        )
                    ]
                )
            )
        )
    )
    provider = OpenAIProvider(api_key="sk-teste", model="gpt-4o-mini", client=text_client)
    result = provider.generate("olá", "sys", _all_schemas())
    assert result.command_calls == []
    assert result.text == "Olá OpenAI!"

    empty_client = SimpleNamespace(
        chat=SimpleNamespace(
            completions=SimpleNamespace(create=lambda **kwargs: SimpleNamespace(choices=[]))
        )
    )
    provider_empty = OpenAIProvider(api_key="sk-teste", model="gpt-4o-mini", client=empty_client)
    empty_result = provider_empty.generate("olá", "sys", _all_schemas())
    assert empty_result.command_calls == []
    assert empty_result.text is None


@pytest.mark.parametrize("bad_arguments", ["{invalido", '["lista_nao_objeto"]'])
def test_openai_provider_rejects_malformed_tool_arguments(bad_arguments: str) -> None:
    """JSON malformado ou não-objeto em ``tool_calls`` deve levantar ``LLMToolingError``."""
    fake_client = SimpleNamespace(
        chat=SimpleNamespace(
            completions=SimpleNamespace(
                create=lambda **kwargs: SimpleNamespace(
                    choices=[
                        SimpleNamespace(
                            message=SimpleNamespace(
                                tool_calls=[
                                    SimpleNamespace(
                                        function=SimpleNamespace(
                                            name="ls",
                                            arguments=bad_arguments,
                                        )
                                    )
                                ],
                                content=None,
                            )
                        )
                    ]
                )
            )
        )
    )
    provider = OpenAIProvider(api_key="sk-teste", model="gpt-4o-mini", client=fake_client)

    with pytest.raises(LLMToolingError):
        provider.generate("liste", "sys", _all_schemas())


def test_openai_provider_maps_api_error_and_network_error() -> None:
    """``openai.APIError`` e falhas de rede devem ser encapsuladas em ``LLMToolingError``."""
    request = httpx2.Request("POST", "https://api.openai.com/v1/chat/completions")

    def raise_api_error(**kwargs: Any) -> Any:
        raise APIError("limite atingido", request=request, body=None)

    api_client = SimpleNamespace(
        chat=SimpleNamespace(completions=SimpleNamespace(create=raise_api_error))
    )
    provider = OpenAIProvider(api_key="sk-teste", model="gpt-4o-mini", client=api_client)
    with pytest.raises(LLMToolingError, match="Erro na API OpenAI"):
        provider.generate("oi", "sys", _all_schemas())

    def raise_network_error(**kwargs: Any) -> Any:
        raise TimeoutError("tempo esgotado")

    net_client = SimpleNamespace(
        chat=SimpleNamespace(completions=SimpleNamespace(create=raise_network_error))
    )
    provider_net = OpenAIProvider(api_key="sk-teste", model="gpt-4o-mini", client=net_client)
    with pytest.raises(LLMToolingError, match="Erro de rede/conexão"):
        provider_net.generate("oi", "sys", _all_schemas())


def test_openai_provider_sends_multi_turn_history_and_summarizes() -> None:
    """Valida envio de histórico multi-turno em ``messages`` e ``summarize()``."""
    from shell_ia.tools.providers.base import ConversationMessage

    captured: list[dict[str, Any]] = []

    def fake_create(**kwargs: Any) -> Any:
        captured.append(kwargs)
        msg = SimpleNamespace(tool_calls=None, content="  - Resumo OpenAI  ")
        return SimpleNamespace(choices=[SimpleNamespace(message=msg)])

    fake_client = SimpleNamespace(
        chat=SimpleNamespace(completions=SimpleNamespace(create=fake_create))
    )
    provider = OpenAIProvider(api_key="sk-teste", model="gpt-4o-mini", client=fake_client)

    history = [
        ConversationMessage(role="user", content="pwd"),
        ConversationMessage(role="assistant", content="CWD: /home/user"),
    ]
    provider.generate("liste aqui", "sistema", _all_schemas(), history=history)

    assert captured[0]["messages"] == [
        {"role": "system", "content": "sistema"},
        {"role": "user", "content": "pwd"},
        {"role": "assistant", "content": "CWD: /home/user"},
        {"role": "user", "content": "liste aqui"},
    ]

    summary = provider.summarize("compacte", "resuma")
    assert summary == "- Resumo OpenAI"
    assert "tools" not in captured[1]

    empty_client = SimpleNamespace(
        chat=SimpleNamespace(
            completions=SimpleNamespace(create=lambda **kwargs: SimpleNamespace(choices=[]))
        )
    )
    provider_empty = OpenAIProvider(api_key="sk-teste", model="gpt-4o-mini", client=empty_client)
    with pytest.raises(LLMToolingError, match="Resposta vazia"):
        provider_empty.summarize("compacte", "resuma")
