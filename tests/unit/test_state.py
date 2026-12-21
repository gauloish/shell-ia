"""Testes unitários abrangentes para ``ShellState`` (plataforma, segurança, CWD e sandbox)."""

import ctypes
import getpass
import os
import platform
from pathlib import Path
from types import SimpleNamespace

import pytest

from shell_ia.core.exceptions import (
    ExpandPathError,
    PathNotADirectoryError,
    PathNotFoundError,
    PermissionDeniedError,
    ShellIAError,
    ShellSecurityError,
    SymbolicLinkLoopError,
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


def test_shell_state_windows_admin_detection_and_normal_user(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Valida detecção de Administrador no Windows via ``ctypes.windll``."""
    fake_home = (tmp_path / "win_home").resolve()
    fake_home.mkdir()

    monkeypatch.setattr(platform, "system", lambda: "Windows")
    monkeypatch.setattr(Path, "home", classmethod(lambda cls: fake_home))
    monkeypatch.chdir(fake_home)

    def make_windll(is_admin: bool) -> SimpleNamespace:
        class AdminFn:
            restype = None

            def __call__(self) -> bool:
                return is_admin

        return SimpleNamespace(shell32=SimpleNamespace(IsUserAnAdmin=AdminFn()))

    monkeypatch.setattr(ctypes, "windll", make_windll(True), raising=False)
    with pytest.raises(ShellSecurityError, match="superusuário"):
        ShellState()

    monkeypatch.setattr(ctypes, "windll", make_windll(False), raising=False)
    state = ShellState()
    assert state.system == "Windows"
    assert state.display_system == "Windows"


def test_shell_state_rejects_unsupported_platform(monkeypatch: pytest.MonkeyPatch) -> None:
    """Sistemas operacionais fora de Windows/Linux/Darwin devem levantar ``SystemSupportError``."""
    monkeypatch.setattr(platform, "system", lambda: "FreeBSD")

    with pytest.raises(SystemSupportError, match="FreeBSD"):
        ShellState()


def test_shell_state_blocks_root_execution(monkeypatch: pytest.MonkeyPatch) -> None:
    """Execução como ``root`` em POSIX deve levantar ``ShellSecurityError``."""
    monkeypatch.setattr(platform, "system", lambda: "Linux")
    monkeypatch.setattr(os, "geteuid", lambda: 0, raising=False)

    with pytest.raises(ShellSecurityError, match="root"):
        ShellState()


def test_shell_state_blocks_missing_home_and_handles_getuser_fallback(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Garante erro de segurança sem ``$HOME`` e fallback ``N/A`` quando ``getuser()`` falha."""
    monkeypatch.setattr(platform, "system", lambda: "Linux")
    monkeypatch.setattr(os, "geteuid", lambda: 1000, raising=False)
    monkeypatch.setattr(getpass, "getuser", lambda: (_ for _ in ()).throw(OSError("sem tty")))
    monkeypatch.setattr(
        Path,
        "home",
        classmethod(lambda cls: (_ for _ in ()).throw(RuntimeError("no home"))),
    )

    with pytest.raises(ShellSecurityError, match=r"\$HOME"):
        ShellState()

    fake_home = (tmp_path / "home_ok").resolve()
    fake_home.mkdir()
    monkeypatch.setattr(Path, "home", classmethod(lambda cls: fake_home))
    monkeypatch.chdir(fake_home)

    state = ShellState()
    assert state.username == "N/A"


def test_set_cwd_and_display_cwd_and_reset_cwd(
    sandbox_state: ShellState,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Valida navegação de diretórios, formatação do prompt e sincronização de ``reset_cwd``."""
    sub = sandbox_state.home / "projetos" / "app"
    sub.mkdir(parents=True)
    arquivo = sandbox_state.home / "nota.txt"
    arquivo.write_text("oi", encoding="utf-8")

    assert sandbox_state.get_display_cwd(short=True) == "~"
    assert sandbox_state.get_display_cwd(short=False) == str(sandbox_state.home)

    sandbox_state.set_cwd("projetos/app")
    assert sandbox_state.get_cwd() == sub
    assert sandbox_state.get_display_cwd(short=True) == str(Path("~") / "projetos" / "app")

    outside_dir = (tmp_path / "externo").resolve()
    outside_dir.mkdir()
    sandbox_state.set_cwd(str(outside_dir))
    assert sandbox_state.get_display_cwd(short=True) == str(outside_dir)

    with pytest.raises(PathNotFoundError):
        sandbox_state.set_cwd("nao_existe")

    with pytest.raises(PathNotADirectoryError):
        sandbox_state.set_cwd(str(arquivo))

    with monkeypatch.context() as mp:
        mp.setattr(os, "chdir", lambda _: (_ for _ in ()).throw(PermissionError("negado")))
        with pytest.raises(PermissionDeniedError):
            sandbox_state.set_cwd(str(sub))

        mp.setattr(os, "chdir", lambda _: (_ for _ in ()).throw(OSError("io")))
        with pytest.raises(ShellIAError, match="Falha inesperada"):
            sandbox_state.set_cwd(str(sub))


def test_reset_cwd_falls_back_to_home_when_cwd_unavailable(
    sandbox_state: ShellState,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Se ``Path.cwd()`` falhar, ``reset_cwd()`` deve retornar o processo para ``$HOME``."""
    monkeypatch.setattr(
        Path,
        "cwd",
        classmethod(lambda cls: (_ for _ in ()).throw(FileNotFoundError("removido"))),
    )

    sandbox_state.reset_cwd()
    assert sandbox_state.get_cwd() == sandbox_state.home


def test_resolve_path_handles_symlinks_and_error_conditions(
    sandbox_state: ShellState,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Valida ``follow_symlinks=False`` e conversão de ``RuntimeError``/``PermissionError``."""
    real_dir = sandbox_state.home / "real"
    real_dir.mkdir()
    link = sandbox_state.home / "atalho"
    link.symlink_to(real_dir)

    assert sandbox_state.resolve_path("atalho", follow_symlinks=True) == real_dir
    assert sandbox_state.resolve_path("atalho", follow_symlinks=False) == link

    monkeypatch.setattr(
        Path,
        "expanduser",
        lambda self: (_ for _ in ()).throw(RuntimeError("expand falhou")),
    )
    with pytest.raises(ExpandPathError):
        sandbox_state.resolve_path("~invalido")

    monkeypatch.undo()
    monkeypatch.setattr(
        Path,
        "resolve",
        lambda self, strict=False: (_ for _ in ()).throw(RuntimeError("symlink loop")),
    )
    with pytest.raises(SymbolicLinkLoopError):
        sandbox_state.resolve_path("qualquer")


def test_check_path_scope_and_output_flags(
    sandbox_state: ShellState,
    tmp_path: Path,
) -> None:
    """Valida sandbox ``$HOME``, symlinks externos e ciclo de flags de saída."""
    inside = sandbox_state.home / "subdir" / "arquivo.txt"
    outside = (tmp_path / "fora.txt").resolve()
    outside.write_text("x", encoding="utf-8")

    symlink_to_outside = sandbox_state.home / "link_externo"
    symlink_to_outside.symlink_to(outside)

    assert sandbox_state.check_path_scope(inside) is True
    assert sandbox_state.check_path_scope(outside) is False
    assert sandbox_state.check_path_scope(sandbox_state.home, allow_home_root=True) is True
    assert sandbox_state.check_path_scope(sandbox_state.home, allow_home_root=False) is False
    # Seguindo symlink aponta para fora; sem seguir valida o próprio link dentro de $HOME.
    assert sandbox_state.check_path_scope(symlink_to_outside, follow_symlinks=True) is False
    assert sandbox_state.check_path_scope(symlink_to_outside, follow_symlinks=False) is True

    assert sandbox_state.get_output() is False
    sandbox_state.set_output()
    assert sandbox_state.get_output() is True
    sandbox_state.reset_output()
    assert sandbox_state.get_output() is False
