"""Testes unitários para ``CommandExecutor``."""

from typing import Any

import pytest
from rich.console import Console

from shell_ia.core.exceptions import (
    LLMToolingError,
    LLMToolingResponse,
    ShellExit,
)
from shell_ia.core.registry import COMMAND_MAP
from shell_ia.state import ShellState
from shell_ia.tools.executor import CommandExecutor
from tests.conftest import StubValidator


def test_executor_ignores_blank_input(
    sandbox_state: ShellState,
    recording_console: Console,
) -> None:
    """Entradas vazias ou só com espaços não devem acionar comandos nem o LLM."""
    executor = CommandExecutor()
    called = False

    class GuardLLM:
        def get_command_calls(self, user_input: str, state: ShellState | None = None) -> list[Any]:
            nonlocal called
            called = True
            return []

    executor.execute(
        sandbox_state,
        recording_console,
        StubValidator(),  # type: ignore[arg-type]
        GuardLLM(),  # type: ignore[arg-type]
        "   \t  ",
    )

    assert called is False
    assert recording_console.export_text() == ""


def test_executor_runs_direct_command_without_calling_llm(
    sandbox_state: ShellState,
    recording_console: Console,
) -> None:
    """Comando direto válido executa localmente sem consultar o LLM."""
    executor = CommandExecutor()
    llm_called = False

    class GuardLLM:
        def get_command_calls(self, user_input: str, state: ShellState | None = None) -> list[Any]:
            nonlocal llm_called
            llm_called = True
            return []

    executor.execute(
        sandbox_state,
        recording_console,
        StubValidator(),  # type: ignore[arg-type]
        GuardLLM(),  # type: ignore[arg-type]
        "pwd",
    )

    assert llm_called is False
    assert str(sandbox_state.home) in recording_console.export_text()


def test_executor_routes_natural_language_starting_with_command_name_to_llm(
    sandbox_state: ShellState,
    recording_console: Console,
) -> None:
    """Frases iniciando com nome de comando mas fora da sintaxe CLI vão para o LLM."""
    executor = CommandExecutor()
    received_prompts: list[str] = []

    class FakeLLMClient:
        def get_command_calls(
            self, user_input: str, state: ShellState | None = None
        ) -> list[dict[str, Any]]:
            received_prompts.append(user_input)
            return [{"command_name": "pwd", "arguments": {}}]

    executor.execute(
        sandbox_state,
        recording_console,
        StubValidator(),  # type: ignore[arg-type]
        FakeLLMClient(),  # type: ignore[arg-type]
        "ls todos os arquivos maiores que 10mb",
    )

    assert received_prompts == ["ls todos os arquivos maiores que 10mb"]
    assert str(sandbox_state.home) in recording_console.export_text()


def test_executor_respects_not_safe_validation_rejection_and_approval(
    sandbox_state: ShellState,
    recording_console: Console,
) -> None:
    """Comandos críticos só executam quando o ``CommandValidator`` retorna ``True``."""
    executor = CommandExecutor()
    target = sandbox_state.home / "criado.txt"

    denied_validator = StubValidator(answer=False)
    executor.call_command(
        sandbox_state,
        recording_console,
        denied_validator,  # type: ignore[arg-type]
        {"command_name": "touch", "arguments": {"path": str(target)}},
    )
    assert not target.exists()
    assert len(denied_validator.calls) == 1

    approved_validator = StubValidator(answer=True)
    executor.call_command(
        sandbox_state,
        recording_console,
        approved_validator,  # type: ignore[arg-type]
        {"command_name": "touch", "arguments": {"path": str(target)}},
    )
    assert target.exists()


def test_executor_handles_hallucinated_args_unknown_command_llm_errors_and_markup(
    sandbox_state: ShellState,
    recording_console: Console,
) -> None:
    """Valida tratamento de argumentos inválidos, allow-list, erros de LLM e colchetes Rich."""
    executor = CommandExecutor()
    validator = StubValidator()

    original_args = {"parametro_inexistente": 123}
    executor.call_command(
        sandbox_state,
        recording_console,
        validator,  # type: ignore[arg-type]
        {"command_name": "pwd", "arguments": original_args},
    )
    assert original_args == {"parametro_inexistente": 123}
    assert "Argumentos inválidos" in recording_console.export_text()

    executor.call_command(
        sandbox_state,
        recording_console,
        validator,  # type: ignore[arg-type]
        {"command_name": "bash", "arguments": {}},
    )
    assert "não está disponível" in recording_console.export_text()

    class MarkupLLMClient:
        def get_command_calls(
            self, user_input: str, state: ShellState | None = None
        ) -> list[dict[str, Any]]:
            raise LLMToolingResponse("Use [comando] ou [/tag_invalida] com cuidado.")

    executor.execute(
        sandbox_state,
        recording_console,
        validator,  # type: ignore[arg-type]
        MarkupLLMClient(),  # type: ignore[arg-type]
        "como funciona isso?",
    )
    assert "[comando]" in recording_console.export_text()

    class FailingLLMClient:
        def get_command_calls(
            self, user_input: str, state: ShellState | None = None
        ) -> list[dict[str, Any]]:
            raise LLMToolingError("Falha simulada na API")

    executor.execute(
        sandbox_state,
        recording_console,
        validator,  # type: ignore[arg-type]
        FailingLLMClient(),  # type: ignore[arg-type]
        "qualquer coisa",
    )
    assert "Falha simulada na API" in recording_console.export_text()


def test_executor_propagates_shell_exit_and_catches_unexpected_command_error(
    sandbox_state: ShellState,
    recording_console: Console,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """``ShellExit`` deve propagar; outras exceções inesperadas em comandos são capturadas."""
    executor = CommandExecutor()

    with pytest.raises(ShellExit):
        executor.call_command(
            sandbox_state,
            recording_console,
            StubValidator(answer=True),  # type: ignore[arg-type]
            {"command_name": "exit", "arguments": {}},
        )

    def broken_execute(state: ShellState, console: Console) -> None:
        raise RuntimeError("boom interno")

    monkeypatch.setattr(COMMAND_MAP["pwd"], "execute", broken_execute)

    executor.call_command(
        sandbox_state,
        recording_console,
        StubValidator(),  # type: ignore[arg-type]
        {"command_name": "pwd", "arguments": {}},
    )
    output = recording_console.export_text()
    assert "Falha inesperada" in output
    assert "boom interno" in output
