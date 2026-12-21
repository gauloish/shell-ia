"""Testes unitários para os comandos de operações de arquivo ``read`` e ``write``."""

from pathlib import Path

import pytest
from rich.console import Console
from rich.panel import Panel

from shell_ia.core.exceptions import (
    PathNotAFileError,
    PathNotFoundError,
    PermissionDeniedError,
    ShellIAError,
)
from shell_ia.state import ShellState
from shell_ia.wrappers.operations.read_file import ReadFileCommand
from shell_ia.wrappers.operations.write_file import WriteFileCommand
from tests.conftest import StubValidator


def test_read_displays_text_and_handles_errors_binary_and_oversized(
    sandbox_state: ShellState,
    recording_console: Console,
) -> None:
    """Valida leitura de texto, bloqueio de binários/arquivos grandes e erros de caminho."""
    cmd = ReadFileCommand()

    text_file = sandbox_state.home / "script.py"
    text_file.write_text("print('olá mundo')\n", encoding="utf-8")
    cmd.execute(sandbox_state, recording_console, str(text_file))
    output = recording_console.export_text()
    assert "Conteúdo de" in output
    assert "olá mundo" in output

    binary_file = sandbox_state.home / "dados.bin"
    binary_file.write_bytes(b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR")
    with pytest.raises(ShellIAError, match="binário"):
        cmd.execute(sandbox_state, recording_console, str(binary_file))

    # test_settings define shell_ia_max_file_size_mb=1 (1 MB).
    large_file = sandbox_state.home / "grande.txt"
    large_file.write_bytes(b"a" * (1024 * 1024 + 10))
    with pytest.raises(ShellIAError, match="excede o limite"):
        cmd.execute(sandbox_state, recording_console, str(large_file))

    with pytest.raises(PathNotFoundError):
        cmd.execute(sandbox_state, recording_console, "ausente.txt")

    folder = sandbox_state.home / "pasta"
    folder.mkdir()
    with pytest.raises(PathNotAFileError):
        cmd.execute(sandbox_state, recording_console, str(folder))


def test_write_overwrites_appends_enforces_sandbox_and_validates_with_preview(
    sandbox_state: ShellState,
    recording_console: Console,
    tmp_path: Path,
) -> None:
    """Valida sobrescrita, append, sandbox, diretório alvo, pai ausente e prévia em ``validate``."""
    cmd = WriteFileCommand()
    outside = tmp_path / "fora.txt"

    with pytest.raises(PermissionDeniedError):
        cmd.execute(sandbox_state, recording_console, str(outside), "teste")

    folder = sandbox_state.home / "pasta"
    folder.mkdir()
    with pytest.raises(PathNotAFileError):
        cmd.execute(sandbox_state, recording_console, str(folder), "texto")

    with pytest.raises(PathNotFoundError):
        cmd.execute(sandbox_state, recording_console, "pai_ausente/arquivo.txt", "texto")

    target = sandbox_state.home / "notas.txt"
    cmd.execute(sandbox_state, recording_console, str(target), "linha 1", append=False)
    cmd.execute(sandbox_state, recording_console, str(target), "linha 2", append=True)
    assert target.read_text(encoding="utf-8") == "linha 1\nlinha 2"

    cmd.execute(sandbox_state, recording_console, str(target), "substituído", append=False)
    assert target.read_text(encoding="utf-8") == "substituído"

    validator = StubValidator(answer=True)
    approved = cmd.validate(
        validator,  # type: ignore[arg-type]
        state=sandbox_state,
        console=recording_console,
        path="notas.py",
        content="x = 1\n",
        append=True,
    )
    assert approved is True
    question, preview = validator.calls[0]
    assert "anexar" in question
    assert isinstance(preview, Panel)
