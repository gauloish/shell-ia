"""Testes unitários para a fachada agnóstica ``LLMClient``."""

from collections.abc import Callable

import pytest

from shell_ia.config import Settings
from shell_ia.core.exceptions import LLMToolingError, LLMToolingResponse
from shell_ia.core.registry import COMMAND_MAP
from shell_ia.state import ShellState
from shell_ia.tools.llm_client import LLMClient
from tests.conftest import CommandCall, ProviderResult, StubProvider


def test_llm_client_delegates_to_injected_provider_with_session_context(
    sandbox_state: ShellState,
) -> None:
    """Fachada envia contexto da sessão, todos os 18 schemas e normaliza ``CommandCall``."""
    stub = StubProvider(
        provider_name="openai",
        model="gpt-4o-mini",
        result=ProviderResult(
            command_calls=[
                CommandCall(command_name="pwd", arguments={}),
                CommandCall(command_name="ls", arguments={"path": ".", "detailed": True}),
            ]
        ),
    )
    client = LLMClient(provider=stub)

    assert client.provider_name == "openai"
    assert client.model == "gpt-4o-mini"

    calls = client.get_command_calls("liste tudo com detalhes", state=sandbox_state)

    assert calls == [
        {"command_name": "pwd", "arguments": {}},
        {"command_name": "ls", "arguments": {"path": ".", "detailed": True}},
    ]
    assert len(stub.calls) == 1
    sent = stub.calls[0]
    assert sent["user_input"] == "liste tudo com detalhes"
    assert str(sandbox_state.cwd) in sent["system_instruction"]
    assert str(sandbox_state.home) in sent["system_instruction"]
    assert {schema["name"] for schema in sent["tool_schemas"]} == set(COMMAND_MAP.keys())


def test_llm_client_raises_tooling_response_on_text_only_reply() -> None:
    """Quando o provedor retorna apenas texto livre, lança ``LLMToolingResponse``."""
    stub = StubProvider(result=ProviderResult(text="Posso ajudar com comandos de arquivo."))
    client = LLMClient(provider=stub)

    with pytest.raises(LLMToolingResponse, match="Posso ajudar"):
        client.get_command_calls("quem é você?")


def test_llm_client_raises_tooling_error_on_empty_result_or_uninitialized_provider() -> None:
    """Resposta vazia do provedor ou ausência de provedor devem lançar ``LLMToolingError``."""
    empty_client = LLMClient(provider=StubProvider(result=ProviderResult()))
    with pytest.raises(LLMToolingError, match="não conseguiu processar"):
        empty_client.get_command_calls("???")

    uninitialized_client = LLMClient(settings=None, provider=None)
    assert uninitialized_client.model is None
    assert uninitialized_client.provider_name is None
    with pytest.raises(LLMToolingError):
        uninitialized_client.get_command_calls("oi")


def test_llm_client_captures_provider_factory_initialization_error(
    make_settings: Callable[..., Settings],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Se ``create_provider`` falhar na inicialização, o erro fica retido até o uso."""
    from shell_ia.tools import llm_client as llm_module

    monkeypatch.setattr(
        llm_module,
        "create_provider",
        lambda settings: (_ for _ in ()).throw(RuntimeError("falha sdk")),
    )

    client = LLMClient(settings=make_settings(provider="gemini"))
    assert client.provider is None

    with pytest.raises(LLMToolingError, match="falha sdk"):
        client.get_command_calls("teste")


def test_llm_client_injects_memory_summary_history_and_delegates_summarize(
    sandbox_state: ShellState,
) -> None:
    """``LLMClient`` injeta resumo cumulativo no ``system_instruction`` e repassa ``history``."""
    from shell_ia.tools.memory import ActionRecord, SessionMemory

    stub = StubProvider(
        result=ProviderResult(command_calls=[CommandCall("read", {"path": "nota.txt"})])
    )
    client = LLMClient(provider=stub)
    memory = SessionMemory(
        max_turns=2,
        compaction_enabled=True,
        compaction_batch_size=1,
        summarizer=client.summarize,
    )
    try:
        memory.record_turn(
            source="direct",
            user_input="touch antigo.txt",
            actions=[ActionRecord("touch", {"path": "antigo.txt"}, status="executed")],
        )
        memory.record_turn(
            source="direct",
            user_input="touch nota.txt",
            actions=[ActionRecord("touch", {"path": "nota.txt"}, status="executed")],
        )
        memory.record_turn(
            source="direct",
            user_input="ls",
            actions=[
                ActionRecord("ls", {"path": "."}, status="executed", output_excerpt="nota.txt")
            ],
        )
        memory.wait_for_compaction()

        client.get_command_calls("leia aquele arquivo", state=sandbox_state, memory=memory)

        assert len(stub.summary_calls) == 1
        sent = stub.calls[0]
        assert "Resumo consolidado da sessão" in sent["system_instruction"]
        assert sent["history"] is not None
        assert len(sent["history"]) == 4
    finally:
        memory.close(wait=True)

    uninitialized = LLMClient(settings=None, provider=None)
    with pytest.raises(LLMToolingError):
        uninitialized.summarize("prompt", "sys")


@pytest.mark.parametrize(
    ("raw_model_reply", "expected_decision"),
    [
        ("APPROVE", "approve"),
        ("approve.", "approve"),
        ("REJECT", "reject"),
        ("REJECT!", "reject"),
        ("AMBIGUOUS", "ambiguous"),
        ("talvez sim", "ambiguous"),
        ("   ", "ambiguous"),
    ],
)
def test_llm_client_classify_confirmation_is_fail_closed(
    raw_model_reply: str,
    expected_decision: str,
) -> None:
    """``classify_confirmation`` só aprova em ``APPROVE`` explícito e falha como ``ambiguous``."""
    stub = StubProvider()
    stub.summary_reply = raw_model_reply
    client = LLMClient(provider=stub)

    assert client.classify_confirmation("Remover pasta?", "pode ir") == expected_decision


def test_llm_client_classify_confirmation_handles_errors_empty_and_uninitialized() -> None:
    """Sem provedor, com resposta vazia ou erro no provedor, retorna ``ambiguous``."""
    uninitialized = LLMClient(settings=None, provider=None)
    assert uninitialized.classify_confirmation("Apagar?", "pode apagar") == "ambiguous"

    stub = StubProvider()
    client = LLMClient(provider=stub)
    assert client.classify_confirmation("Apagar?", "   ") == "ambiguous"

    def raise_error(prompt: str, system_instruction: str) -> str:
        raise RuntimeError("timeout")

    stub.summarize = raise_error  # type: ignore[method-assign]
    assert client.classify_confirmation("Apagar?", "sim, com certeza") == "ambiguous"
