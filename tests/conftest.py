"""Fixtures compartilhadas para testes unitários e de integração do Shell-IA."""

from collections.abc import Callable, Iterator
from pathlib import Path
from typing import Any

import pytest
from rich.console import Console

from shell_ia.config import LLMProviderName, Settings
from shell_ia.state import ShellState
from shell_ia.tools.providers.base import (
    CommandCall,
    ConversationMessage,
    LLMProvider,
    ProviderResult,
)


class StubValidator:
    """Validador determinístico usado em testes para simular respostas do usuário.

    Attributes:
        answer (bool): Valor retornado por ``validate()``.
        calls (list[tuple[str, Any]]): Registro de todas as perguntas recebidas.
    """

    def __init__(self, answer: bool = True) -> None:
        """Inicializa o stub com a decisão desejada.

        Args:
            answer (bool, optional): Resposta retornada ao confirmar comandos. Padrão é ``True``.
        """
        self.answer = answer
        self.calls: list[tuple[str, Any]] = []

    def validate(
        self,
        console: Console,
        question: str,
        extra_content: Any = None,
    ) -> bool:
        """Registra a chamada de validação e devolve a resposta pré-configurada.

        Args:
            console (Console): Console Rich (ignorado no stub).
            question (str): Pergunta de confirmação gerada pelo comando.
            extra_content (Any, optional): Conteúdo visual extra opcional.

        Returns:
            bool: Valor definido em ``self.answer``.
        """
        self.calls.append((question, extra_content))
        return self.answer


class StubProvider(LLMProvider):
    """Provedor LLM determinístico que implementa ``LLMProvider`` em memória.

    Attributes:
        provider_name (str): Nome simulado do provedor.
        model (str): Modelo simulado.
        result (ProviderResult): Resultado fixo devolvido por ``generate()``.
        error (Exception | None): Exceção opcional lançada por ``generate()``.
        calls (list[dict[str, Any]]): Histórico das chamadas efetuadas ao provedor.
    """

    def __init__(
        self,
        *,
        provider_name: str = "gemini",
        model: str = "modelo-teste",
        result: ProviderResult | None = None,
        error: Exception | None = None,
    ) -> None:
        """Inicializa o stub de provedor LLM.

        Args:
            provider_name (str, optional): Nome do provedor. Padrão é ``"gemini"``.
            model (str, optional): Nome do modelo. Padrão é ``"modelo-teste"``.
            result (ProviderResult | None, optional): Resultado retornado em ``generate()``.
            error (Exception | None, optional): Exceção a lançar em ``generate()``.
        """
        self.provider_name = provider_name
        self.model = model
        self.result = result or ProviderResult()
        self.error = error
        self.summary_reply = "- Resumo consolidado da sessão."
        self.calls: list[dict[str, Any]] = []
        self.summary_calls: list[dict[str, str]] = []

    def generate(
        self,
        user_input: str,
        system_instruction: str,
        tool_schemas: list[dict[str, Any]],
        history: list[ConversationMessage] | None = None,
    ) -> ProviderResult:
        """Registra os parâmetros recebidos e retorna o resultado ou lança o erro configurado.

        Args:
            user_input (str): Entrada do usuário.
            system_instruction (str): Instrução de sistema gerada pelo ``LLMClient``.
            tool_schemas (list[dict[str, Any]]): Schemas de ferramentas enviados.
            history (list[ConversationMessage] | None, optional): Histórico recente.

        Returns:
            ProviderResult: Resultado configurado no stub.
        """
        self.calls.append(
            {
                "user_input": user_input,
                "system_instruction": system_instruction,
                "tool_schemas": tool_schemas,
                "history": history,
            }
        )
        if self.error is not None:
            raise self.error
        return self.result

    def summarize(self, prompt: str, system_instruction: str) -> str:
        """Registra chamadas de compactação e retorna o resumo configurado no stub.

        Args:
            prompt (str): Prompt de sumarização.
            system_instruction (str): Instrução de sistema da compactação.

        Returns:
            str: Resumo configurado em ``self.summary_reply``.
        """
        self.summary_calls.append(
            {
                "prompt": prompt,
                "system_instruction": system_instruction,
            }
        )
        return self.summary_reply


@pytest.fixture
def make_settings(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> Callable[..., Settings]:
    """Fábrica de ``Settings`` isoladas para qualquer provedor suportado.

    Args:
        tmp_path (Path): Diretório temporário fornecido pelo pytest.
        monkeypatch (pytest.MonkeyPatch): Utilitário para isolar variáveis de ambiente.

    Returns:
        Callable[..., Settings]: Função construtora de instâncias ``Settings``.
    """

    def _factory(
        *,
        provider: LLMProviderName = "gemini",
        model: str | None = None,
        base_url: str | None = None,
        **overrides: Any,
    ) -> Settings:
        for env_var in (
            "LLM_PROVIDER",
            "LLM_MODEL",
            "LLM_BASE_URL",
            "GEMINI_API_KEY",
            "GEMINI_MODEL",
            "OPENAI_API_KEY",
            "ANTHROPIC_API_KEY",
        ):
            monkeypatch.delenv(env_var, raising=False)

        defaults: dict[str, Any] = {
            "_env_file": None,
            "llm_provider": provider,
            "llm_model": model,
            "llm_base_url": base_url,
            "shell_ia_history_file": tmp_path / ".history",
            "shell_ia_ping_timeout": 7,
            "shell_ia_max_file_size_mb": 1,
            "shell_ia_cache_ttl": 60,
            "shell_ia_max_scan_items": 1000,
            "shell_ia_max_scan_depth": 8,
        }
        if provider == "gemini":
            defaults.setdefault("gemini_api_key", "chave-gemini-teste")
        elif provider == "openai" and base_url is None:
            defaults.setdefault("openai_api_key", "chave-openai-teste")
        elif provider == "anthropic":
            defaults.setdefault("anthropic_api_key", "chave-anthropic-teste")

        defaults.update(overrides)
        return Settings(**defaults)

    return _factory


@pytest.fixture
def test_settings(make_settings: Callable[..., Settings]) -> Settings:
    """Fornece uma instância padrão de ``Settings`` (provedor Gemini) para testes.

    Args:
        make_settings (Callable[..., Settings]): Fábrica de configurações.

    Returns:
        Settings: Configurações válidas com limites reduzidos.
    """
    return make_settings(provider="gemini")


@pytest.fixture
def sandbox_state(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    test_settings: Settings,
) -> Iterator[ShellState]:
    """Cria um ``ShellState`` ancorado em um diretório temporário isolado.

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

    monkeypatch.setenv("HOME", str(fake_home))
    monkeypatch.setenv("USERPROFILE", str(fake_home))
    monkeypatch.setattr(Path, "home", classmethod(lambda cls: fake_home))
    monkeypatch.chdir(fake_home)

    state = ShellState(settings=test_settings)
    try:
        yield state
    finally:
        monkeypatch.chdir(original_cwd)


@pytest.fixture
def recording_console() -> Console:
    """Retorna um ``Console`` Rich com gravação em memória para inspeção da saída.

    Returns:
        Console: Console Rich configurado para captura textual determinística.
    """
    return Console(record=True, width=240, force_terminal=False)


__all__ = [
    "CommandCall",
    "ConversationMessage",
    "ProviderResult",
    "StubProvider",
    "StubValidator",
]
