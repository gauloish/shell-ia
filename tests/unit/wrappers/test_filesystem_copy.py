"""Testes unitários para o comando ``cp`` (``CopyItemCommand``)."""

from pathlib import Path

import pytest
from rich.console import Console

from shell_ia.core.exceptions import (
    PathNotADirectoryError,
    PathNotFoundError,
    PermissionDeniedError,
    ShellIAError,
)
from shell_ia.state import ShellState
from shell_ia.wrappers.filesystem.copy_items import CopyItemCommand
from tests.conftest import StubValidator


def test_cp_copies_file_and_directory_recursively(
    sandbox_state: ShellState,
    recording_console: Console,
) -> None:
    """Valida cópia de arquivo único e cópia recursiva de diretórios (``dirs_exist_ok``)."""
    cmd = CopyItemCommand()

    src_file = sandbox_state.home / "origem.txt"
    src_file.write_text("conteúdo original", encoding="utf-8")
    dst_file = sandbox_state.home / "copia.txt"

    cmd.execute(sandbox_state, recording_console, str(src_file), str(dst_file))
    assert dst_file.read_text(encoding="utf-8") == "conteúdo original"
    assert "O arquivo" in recording_console.export_text()

    src_dir = sandbox_state.home / "pasta_src"
    (src_dir / "sub").mkdir(parents=True)
    (src_dir / "sub" / "dado.txt").write_text("aninhado", encoding="utf-8")
    dst_dir = sandbox_state.home / "pasta_dst"

    cmd.execute(sandbox_state, recording_console, str(src_dir), str(dst_dir))
    assert (dst_dir / "sub" / "dado.txt").read_text(encoding="utf-8") == "aninhado"
    assert "O diretório" in recording_console.export_text()


def test_cp_enforces_sandbox_and_error_cases(
    sandbox_state: ShellState,
    recording_console: Console,
    tmp_path: Path,
) -> None:
    """Valida bloqueio fora de ``$HOME``, origem inexistente, mesmo arquivo e dir sobre arquivo."""
    cmd = CopyItemCommand()
    src_file = sandbox_state.home / "a.txt"
    src_file.write_text("abc", encoding="utf-8")

    with pytest.raises(PermissionDeniedError):
        cmd.execute(sandbox_state, recording_console, str(src_file), str(tmp_path / "fora.txt"))

    with pytest.raises(PathNotFoundError):
        cmd.execute(sandbox_state, recording_console, "inexistente.txt", "destino.txt")

    with pytest.raises(ShellIAError, match="mesmo arquivo"):
        cmd.execute(sandbox_state, recording_console, str(src_file), str(src_file))

    with pytest.raises(PathNotFoundError):
        cmd.execute(sandbox_state, recording_console, str(src_file), "pai_inexistente/alvo.txt")

    src_dir = sandbox_state.home / "pasta"
    src_dir.mkdir()
    with pytest.raises(PathNotADirectoryError):
        cmd.execute(sandbox_state, recording_console, str(src_dir), str(src_file))


def test_cp_validate_builds_confirmation_question(
    sandbox_state: ShellState,
    recording_console: Console,
) -> None:
    """``validate()`` deve formatar a pergunta com origem e destino resolvidos."""
    cmd = CopyItemCommand()
    validator = StubValidator(answer=True)

    approved = cmd.validate(
        validator,  # type: ignore[arg-type]
        state=sandbox_state,
        console=recording_console,
        source="a.txt",
        target="b.txt",
    )

    assert approved is True
    assert len(validator.calls) == 1
    assert "copiar" in validator.calls[0][0]
