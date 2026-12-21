"""Testes unitários para os comandos de sistema ``ps``, ``kill``, ``info`` e ``ping``."""

import os
import platform
import subprocess
from types import SimpleNamespace
from typing import Any

import psutil
import pytest
from rich.console import Console

from shell_ia.core.exceptions import (
    HostWithoutResponseError,
    PermissionDeniedError,
    ProcessNotFoundError,
    ShellIAError,
    TimeoutExpiredError,
)
from shell_ia.state import ShellState
from shell_ia.wrappers.system.list_processes import ListProcessesCommand
from shell_ia.wrappers.system.stop_process import StopProcessCommand
from shell_ia.wrappers.system.system_info import SystemInfoCommand
from shell_ia.wrappers.system.test_connectivity import TestConnectivityCommand
from tests.conftest import StubValidator


def test_ps_orders_by_cpu_handles_none_and_non_positive_limit(
    sandbox_state: ShellState,
    recording_console: Console,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Valida ordenação por CPU, métricas ``None`` e ``limit <= 0`` listando todos os processos."""
    fake_procs = [
        SimpleNamespace(
            info={"pid": 10, "name": None, "cpu_percent": None, "memory_percent": None}
        ),
        SimpleNamespace(
            info={"pid": 20, "name": "python", "cpu_percent": 45.0, "memory_percent": 1.0}
        ),
        SimpleNamespace(
            info={"pid": 30, "name": "worker", "cpu_percent": 12.5, "memory_percent": 0.5}
        ),
    ]
    monkeypatch.setattr(psutil, "process_iter", lambda attrs: fake_procs)

    ListProcessesCommand().execute(sandbox_state, recording_console, limit=0)
    output = recording_console.export_text()

    assert "<desconhecido>" in output
    assert output.index("python") < output.index("worker") < output.index("<desconhecido>")


def test_kill_terminates_process_protects_critical_pids_and_validates(
    sandbox_state: ShellState,
    recording_console: Console,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Valida sucesso, ``NoSuchProcess``, ``AccessDenied``, proteção de PID e ``validate()``."""
    cmd = StopProcessCommand()

    with pytest.raises(PermissionDeniedError):
        cmd.execute(sandbox_state, recording_console, pid=1)

    with pytest.raises(PermissionDeniedError):
        cmd.execute(sandbox_state, recording_console, pid=os.getpid())

    terminated_pids: list[int] = []

    class FakeProcess:
        def __init__(self, pid: int) -> None:
            self.pid = pid

        def terminate(self) -> None:
            if self.pid == 404:
                raise psutil.NoSuchProcess(self.pid)
            if self.pid == 403:
                raise psutil.AccessDenied(self.pid)
            terminated_pids.append(self.pid)

    monkeypatch.setattr(psutil, "Process", FakeProcess)

    cmd.execute(sandbox_state, recording_console, pid=2222)
    assert terminated_pids == [2222]
    assert "encerrado com sucesso" in recording_console.export_text()

    with pytest.raises(ProcessNotFoundError):
        cmd.execute(sandbox_state, recording_console, pid=404)

    with pytest.raises(PermissionDeniedError, match="Permissão negada"):
        cmd.execute(sandbox_state, recording_console, pid=403)

    validator = StubValidator(answer=True)
    assert cmd.validate(validator, console=recording_console, pid=2222) is True  # type: ignore[arg-type]
    assert "2222" in validator.calls[0][0]


def test_system_info_handles_present_and_missing_cpu_metrics(
    sandbox_state: ShellState,
    recording_console: Console,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Valida exibição com ``cpu_freq`` preenchido, ``None`` e ausente no módulo ``psutil``."""
    monkeypatch.setattr(psutil, "cpu_freq", lambda: SimpleNamespace(current=3600.0), raising=False)
    monkeypatch.setattr(psutil, "cpu_count", lambda logical=True: 8)
    SystemInfoCommand().execute(sandbox_state, recording_console)
    output_ok = recording_console.export_text()
    assert "3600 MHz" in output_ok
    assert "8" in output_ok

    console_na = Console(record=True, width=240, force_terminal=False)
    monkeypatch.setattr(psutil, "cpu_freq", lambda: None, raising=False)
    monkeypatch.setattr(psutil, "cpu_count", lambda logical=True: None)
    SystemInfoCommand().execute(sandbox_state, console_na)
    assert "N/A" in console_na.export_text()

    console_no_attr = Console(record=True, width=240, force_terminal=False)
    monkeypatch.delattr(psutil, "cpu_freq", raising=False)
    SystemInfoCommand().execute(sandbox_state, console_no_attr)
    assert "N/A" in console_no_attr.export_text()


def test_ping_handles_success_failure_timeout_windows_posix_and_validation(
    sandbox_state: ShellState,
    recording_console: Console,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Valida segurança de argumentos, POSIX vs Windows, sucesso, falha e timeout configurável."""
    cmd = TestConnectivityCommand()

    with pytest.raises(ShellIAError, match="Host inválido"):
        cmd.execute(sandbox_state, recording_console, host="-i", count=1)

    with pytest.raises(ShellIAError, match="quantidade de pacotes"):
        cmd.execute(sandbox_state, recording_console, host="localhost", count=0)

    captured_cmds: list[list[str]] = []

    def fake_run_ok(args: list[str], **kwargs: Any) -> Any:
        captured_cmds.append(args)
        assert kwargs["timeout"] == 7
        return SimpleNamespace(returncode=0, stdout="64 bytes from 127.0.0.1: time=0.1 ms\n")

    monkeypatch.setattr(subprocess, "run", fake_run_ok)
    monkeypatch.setattr(platform, "system", lambda: "Linux")
    cmd.execute(sandbox_state, recording_console, host="127.0.0.1", count=2)
    assert captured_cmds[-1] == ["ping", "-c", "2", "--", "127.0.0.1"]
    assert "SUCESSO" in recording_console.export_text()

    monkeypatch.setattr(platform, "system", lambda: "Windows")
    cmd.execute(sandbox_state, recording_console, host="127.0.0.1", count=3)
    assert captured_cmds[-1] == ["ping", "-n", "3", "127.0.0.1"]

    monkeypatch.setattr(
        subprocess,
        "run",
        lambda *args, **kwargs: SimpleNamespace(returncode=1, stdout=""),
    )
    with pytest.raises(HostWithoutResponseError):
        cmd.execute(sandbox_state, recording_console, host="192.0.2.1", count=1)

    def raise_timeout(args: list[str], **kwargs: Any) -> Any:
        raise subprocess.TimeoutExpired(cmd=args, timeout=kwargs["timeout"])

    monkeypatch.setattr(subprocess, "run", raise_timeout)
    with pytest.raises(TimeoutExpiredError, match="7 segundos"):
        cmd.execute(sandbox_state, recording_console, host="localhost", count=1)
