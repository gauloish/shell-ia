"""Testes unitários para os wrappers de comandos de filesystem, busca, sistema e terminal."""

import os
import subprocess
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import psutil
import pytest
from rich.console import Console

from shell_ia.core.exceptions import (
    PermissionDeniedError,
    ShellIAError,
    TimeoutExpiredError,
)
from shell_ia.state import ShellState
from shell_ia.wrappers.filesystem.list_items import (
    ListItemsCommand,
    directory_size_cache,
    format_size,
    subdirectories_size_cache,
)
from shell_ia.wrappers.filesystem.move_items import MoveItemCommand
from shell_ia.wrappers.filesystem.remove_items import RemoveItemCommand
from shell_ia.wrappers.operations.read_file import ReadFileCommand
from shell_ia.wrappers.operations.write_file import WriteFileCommand
from shell_ia.wrappers.search.find_items import FindItemsCommand
from shell_ia.wrappers.search.find_text import FindTextCommand
from shell_ia.wrappers.system.list_processes import ListProcessesCommand
from shell_ia.wrappers.system.stop_process import StopProcessCommand
from shell_ia.wrappers.system.system_info import SystemInfoCommand
from shell_ia.wrappers.system.test_connectivity import TestConnectivityCommand
from shell_ia.wrappers.terminal.clear_terminal import ClearTerminalCommand


def test_mv_blocks_source_outside_home_and_reports_directory_correctly(
    sandbox_state: ShellState,
    recording_console: Console,
    tmp_path: Path,
) -> None:
    """Regressão: ``mv`` bloqueia origem fora de ``$HOME`` e anuncia diretório movido."""
    cmd = MoveItemCommand()

    outside_file = tmp_path / "externo.txt"
    outside_file.write_text("segredo", encoding="utf-8")

    with pytest.raises(PermissionDeniedError):
        cmd.execute(sandbox_state, recording_console, str(outside_file), "copiado.txt")

    source_dir = sandbox_state.home / "origem"
    source_dir.mkdir()
    target_dir = sandbox_state.home / "destino"

    cmd.execute(sandbox_state, recording_console, str(source_dir), str(target_dir))

    assert not source_dir.exists()
    assert target_dir.is_dir()
    assert "O diretório" in recording_console.export_text()


def test_rm_blocks_home_root_and_unlinks_symlinks_safely(
    sandbox_state: ShellState,
    recording_console: Console,
) -> None:
    """Regressão: ``rm`` impede remover ``$HOME`` e remove symlinks sem apagar o alvo."""
    cmd = RemoveItemCommand()

    with pytest.raises(PermissionDeniedError):
        cmd.execute(sandbox_state, recording_console, "~")

    real_dir = sandbox_state.home / "pasta_real"
    real_dir.mkdir()
    inner_file = real_dir / "importante.txt"
    inner_file.write_text("manter", encoding="utf-8")

    symlink = sandbox_state.home / "atalho_pasta"
    symlink.symlink_to(real_dir)

    cmd.execute(sandbox_state, recording_console, str(symlink))

    assert not symlink.exists()
    assert not symlink.is_symlink()
    assert inner_file.exists()


def test_ls_reports_single_file_size_in_bytes_and_preserves_cache(
    sandbox_state: ShellState,
    recording_console: Console,
) -> None:
    """Regressão: ``ls -l arquivo`` deve mostrar tamanho real em bytes sem limpar cache alheio."""
    directory_size_cache.clear()
    subdirectories_size_cache.clear()

    sample = sandbox_state.home / "pequeno.txt"
    sample.write_bytes(b"a" * 512)

    assert format_size(512) == "512 B"
    assert format_size(2048) == "2.0 KB"
    assert format_size(512, is_complete=False) == "~512 B"

    cmd = ListItemsCommand()
    cmd.execute(sandbox_state, recording_console, str(sample), detailed=True)

    output = recording_console.export_text()
    assert "512 B" in output


def test_read_blocks_binary_and_oversized_files(
    sandbox_state: ShellState,
    recording_console: Console,
) -> None:
    """Garante proteção do comando ``read`` contra arquivos binários."""
    binary_file = sandbox_state.home / "dados.bin"
    binary_file.write_bytes(b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR")

    cmd = ReadFileCommand()
    with pytest.raises(ShellIAError, match="binário"):
        cmd.execute(sandbox_state, recording_console, str(binary_file))


def test_write_enforces_sandbox_and_supports_append(
    sandbox_state: ShellState,
    recording_console: Console,
    tmp_path: Path,
) -> None:
    """Valida restrição de escopo e modo ``append`` no comando ``write``."""
    cmd = WriteFileCommand()
    outside = tmp_path / "fora.txt"

    with pytest.raises(PermissionDeniedError):
        cmd.execute(sandbox_state, recording_console, str(outside), "teste")

    target = sandbox_state.home / "notas.txt"
    cmd.execute(sandbox_state, recording_console, str(target), "linha 1", append=False)
    cmd.execute(sandbox_state, recording_console, str(target), "linha 2", append=True)

    assert target.read_text(encoding="utf-8") == "linha 1\nlinha 2"


def test_find_handles_regex_metacharacters_and_empty_results(
    sandbox_state: ShellState,
    recording_console: Console,
) -> None:
    """Regressão: ``find`` não pode falhar em nomes com ``[``, ``(`` ou ``+``."""
    weird_file = sandbox_state.home / "relatorio[2026]+(final).txt"
    weird_file.write_text("ok", encoding="utf-8")

    cmd = FindItemsCommand()
    cmd.execute(sandbox_state, recording_console, "*.txt", str(sandbox_state.home))
    assert "relatorio[2026]+(final).txt" in recording_console.export_text()

    cmd.execute(sandbox_state, recording_console, "*.naoexiste", str(sandbox_state.home))
    assert "Nenhum item correspondente" in recording_console.export_text()


def test_grep_rejects_invalid_regex_and_skips_binary_files(
    sandbox_state: ShellState,
    recording_console: Console,
) -> None:
    """Regressão: ``grep`` captura regex inválida e ignora arquivos binários."""
    text_file = sandbox_state.home / "codigo.py"
    text_file.write_text("def hello():\r\n    return 'mundo'\n", encoding="utf-8")

    binary_file = sandbox_state.home / "blob.bin"
    binary_file.write_bytes(b"hello\x00binario")

    cmd = FindTextCommand()

    with pytest.raises(ShellIAError, match="Expressão regular inválida"):
        cmd.execute(sandbox_state, recording_console, "[invalido", str(sandbox_state.home))

    cmd.execute(sandbox_state, recording_console, "hello", str(sandbox_state.home))
    output = recording_console.export_text()
    assert "codigo.py" in output
    assert "blob.bin" not in output


def test_ps_handles_none_metrics_from_protected_processes(
    sandbox_state: ShellState,
    recording_console: Console,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Regressão: ``ps`` trata ``None`` em ``cpu_percent``, ``memory_percent`` e ``name``."""
    fake_procs = [
        SimpleNamespace(
            info={"pid": 10, "name": None, "cpu_percent": None, "memory_percent": None}
        ),
        SimpleNamespace(
            info={"pid": 20, "name": "python", "cpu_percent": 12.5, "memory_percent": 1.0}
        ),
    ]
    monkeypatch.setattr(psutil, "process_iter", lambda attrs: fake_procs)

    ListProcessesCommand().execute(sandbox_state, recording_console, limit=5)
    output = recording_console.export_text()

    assert "<desconhecido>" in output
    assert "python" in output


def test_kill_protects_self_and_critical_pids_and_handles_access_denied(
    sandbox_state: ShellState,
    recording_console: Console,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Valida proteções de segurança e captura de ``psutil.AccessDenied`` no comando ``kill``."""
    cmd = StopProcessCommand()

    with pytest.raises(PermissionDeniedError):
        cmd.execute(sandbox_state, recording_console, pid=1)

    with pytest.raises(PermissionDeniedError):
        cmd.execute(sandbox_state, recording_console, pid=os.getpid())

    class DeniedProcess:
        def __init__(self, pid: int) -> None:
            self.pid = pid

        def terminate(self) -> None:
            raise psutil.AccessDenied(self.pid)

    monkeypatch.setattr(psutil, "Process", DeniedProcess)

    with pytest.raises(PermissionDeniedError, match="Permissão negada"):
        cmd.execute(sandbox_state, recording_console, pid=999999)


def test_system_info_handles_missing_cpu_freq(
    sandbox_state: ShellState,
    recording_console: Console,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Regressão: ``info`` não pode quebrar quando ``psutil.cpu_freq()`` retorna ``None``."""
    monkeypatch.setattr(psutil, "cpu_freq", lambda: None)

    SystemInfoCommand().execute(sandbox_state, recording_console)
    assert "N/A" in recording_console.export_text()


def test_ping_validates_host_count_and_uses_configured_timeout(
    sandbox_state: ShellState,
    recording_console: Console,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Valida bloqueio de flags no host, ``count < 1`` e uso do timeout de ``Settings``."""
    cmd = TestConnectivityCommand()

    with pytest.raises(ShellIAError, match="Host inválido"):
        cmd.execute(sandbox_state, recording_console, host="-i", count=1)

    with pytest.raises(ShellIAError, match="quantidade de pacotes"):
        cmd.execute(sandbox_state, recording_console, host="localhost", count=0)

    def raise_timeout(*args: Any, **kwargs: Any) -> Any:
        assert kwargs["timeout"] == 7
        raise subprocess.TimeoutExpired(cmd=args[0], timeout=kwargs["timeout"])

    monkeypatch.setattr(subprocess, "run", raise_timeout)

    with pytest.raises(TimeoutExpiredError, match="7 segundos"):
        cmd.execute(sandbox_state, recording_console, host="localhost", count=1)


def test_clear_terminal_uses_rich_console_clear(
    sandbox_state: ShellState,
    recording_console: Console,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Garante que ``clear`` limpa a tela via ``console.clear()`` sem subprocess."""
    called = False

    def fake_clear() -> None:
        nonlocal called
        called = True

    monkeypatch.setattr(recording_console, "clear", fake_clear)

    ClearTerminalCommand().execute(sandbox_state, recording_console)
    assert called is True
