"""Testes unitários para o comando ``mv`` (``MoveItemCommand``)."""

from pathlib import Path

import pytest
from rich.console import Console

from shell_ia.core.exceptions import (
    PathNotFoundError,
    PermissionDeniedError,
)
from shell_ia.state import ShellState
from shell_ia.wrappers.filesystem.move_items import MoveItemCommand
from tests.conftest import StubValidator


def test_mv_moves_file_and_directory_with_correct_labels(
    sandbox_state: ShellState,
    recording_console: Console,
) -> None:
    """Regressão: ``mv`` anuncia corretamente diretório vs. arquivo após a movimentação."""
    cmd = MoveItemCommand()

    src_file = sandbox_state.home / "antigo.txt"
    src_file.write_text("dados", encoding="utf-8")
    dst_file = sandbox_state.home / "novo.txt"

    cmd.execute(sandbox_state, recording_console, str(src_file), str(dst_file))
    assert not src_file.exists()
    assert dst_file.read_text(encoding="utf-8") == "dados"
    assert "O arquivo" in recording_console.export_text()

    src_dir = sandbox_state.home / "origem"
    src_dir.mkdir()
    dst_dir = sandbox_state.home / "destino"

    cmd.execute(sandbox_state, recording_console, str(src_dir), str(dst_dir))
    assert not src_dir.exists()
    assert dst_dir.is_dir()
    assert "O diretório" in recording_console.export_text()


def test_mv_blocks_sandbox_escapes_home_root_and_missing_paths(
    sandbox_state: ShellState,
    recording_console: Console,
    tmp_path: Path,
) -> None:
    """Bloqueia origem/destino fora de ``$HOME``, raiz ``$HOME`` e origem ausente."""
    cmd = MoveItemCommand()
    outside = tmp_path / "externo.txt"
    outside.write_text("segredo", encoding="utf-8")

    inside = sandbox_state.home / "interno.txt"
    inside.write_text("ok", encoding="utf-8")

    with pytest.raises(PermissionDeniedError):
        cmd.execute(sandbox_state, recording_console, str(outside), "copiado.txt")

    with pytest.raises(PermissionDeniedError):
        cmd.execute(sandbox_state, recording_console, str(inside), str(tmp_path / "fuga.txt"))

    with pytest.raises(PermissionDeniedError):
        cmd.execute(sandbox_state, recording_console, "~", str(sandbox_state.home / "sub"))

    with pytest.raises(PathNotFoundError):
        cmd.execute(sandbox_state, recording_console, "nao_existe.txt", "alvo.txt")


def test_mv_validate_asks_confirmation(
    sandbox_state: ShellState,
    recording_console: Console,
) -> None:
    """``validate()`` deve montar a pergunta de confirmação para o comando ``mv``."""
    cmd = MoveItemCommand()
    validator = StubValidator(answer=True)

    assert (
        cmd.validate(
            validator,  # type: ignore[arg-type]
            state=sandbox_state,
            console=recording_console,
            source="a.txt",
            target="b.txt",
        )
        is True
    )
    assert "mover" in validator.calls[0][0]
