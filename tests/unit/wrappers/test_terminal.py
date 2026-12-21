"""Testes unitários para os comandos de terminal ``clear`` e ``exit``."""

import pytest
from rich.console import Console

from shell_ia.core.exceptions import ShellExit
from shell_ia.state import ShellState
from shell_ia.wrappers.terminal.clear_terminal import ClearTerminalCommand
from shell_ia.wrappers.terminal.exit_terminal import ExitTerminalCommand
from tests.conftest import StubValidator


def test_clear_terminal_uses_rich_console_clear(
    sandbox_state: ShellState,
    recording_console: Console,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """``clear`` deve invocar ``console.clear()`` diretamente sem subshell."""
    called = False

    def fake_clear() -> None:
        nonlocal called
        called = True

    monkeypatch.setattr(recording_console, "clear", fake_clear)

    ClearTerminalCommand().execute(sandbox_state, recording_console)
    assert called is True


def test_exit_terminal_raises_shell_exit_and_validates(
    sandbox_state: ShellState,
    recording_console: Console,
) -> None:
    """``exit`` solicita confirmação e lança ``ShellExit`` ao executar."""
    cmd = ExitTerminalCommand()
    validator = StubValidator(answer=True)

    assert cmd.validate(validator, console=recording_console) is True  # type: ignore[arg-type]
    assert "encerrar" in validator.calls[0][0]

    with pytest.raises(ShellExit):
        cmd.execute(sandbox_state, recording_console)
