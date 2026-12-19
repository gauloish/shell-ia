"""Testes unitários para carregamento e validação de configurações em ``shell_ia.config``."""

from pathlib import Path

import pytest

from shell_ia.config import load_settings
from shell_ia.core.exceptions import ConfigurationError


def test_load_settings_from_env_file(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Garante o carregamento correto de variáveis a partir de um arquivo ``.env``."""
    for var in (
        "GEMINI_API_KEY",
        "GEMINI_MODEL",
        "SHELL_IA_PING_TIMEOUT",
        "SHELL_IA_MAX_FILE_SIZE_MB",
    ):
        monkeypatch.delenv(var, raising=False)

    env_file = tmp_path / ".env"
    env_file.write_text(
        "GEMINI_API_KEY=minha-chave-secreta\n"
        "GEMINI_MODEL=gemini-2.5-pro\n"
        "SHELL_IA_PING_TIMEOUT=15\n"
        "SHELL_IA_MAX_FILE_SIZE_MB=10\n",
        encoding="utf-8",
    )

    settings = load_settings(env_file=env_file)

    assert settings.gemini_api_key.get_secret_value() == "minha-chave-secreta"
    assert "minha-chave-secreta" not in repr(settings)
    assert settings.gemini_model == "gemini-2.5-pro"
    assert settings.shell_ia_ping_timeout == 15
    assert settings.max_file_size_bytes == 10 * 1024 * 1024


def test_env_variable_takes_precedence_over_dotenv(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Verifica que variáveis exportadas no ambiente têm precedência sobre o ``.env``."""
    monkeypatch.setenv("GEMINI_API_KEY", "chave-do-sistema")
    monkeypatch.setenv("GEMINI_MODEL", "modelo-do-sistema")

    env_file = tmp_path / ".env"
    env_file.write_text(
        "GEMINI_API_KEY=chave-do-arquivo\nGEMINI_MODEL=modelo-do-arquivo\n",
        encoding="utf-8",
    )

    settings = load_settings(env_file=env_file)

    assert settings.gemini_api_key.get_secret_value() == "chave-do-sistema"
    assert settings.gemini_model == "modelo-do-sistema"


def test_load_settings_missing_api_key_raises_configuration_error(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Garante que a ausência de ``GEMINI_API_KEY`` dispara ``ConfigurationError``."""
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)

    with pytest.raises(ConfigurationError, match="GEMINI_API_KEY"):
        load_settings(env_file=None)


def test_load_settings_rejects_blank_api_key_and_invalid_timeout(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Garante rejeição de chave vazia e valores numéricos fora do domínio válido."""
    monkeypatch.setenv("GEMINI_API_KEY", "   ")
    with pytest.raises(ConfigurationError):
        load_settings(env_file=None)

    monkeypatch.setenv("GEMINI_API_KEY", "chave-valida")
    monkeypatch.setenv("SHELL_IA_PING_TIMEOUT", "0")
    with pytest.raises(ConfigurationError, match="SHELL_IA_PING_TIMEOUT"):
        load_settings(env_file=None)
