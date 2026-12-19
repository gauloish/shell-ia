"""Fixtures compartilhadas para os testes unitários do Shell-IA."""

from collections.abc import Iterator
from pathlib import Path

import pytest
from rich.console import Console

from shell_ia.config import Settings
from shell_ia.state import ShellState


@pytest.fixture
def test_settings(tmp_path: Path) -> Settings:
    """Fornece uma instância de ``Settings`` isolada para testes.

    Args:
        tmp_path (Path): Diretório temporário fornecido pelo pytest.

    Returns:
        Settings: Configurações válidas com limites reduzidos para testes rápidos.
    """
    return Settings(
        _env_file=None,  # type: ignore[call-arg]
        gemini_api_key="chave-teste-valida",
        gemini_model="gemini-2.5-flash",
        shell_ia_history_file=tmp_path / ".history",
        shell_ia_ping_timeout=7,
        shell_ia_max_file_size_mb=1,
        shell_ia_cache_ttl=60,
        shell_ia_max_scan_items=1000,
        shell_ia_max_scan_depth=8,
    )


@pytest.fixture
def sandbox_state(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    test_settings: Settings,
) -> Iterator[ShellState]:
    """Cria um ``ShellState`` cuja ``$HOME`` e ``cwd`` apontam para um diretório temporário.

    Args:
        tmp_path (Path): Diretório temporário fornecido pelo pytest.
        monkeypatch (pytest.MonkeyPatch): Utilitário de patch do pytest.
        test_settings (Settings): Configurações isoladas da sessão.

    Yields:
        ShellState: Estado do shell pronto para testes seguros em disco.
    """
    original_cwd = Path.cwd()
    fake_home = (tmp_path / "home").resolve()
    fake_home.mkdir()

    monkeypatch.setattr(Path, "home", classmethod(lambda cls: fake_home))
    monkeypatch.chdir(fake_home)

    state = ShellState(settings=test_settings)
    try:
        yield state
    finally:
        monkeypatch.chdir(original_cwd)


@pytest.fixture
def recording_console() -> Console:
    """Retorna um ``Console`` Rich configurado para captura de texto sem escape ANSI.

    Returns:
        Console: Console com gravação ativa em memória.
    """
    return Console(record=True, width=120, force_terminal=False)
