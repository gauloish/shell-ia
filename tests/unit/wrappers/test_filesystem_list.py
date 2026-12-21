"""Testes unitários para o comando ``ls`` (``ListItemsCommand``) e utilitários de cache/tamanho."""

import time

import pytest
from rich.console import Console

from shell_ia.core.exceptions import PathNotFoundError
from shell_ia.state import ShellState
from shell_ia.wrappers.filesystem.list_items import (
    ListItemsCommand,
    _compute_directory_size,
    directory_size_cache,
    format_size,
    subdirectories_size_cache,
)


@pytest.fixture(autouse=True)
def _clean_ls_caches() -> None:
    """Limpa caches globais do módulo ``list_items`` antes de cada teste."""
    directory_size_cache.clear()
    subdirectories_size_cache.clear()


@pytest.mark.parametrize(
    ("size_bytes", "is_complete", "expected"),
    [
        (0, True, "0 B"),
        (512, True, "512 B"),
        (512, False, "~512 B"),
        (1024, True, "1.0 KB"),
        (2048, True, "2.0 KB"),
        (1024 * 1024, True, "1.0 MB"),
        (3 * 1024**3, False, "~3.0 GB"),
    ],
)
def test_format_size_units_and_approximation_prefix(
    size_bytes: int,
    is_complete: bool,
    expected: str,
) -> None:
    """Valida formatação legível de bytes até gigabytes e prefixo ``~`` quando aproximado."""
    assert format_size(size_bytes, is_complete=is_complete) == expected


def test_ls_lists_empty_directory_and_nonexistent_path(
    sandbox_state: ShellState,
    recording_console: Console,
) -> None:
    """Diretório vazio exibe ``(vazio)``; caminho inexistente lança ``PathNotFoundError``."""
    cmd = ListItemsCommand()
    empty_dir = sandbox_state.home / "vazio"
    empty_dir.mkdir()

    cmd.execute(sandbox_state, recording_console, str(empty_dir))
    assert "(vazio)" in recording_console.export_text()

    with pytest.raises(PathNotFoundError):
        cmd.execute(sandbox_state, recording_console, "nao_existe")


def test_ls_simple_hidden_symlinks_and_detailed_modes(
    sandbox_state: ShellState,
    recording_console: Console,
) -> None:
    """Valida modo simples, ``-a`` (ocultos e ``.``/``..``), symlink quebrado e modo ``-l``."""
    cmd = ListItemsCommand()
    workspace = sandbox_state.home / "ws"
    workspace.mkdir()

    (workspace / "visivel.txt").write_bytes(b"x" * 256)
    (workspace / ".oculto").write_text("segredo", encoding="utf-8")
    subdir_a = workspace / "sub_a"
    subdir_a.mkdir()
    (subdir_a / "arq1.bin").write_bytes(b"a" * 1024)
    subdir_b = workspace / "sub_b"
    subdir_b.mkdir()
    (subdir_b / "arq2.bin").write_bytes(b"b" * 2048)

    broken_link = workspace / "link_quebrado"
    broken_link.symlink_to(workspace / "destino_inexistente")

    # Modo simples omite ocultos mas exibe symlink quebrado.
    cmd.execute(sandbox_state, recording_console, str(workspace), detailed=False, show_hidden=False)
    simple_out = recording_console.export_text()
    assert "visivel.txt" in simple_out
    assert "link_quebrado" in simple_out
    assert ".oculto" not in simple_out

    # Modo detalhado com ocultos inclui .oculto, "." e "..", além dos tamanhos calculados.
    console_detailed = Console(record=True, width=240, force_terminal=False)
    cmd.execute(sandbox_state, console_detailed, str(workspace), detailed=True, show_hidden=True)
    detailed_out = console_detailed.export_text()
    assert ".oculto" in detailed_out
    assert "256 B" in detailed_out
    assert "1.0 KB" in detailed_out
    assert "2.0 KB" in detailed_out


def test_ls_reports_single_file_size_in_bytes(
    sandbox_state: ShellState,
    recording_console: Console,
) -> None:
    """Regressão: ``ls -l arquivo`` deve mostrar tamanho real em bytes em vez de ``0.0 kb``."""
    sample = sandbox_state.home / "pequeno.txt"
    sample.write_bytes(b"a" * 512)

    ListItemsCommand().execute(sandbox_state, recording_console, str(sample), detailed=True)
    assert "512 B" in recording_console.export_text()


def test_ls_cache_preservation_expiration_and_scan_limits(sandbox_state: ShellState) -> None:
    """Verifica preservação do cache entre diretórios, expiração por TTL e limite ``max_items``."""
    cmd = ListItemsCommand()
    dir_a = sandbox_state.home / "dir_a"
    dir_b = sandbox_state.home / "dir_b"
    sub_a = dir_a / "unico"
    sub_b = dir_b / "unico"
    sub_a.mkdir(parents=True)
    sub_b.mkdir(parents=True)

    for idx in range(5):
        (sub_a / f"f{idx}.txt").write_bytes(b"1234")
    (sub_b / "g.txt").write_bytes(b"123456")

    # Limite max_items=2 marca o resultado como aproximado (is_complete=False).
    partial_size, is_complete = _compute_directory_size(sub_a, max_items=2, max_depth=4)
    assert partial_size == 8
    assert is_complete is False

    # Calcular dir_b não pode apagar o cache de sub_a já registrado em directory_size_cache.
    cmd.get_subdirectories_size(dir_a, cache_ttl=300, max_items=100, max_depth=4)
    cmd.get_subdirectories_size(dir_b, cache_ttl=300, max_items=100, max_depth=4)
    assert sub_a in directory_size_cache
    assert sub_b in directory_size_cache

    # Simula expiração de TTL e valida limpeza automática.
    directory_size_cache[sub_a]["timestamp"] = time.time() - 999
    assert cmd.check_size_cache(sub_a, directory_size_cache, cache_ttl=60) is False
    cmd.clear_size_cache(directory_size_cache, cache_ttl=60)
    assert sub_a not in directory_size_cache
    assert sub_b in directory_size_cache
