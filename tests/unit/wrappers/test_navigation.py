"""Testes unitários para os comandos de navegação ``cd`` e ``pwd``."""

import pytest
from rich.console import Console

from shell_ia.core.exceptions import PathNotADirectoryError, PathNotFoundError
from shell_ia.state import ShellState
from shell_ia.wrappers.navigation.change_directory import ChangeDirectoryCommand
from shell_ia.wrappers.navigation.get_current_directory import GetCurrentDirectoryCommand


def test_cd_and_pwd_navigation_flow(
    sandbox_state: ShellState,
    recording_console: Console,
) -> None:
    """Valida navegação com ``cd`` (subdiretório e ``~``) e exibição com ``pwd``."""
    sub = sandbox_state.home / "documentos"
    sub.mkdir()
    arquivo = sandbox_state.home / "leia.txt"
    arquivo.write_text("ok", encoding="utf-8")

    cd = ChangeDirectoryCommand()
    pwd = GetCurrentDirectoryCommand()

    cd.execute(sandbox_state, recording_console, "documentos")
    assert sandbox_state.get_cwd() == sub

    pwd.execute(sandbox_state, recording_console)
    assert str(sub) in recording_console.export_text()

    cd.execute(sandbox_state, recording_console)
    assert sandbox_state.get_cwd() == sandbox_state.home

    with pytest.raises(PathNotFoundError):
        cd.execute(sandbox_state, recording_console, "nao_existe")

    with pytest.raises(PathNotADirectoryError):
        cd.execute(sandbox_state, recording_console, str(arquivo))
