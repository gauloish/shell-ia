"""Testes unitários para o comando dinâmico ``help`` (``HelpCommand``)."""

import pytest
from rich.console import Console

from shell_ia.core.exceptions import ShellIAError
from shell_ia.core.registry import COMMAND_MAP
from shell_ia.state import ShellState
from shell_ia.wrappers.terminal.help_commands import HelpCommand


def test_help_overview_lists_all_registered_commands_and_categories(
    sandbox_state: ShellState,
    recording_console: Console,
) -> None:
    """``help`` sem argumentos deve exibir todos os comandos registrados dinamicamente."""
    HelpCommand().execute(sandbox_state, recording_console)
    output = recording_console.export_text()

    assert "Comandos Disponíveis no Shell-IA" in output
    for command_name in COMMAND_MAP:
        assert command_name in output

    for expected_category in ("Arquivos", "Busca", "Navegação", "Operações", "Sistema", "Terminal"):
        assert expected_category in output


def test_help_detail_shows_parameters_for_command_with_args_and_without_args(
    sandbox_state: ShellState,
    recording_console: Console,
) -> None:
    """``help <comando>`` exibe sintaxe, tipo de segurança e parâmetros do comando escolhido."""
    cmd = HelpCommand()

    cmd.execute(sandbox_state, recording_console, command_name="GREP")
    grep_output = recording_console.export_text()
    assert "Ajuda: grep" in grep_output
    assert "Busca" in grep_output
    assert "Seguro" in grep_output
    assert "Uso CLI: grep" in grep_output
    assert "usage:" not in grep_output
    assert "\x1b[" not in grep_output
    assert "pattern" in grep_output
    assert "recursive" in grep_output

    panel_lines = [line for line in grep_output.splitlines() if line.strip()]
    assert len({len(line) for line in panel_lines}) == 1

    console_pwd = Console(record=True, width=240, force_terminal=False)
    cmd.execute(sandbox_state, console_pwd, command_name="pwd")
    pwd_output = console_pwd.export_text()
    assert "Ajuda: pwd" in pwd_output
    assert "Este comando não recebe parâmetros." in pwd_output

    console_rm = Console(record=True, width=240, force_terminal=False)
    cmd.execute(sandbox_state, console_rm, command_name="rm")
    assert "Crítico (requer confirmação)" in console_rm.export_text()


def test_help_unknown_command_raises_shell_ia_error(
    sandbox_state: ShellState,
    recording_console: Console,
) -> None:
    """Consultar ajuda de comando inexistente deve levantar ``ShellIAError`` informativa."""
    with pytest.raises(ShellIAError, match='Comando "inexistente" não encontrado'):
        HelpCommand().execute(sandbox_state, recording_console, command_name="inexistente")
