"""Testes unitários para ``ShellState`` e hierarquia de exceções."""

import os
import platform
from pathlib import Path

import pytest

from shell_ia.core.exceptions import (
    PathNotFoundError,
    ShellSecurityError,
    SystemSupportError,
)
from shell_ia.state import ShellState


def test_shell_state_supports_macos_darwin(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Regressão: ``Darwin`` não pode disparar ``SystemSupportError`` ao iniciar no macOS."""
    fake_home = (tmp_path / "macos_home").resolve()
    fake_home.mkdir()

    monkeypatch.setattr(platform, "system", lambda: "Darwin")
    monkeypatch.setattr(os, "geteuid", lambda: 1000, raising=False)
    monkeypatch.setattr(Path, "home", classmethod(lambda cls: fake_home))
    monkeypatch.chdir(fake_home)

    state = ShellState()

    assert state.system == "Darwin"
    assert state.display_system == "macOS"
    assert state.home == fake_home


def test_shell_state_rejects_unsupported_platform(monkeypatch: pytest.MonkeyPatch) -> None:
    """Verifica rejeição de sistemas operacionais não suportados."""
    monkeypatch.setattr(platform, "system", lambda: "FreeBSD")

    with pytest.raises(SystemSupportError, match="FreeBSD"):
        ShellState()


def test_shell_state_blocks_root_execution(monkeypatch: pytest.MonkeyPatch) -> None:
    """Garante que execução como superusuário ``root`` levanta ``ShellSecurityError``."""
    monkeypatch.setattr(platform, "system", lambda: "Linux")
    monkeypatch.setattr(os, "geteuid", lambda: 0, raising=False)

    with pytest.raises(ShellSecurityError, match="superusuário"):
        ShellState()


def test_check_path_scope_enforces_sandbox_and_home_root_protection(
    sandbox_state: ShellState,
    tmp_path: Path,
) -> None:
    """Valida a política de sandbox ``$HOME``, incluindo ``allow_home_root=False``."""
    inside = sandbox_state.home / "subdir" / "arquivo.txt"
    outside = (tmp_path / "fora.txt").resolve()

    assert sandbox_state.check_path_scope(inside) is True
    assert sandbox_state.check_path_scope(outside) is False
    assert sandbox_state.check_path_scope(sandbox_state.home, allow_home_root=True) is True
    assert sandbox_state.check_path_scope(sandbox_state.home, allow_home_root=False) is False


def test_shell_ia_error_format_updates_str_and_message() -> None:
    """Garante que ``ShellIAError.format()`` sincroniza ``self.message`` e ``str(exc)``."""
    exc = PathNotFoundError().format("/caminho/inexistente")

    assert exc.message == "O caminho /caminho/inexistente não foi encontrado"
    assert str(exc) == exc.message
