"""Testes unitários para carregamento e validação multi-provedor em ``shell_ia.config``."""

from pathlib import Path

import pytest

from shell_ia.config import DEFAULT_MODELS, load_settings
from shell_ia.core.exceptions import ConfigurationError

_ENV_VARS_TO_CLEAR = (
    "LLM_PROVIDER",
    "LLM_MODEL",
    "LLM_BASE_URL",
    "LLM_MAX_TOKENS",
    "LLM_TIMEOUT",
    "GEMINI_API_KEY",
    "GEMINI_MODEL",
    "OPENAI_API_KEY",
    "ANTHROPIC_API_KEY",
    "SHELL_IA_PING_TIMEOUT",
    "SHELL_IA_MAX_FILE_SIZE_MB",
    "SHELL_IA_HISTORY_FILE",
    "SHELL_IA_MEMORY_ENABLED",
    "SHELL_IA_MEMORY_MAX_TURNS",
    "SHELL_IA_MEMORY_MAX_OUTPUT_CHARS",
    "SHELL_IA_MEMORY_COMPACTION_ENABLED",
    "SHELL_IA_MEMORY_COMPACTION_BATCH_SIZE",
    "SHELL_IA_MEMORY_MAX_SUMMARY_CHARS",
    "SHELL_IA_LLM_VALIDATION_ENABLED",
)


def _clear_env(monkeypatch: pytest.MonkeyPatch) -> None:
    for var in _ENV_VARS_TO_CLEAR:
        monkeypatch.delenv(var, raising=False)


def test_load_settings_gemini_defaults_and_legacy_model(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Garante carregamento padrão do Gemini e retrocompatibilidade com ``GEMINI_MODEL``."""
    _clear_env(monkeypatch)
    env_file = tmp_path / ".env"
    env_file.write_text(
        "GEMINI_API_KEY=chave-gemini-secreta\n"
        "GEMINI_MODEL=gemini-2.5-pro\n"
        "SHELL_IA_PING_TIMEOUT=15\n"
        "SHELL_IA_MAX_FILE_SIZE_MB=10\n",
        encoding="utf-8",
    )

    settings = load_settings(env_file=env_file)

    assert settings.llm_provider == "gemini"
    assert settings.active_model == "gemini-2.5-pro"
    assert settings.active_api_key == "chave-gemini-secreta"
    assert "chave-gemini-secreta" not in repr(settings)
    assert settings.shell_ia_ping_timeout == 15
    assert settings.max_file_size_bytes == 10 * 1024 * 1024


@pytest.mark.parametrize(
    ("provider", "key_var", "expected_model"),
    [
        ("gemini", "GEMINI_API_KEY", DEFAULT_MODELS["gemini"]),
        ("openai", "OPENAI_API_KEY", DEFAULT_MODELS["openai"]),
        ("anthropic", "ANTHROPIC_API_KEY", DEFAULT_MODELS["anthropic"]),
    ],
)
def test_load_settings_default_model_per_provider(
    monkeypatch: pytest.MonkeyPatch,
    provider: str,
    key_var: str,
    expected_model: str,
) -> None:
    """Verifica modelo padrão e chave ativa para cada provedor suportado."""
    _clear_env(monkeypatch)
    monkeypatch.setenv("LLM_PROVIDER", f"  {provider.upper()} ")
    monkeypatch.setenv(key_var, "chave-valida")

    settings = load_settings(env_file=None)

    assert settings.llm_provider == provider
    assert settings.active_model == expected_model
    assert settings.active_api_key == "chave-valida"


def test_load_settings_llm_model_overrides_legacy_gemini_model(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """``LLM_MODEL`` deve prevalecer sobre ``GEMINI_MODEL`` quando ambos estiverem definidos."""
    _clear_env(monkeypatch)
    monkeypatch.setenv("LLM_PROVIDER", "gemini")
    monkeypatch.setenv("GEMINI_API_KEY", "chave-gemini")
    monkeypatch.setenv("GEMINI_MODEL", "modelo-antigo")
    monkeypatch.setenv("LLM_MODEL", "modelo-novo")

    settings = load_settings(env_file=None)

    assert settings.active_model == "modelo-novo"


def test_load_settings_openai_with_base_url_allows_empty_api_key(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Endpoints OpenAI-compatible locais (ex.: Ollama) podem omitir ``OPENAI_API_KEY``."""
    _clear_env(monkeypatch)
    monkeypatch.setenv("LLM_PROVIDER", "openai")
    monkeypatch.setenv("LLM_BASE_URL", "http://localhost:11434/v1")
    monkeypatch.setenv("LLM_MODEL", "llama3.2")

    settings = load_settings(env_file=None)

    assert settings.llm_provider == "openai"
    assert settings.llm_base_url == "http://localhost:11434/v1"
    assert settings.active_model == "llama3.2"
    assert settings.active_api_key is None


def test_env_variable_takes_precedence_over_dotenv(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Variáveis já exportadas no ambiente têm precedência sobre o arquivo ``.env``."""
    _clear_env(monkeypatch)
    monkeypatch.setenv("LLM_PROVIDER", "anthropic")
    monkeypatch.setenv("ANTHROPIC_API_KEY", "chave-do-sistema")
    monkeypatch.setenv("LLM_MODEL", "claude-haiku-4-5")

    env_file = tmp_path / ".env"
    env_file.write_text(
        "LLM_PROVIDER=gemini\n"
        "GEMINI_API_KEY=chave-do-arquivo\n"
        "ANTHROPIC_API_KEY=chave-anthropic-arquivo\n"
        "LLM_MODEL=modelo-do-arquivo\n",
        encoding="utf-8",
    )

    settings = load_settings(env_file=env_file)

    assert settings.llm_provider == "anthropic"
    assert settings.active_api_key == "chave-do-sistema"
    assert settings.active_model == "claude-haiku-4-5"


@pytest.mark.parametrize(
    ("provider", "expected_missing_key"),
    [
        ("gemini", "GEMINI_API_KEY"),
        ("openai", "OPENAI_API_KEY"),
        ("anthropic", "ANTHROPIC_API_KEY"),
    ],
)
def test_load_settings_missing_required_key_per_provider(
    monkeypatch: pytest.MonkeyPatch,
    provider: str,
    expected_missing_key: str,
) -> None:
    """Garante erro claro quando falta a chave obrigatória do provedor ativo."""
    _clear_env(monkeypatch)
    monkeypatch.setenv("LLM_PROVIDER", provider)

    with pytest.raises(ConfigurationError, match=expected_missing_key):
        load_settings(env_file=None)


def test_load_settings_rejects_unsupported_provider(monkeypatch: pytest.MonkeyPatch) -> None:
    """Provedor fora da lista explícita ``gemini|openai|anthropic`` deve ser rejeitado."""
    _clear_env(monkeypatch)
    monkeypatch.setenv("LLM_PROVIDER", "cohere")

    with pytest.raises(ConfigurationError, match="LLM_PROVIDER"):
        load_settings(env_file=None)


def test_load_settings_ignores_blank_secrets_and_rejects_invalid_numeric_bounds(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Chaves em branco no ``.env`` contam como ausentes; limites numéricos são validados."""
    _clear_env(monkeypatch)
    env_file = tmp_path / ".env"
    env_file.write_text("LLM_PROVIDER=gemini\nGEMINI_API_KEY=   \n", encoding="utf-8")

    with pytest.raises(ConfigurationError, match="GEMINI_API_KEY"):
        load_settings(env_file=env_file)

    monkeypatch.setenv("GEMINI_API_KEY", "chave-valida")
    monkeypatch.setenv("SHELL_IA_PING_TIMEOUT", "0")
    monkeypatch.setenv("LLM_MAX_TOKENS", "0")
    monkeypatch.setenv("LLM_TIMEOUT", "-1")

    with pytest.raises(ConfigurationError) as exc_info:
        load_settings(env_file=None)

    message = exc_info.value.message
    assert "SHELL_IA_PING_TIMEOUT" in message
    assert "LLM_MAX_TOKENS" in message
    assert "LLM_TIMEOUT" in message


def test_resolved_history_file_expands_tilde(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    """Garante que ``resolved_history_file`` expande corretamente o prefixo ``~``."""
    _clear_env(monkeypatch)
    monkeypatch.setenv("GEMINI_API_KEY", "chave-valida")
    monkeypatch.setenv("SHELL_IA_HISTORY_FILE", "~/meu_historico")
    monkeypatch.setenv("HOME", str(tmp_path))

    settings = load_settings(env_file=None)
    assert settings.resolved_history_file == tmp_path / "meu_historico"


def test_load_settings_memory_defaults_and_validation(monkeypatch: pytest.MonkeyPatch) -> None:
    """Valida valores padrão e restrições das variáveis de memória por sessão."""
    _clear_env(monkeypatch)
    monkeypatch.setenv("GEMINI_API_KEY", "chave-valida")

    defaults = load_settings(env_file=None)
    assert defaults.shell_ia_memory_enabled is True
    assert defaults.shell_ia_memory_max_turns == 10
    assert defaults.shell_ia_memory_max_output_chars == 1500
    assert defaults.shell_ia_memory_compaction_enabled is True
    assert defaults.shell_ia_memory_compaction_batch_size == 5
    assert defaults.shell_ia_memory_max_summary_chars == 2000
    assert defaults.shell_ia_llm_validation_enabled is True

    monkeypatch.setenv("SHELL_IA_MEMORY_MAX_TURNS", "0")
    monkeypatch.setenv("SHELL_IA_MEMORY_MAX_OUTPUT_CHARS", "50")
    monkeypatch.setenv("SHELL_IA_MEMORY_COMPACTION_BATCH_SIZE", "0")
    monkeypatch.setenv("SHELL_IA_MEMORY_MAX_SUMMARY_CHARS", "50")

    with pytest.raises(ConfigurationError) as exc_info:
        load_settings(env_file=None)

    msg = exc_info.value.message
    assert "SHELL_IA_MEMORY_MAX_TURNS" in msg
    assert "SHELL_IA_MEMORY_MAX_OUTPUT_CHARS" in msg
    assert "SHELL_IA_MEMORY_COMPACTION_BATCH_SIZE" in msg
    assert "SHELL_IA_MEMORY_MAX_SUMMARY_CHARS" in msg
