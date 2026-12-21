"""Testes unitários para o entrypoint ``__main__.py`` e loop ``repl.start_loop``."""

from typing import Any

import pytest
from rich.console import Console

from shell_ia import __main__ as cli_main
from shell_ia import repl
from shell_ia.core.exceptions import ConfigurationError, ShellExit
from shell_ia.state import ShellState


def test_main_exits_with_code_1_on_configuration_error(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Falha de configuração na inicialização deve imprimir erro e sair com código ``1``."""
    monkeypatch.setattr(
        cli_main,
        "load_settings",
        lambda: (_ for _ in ()).throw(ConfigurationError("GEMINI_API_KEY ausente")),
    )

    with pytest.raises(SystemExit) as exc_info:
        cli_main.main()

    assert exc_info.value.code == 1


def test_main_starts_repl_when_initialization_succeeds(
    sandbox_state: ShellState,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Quando configuração e estado iniciam bem, ``main()`` deve invocar ``start_loop``."""
    started: dict[str, Any] = {}

    monkeypatch.setattr(cli_main, "load_settings", lambda: sandbox_state.settings)
    monkeypatch.setattr(cli_main.state, "ShellState", lambda settings: sandbox_state)
    monkeypatch.setattr(
        cli_main.repl,
        "start_loop",
        lambda shell_state, console=None: started.update(state=shell_state, console=console),
    )

    cli_main.main()

    assert started["state"] is sandbox_state
    assert isinstance(started["console"], Console)


def test_start_loop_executes_inputs_recovers_from_unexpected_error_and_exits(
    sandbox_state: ShellState,
    recording_console: Console,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Testa ciclo do REPL: comando normal, erro inesperado recuperado e saída por ``ShellExit``."""
    inputs = iter(["pwd", "comando_que_quebra", "sair"])
    executed: list[str] = []

    class FakeSession:
        def __init__(self, **kwargs: Any) -> None:
            self.kwargs = kwargs

        def prompt(self, *args: Any, **kwargs: Any) -> str:
            return next(inputs)

    class FakeExecutor:
        def execute(
            self,
            state: ShellState,
            console: Console,
            validator: Any,
            llm_client: Any,
            user_input: str,
            memory: Any = None,
        ) -> None:
            executed.append(user_input)
            if user_input == "comando_que_quebra":
                raise RuntimeError("falha inesperada simulada")
            if user_input == "sair":
                raise ShellExit()

    class FakeLLM:
        def summarize(self, prompt: str, system_instruction: str) -> str:
            return "- resumo"

        def classify_confirmation(self, question: str, user_response: str) -> str:
            return "ambiguous"

    monkeypatch.setattr(repl, "PromptSession", FakeSession)
    monkeypatch.setattr(repl, "CommandExecutor", FakeExecutor)
    monkeypatch.setattr(repl, "CommandValidator", lambda classifier=None: object())
    monkeypatch.setattr(repl, "LLMClient", lambda settings=None: FakeLLM())

    repl.start_loop(sandbox_state, console=recording_console)
    output = recording_console.export_text()

    assert executed == ["pwd", "comando_que_quebra", "sair"]
    assert "Bem-vindo ao Shell-IA!" in output
    assert "Erro inesperado na sessão: falha inesperada simulada" in output
    assert "Saindo..." in output


@pytest.mark.parametrize("interrupt_exc", [KeyboardInterrupt, EOFError])
def test_start_loop_exits_gracefully_on_interrupt_or_eof(
    sandbox_state: ShellState,
    recording_console: Console,
    monkeypatch: pytest.MonkeyPatch,
    interrupt_exc: type[BaseException],
) -> None:
    """``Ctrl+C`` e ``Ctrl+D`` encerram o REPL exibindo mensagem de saída."""

    class InterruptSession:
        def __init__(self, **kwargs: Any) -> None:
            pass

        def prompt(self, *args: Any, **kwargs: Any) -> str:
            raise interrupt_exc()

    class FakeLLM:
        def summarize(self, prompt: str, system_instruction: str) -> str:
            return "- resumo"

        def classify_confirmation(self, question: str, user_response: str) -> str:
            return "ambiguous"

    monkeypatch.setattr(repl, "PromptSession", InterruptSession)
    monkeypatch.setattr(repl, "CommandValidator", lambda classifier=None: object())
    monkeypatch.setattr(repl, "LLMClient", lambda settings=None: FakeLLM())

    repl.start_loop(sandbox_state, console=recording_console)
    assert "Saindo..." in recording_console.export_text()
