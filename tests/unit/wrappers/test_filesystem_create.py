"""Testes unitários para os comandos ``touch`` e ``mkdir``."""

from pathlib import Path

import pytest
from rich.console import Console

from shell_ia.core.exceptions import (
    DirectoryExistsError,
    PathNotFoundError,
    PermissionDeniedError,
)
from shell_ia.state import ShellState
from shell_ia.wrappers.filesystem.create_items import (
    CreateDirectoryCommand,
    CreateFileCommand,
)
from tests.conftest import StubValidator


def test_touch_creates_updates_enforces_sandbox_and_validates(
    sandbox_state: ShellState,
    recording_console: Console,
    tmp_path: Path,
) -> None:
    """Valida criação, atualização de arquivo existente, pai ausente, sandbox e ``validate()``."""
    cmd = CreateFileCommand()
    target = sandbox_state.home / "novo.txt"

    cmd.execute(sandbox_state, recording_console, str(target))
    assert target.exists()
    assert "foi criado" in recording_console.export_text()

    cmd.execute(sandbox_state, recording_console, str(target))
    output = recording_console.export_text()
    assert "já existe e foi" in output
    assert "atualizado." in output

    with pytest.raises(PermissionDeniedError):
        cmd.execute(sandbox_state, recording_console, str(tmp_path / "fora.txt"))

    with pytest.raises(PathNotFoundError):
        cmd.execute(sandbox_state, recording_console, "pasta_inexistente/novo.txt")

    validator = StubValidator(answer=True)
    assert (
        cmd.validate(
            validator,  # type: ignore[arg-type]
            state=sandbox_state,
            console=recording_console,
            path="novo.txt",
        )
        is True
    )
    assert "criar o arquivo" in validator.calls[0][0]


def test_mkdir_creates_nested_blocks_duplicate_enforces_sandbox_and_validates(
    sandbox_state: ShellState,
    recording_console: Console,
    tmp_path: Path,
) -> None:
    """Valida criação de diretórios aninhados, duplicata, sandbox e ``validate()``."""
    cmd = CreateDirectoryCommand()
    nested = sandbox_state.home / "nivel1" / "nivel2"

    cmd.execute(sandbox_state, recording_console, str(nested))
    assert nested.is_dir()
    assert "foi criado" in recording_console.export_text()

    with pytest.raises(DirectoryExistsError):
        cmd.execute(sandbox_state, recording_console, str(nested))

    with pytest.raises(PermissionDeniedError):
        cmd.execute(sandbox_state, recording_console, str(tmp_path / "pasta_fora"))

    validator = StubValidator(answer=False)
    assert (
        cmd.validate(
            validator,  # type: ignore[arg-type]
            state=sandbox_state,
            console=recording_console,
            path="nova_pasta",
        )
        is False
    )
    assert "criar o diretório" in validator.calls[0][0]
