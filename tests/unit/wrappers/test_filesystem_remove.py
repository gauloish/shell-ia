"""Testes unitários para o comando ``rm`` (``RemoveItemCommand``)."""

from pathlib import Path

import pytest
from rich.console import Console

from shell_ia.core.exceptions import PathNotFoundError, PermissionDeniedError
from shell_ia.state import ShellState
from shell_ia.wrappers.filesystem.remove_items import RemoveItemCommand
from tests.conftest import StubValidator


def test_rm_removes_file_directory_symlink_and_broken_symlink(
    sandbox_state: ShellState,
    recording_console: Console,
) -> None:
    """Valida remoção de arquivo, diretório, symlink para diretório e symlink quebrado."""
    cmd = RemoveItemCommand()

    arquivo = sandbox_state.home / "apagar.txt"
    arquivo.write_text("x", encoding="utf-8")
    cmd.execute(sandbox_state, recording_console, str(arquivo))
    assert not arquivo.exists()
    assert "O arquivo" in recording_console.export_text()

    real_dir = sandbox_state.home / "pasta_real"
    real_dir.mkdir()
    inner_file = real_dir / "importante.txt"
    inner_file.write_text("manter", encoding="utf-8")

    # Link simbólico para diretório deve ser desvinculado sem remover o diretório real.
    symlink = sandbox_state.home / "atalho_pasta"
    symlink.symlink_to(real_dir)
    cmd.execute(sandbox_state, recording_console, str(symlink))
    assert not symlink.exists()
    assert not symlink.is_symlink()
    assert inner_file.exists()

    # Symlink quebrado também deve poder ser removido.
    broken = sandbox_state.home / "link_quebrado"
    broken.symlink_to(sandbox_state.home / "inexistente")
    cmd.execute(sandbox_state, recording_console, str(broken))
    assert not broken.is_symlink()

    # Remoção de diretório real.
    cmd.execute(sandbox_state, recording_console, str(real_dir))
    assert not real_dir.exists()
    assert "O diretório" in recording_console.export_text()


def test_rm_resets_cwd_when_removing_current_directory(
    sandbox_state: ShellState,
    recording_console: Console,
) -> None:
    """Se o usuário remover o diretório de trabalho atual, o CWD deve retornar para ``$HOME``."""
    sub = sandbox_state.home / "temporario"
    sub.mkdir()
    sandbox_state.set_cwd(str(sub))

    RemoveItemCommand().execute(sandbox_state, recording_console, str(sub))

    assert not sub.exists()
    assert sandbox_state.get_cwd() == sandbox_state.home


def test_rm_blocks_home_root_outside_paths_missing_and_validates(
    sandbox_state: ShellState,
    recording_console: Console,
    tmp_path: Path,
) -> None:
    """Bloqueia ``$HOME`` e caminhos externos; valida ``PathNotFoundError`` e ``validate()``."""
    cmd = RemoveItemCommand()

    with pytest.raises(PermissionDeniedError):
        cmd.execute(sandbox_state, recording_console, "~")

    outside = tmp_path / "externo.txt"
    outside.write_text("nao tocar", encoding="utf-8")
    with pytest.raises(PermissionDeniedError):
        cmd.execute(sandbox_state, recording_console, str(outside))

    with pytest.raises(PathNotFoundError):
        cmd.execute(sandbox_state, recording_console, "inexistente.txt")

    validator = StubValidator(answer=False)
    assert (
        cmd.validate(
            validator,  # type: ignore[arg-type]
            state=sandbox_state,
            console=recording_console,
            path="algo.txt",
        )
        is False
    )
    assert "remover" in validator.calls[0][0]
