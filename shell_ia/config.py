"""Módulo de configuração centralizada do Shell-IA.

Carrega e valida variáveis de ambiente a partir do sistema operacional e do
arquivo ``.env`` utilizando ``pydantic-settings`` e ``python-dotenv``, com suporte
explícito aos provedores de LLM ``gemini``, ``openai`` e ``anthropic``.
"""

from pathlib import Path
from typing import Any, Literal, Self

from pydantic import Field, SecretStr, ValidationError, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

from shell_ia.core.exceptions import ConfigurationError

LLMProviderName = Literal["gemini", "openai", "anthropic"]

DEFAULT_MODELS: dict[LLMProviderName, str] = {
    "gemini": "gemini-2.5-flash",
    "openai": "gpt-4o-mini",
    "anthropic": "claude-sonnet-4-5",
}


class Settings(BaseSettings):
    """Configurações tipadas e validadas da aplicação Shell-IA.

    Attributes:
        llm_provider (LLMProviderName): Provedor de LLM ativo (``gemini``, ``openai``
            ou ``anthropic``).
        llm_model (str | None): Modelo explícito a utilizar. Quando ``None``, utiliza o
            modelo padrão do provedor selecionado (ou ``gemini_model`` em modo legado).
        gemini_api_key (SecretStr | None): Chave de autenticação da API Google Gemini.
        gemini_model (str | None): Variável legada para o modelo Gemini (retrocompatibilidade).
        openai_api_key (SecretStr | None): Chave de autenticação da API OpenAI.
        anthropic_api_key (SecretStr | None): Chave de autenticação da API Anthropic.
        llm_base_url (str | None): Endpoint customizado opcional para o provedor ``openai``
            (por exemplo, Ollama ou OpenRouter).
        llm_max_tokens (int): Limite máximo de tokens na resposta do LLM.
        llm_timeout (float): Tempo limite HTTP em segundos para chamadas ao LLM.
        shell_ia_history_file (Path): Caminho do arquivo de histórico do REPL.
        shell_ia_ping_timeout (int): Tempo limite em segundos para o comando ``ping``.
        shell_ia_max_file_size_mb (int): Tamanho máximo em MB permitido em leituras de arquivo.
        shell_ia_cache_ttl (int): Tempo de vida em segundos do cache de tamanho de diretórios.
        shell_ia_max_scan_items (int): Máximo de itens analisados por diretório no ``ls -l``.
        shell_ia_max_scan_depth (int): Profundidade máxima da varredura de diretórios no ``ls -l``.
        shell_ia_memory_enabled (bool): Habilita ou desabilita a memória por sessão.
        shell_ia_memory_max_turns (int): Tamanho ``K`` da janela deslizante de turnos recentes.
        shell_ia_memory_max_output_chars (int): Limite de caracteres capturados por saída.
        shell_ia_memory_compaction_enabled (bool): Habilita compactação assíncrona progressiva.
        shell_ia_memory_compaction_batch_size (int): Turnos excedentes para disparar compactação.
        shell_ia_memory_max_summary_chars (int): Limite de caracteres do resumo cumulativo.
        shell_ia_llm_validation_enabled (bool): Habilita interpretação semântica de confirmações.
    """

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        frozen=True,
    )

    llm_provider: LLMProviderName = Field(
        default="gemini",
        description="Provedor de LLM utilizado na tradução de linguagem natural.",
    )
    llm_model: str | None = Field(
        default=None,
        description="Identificador do modelo de LLM (usa o padrão do provedor se omitido).",
    )
    gemini_api_key: SecretStr | None = Field(
        default=None,
        description="Chave de API do Google Gemini.",
    )
    gemini_model: str | None = Field(
        default=None,
        description="Variável legada para modelo Gemini (mantida por retrocompatibilidade).",
    )
    openai_api_key: SecretStr | None = Field(
        default=None,
        description="Chave de API da OpenAI (ou provedor compatível).",
    )
    anthropic_api_key: SecretStr | None = Field(
        default=None,
        description="Chave de API da Anthropic.",
    )
    llm_base_url: str | None = Field(
        default=None,
        description="URL base opcional para provedores compatíveis com OpenAI (ex.: Ollama).",
    )
    llm_max_tokens: int = Field(
        default=1024,
        ge=1,
        description="Limite máximo de tokens de saída gerados pelo LLM.",
    )
    llm_timeout: float = Field(
        default=30.0,
        gt=0,
        description="Tempo limite HTTP em segundos para chamadas aos provedores de LLM.",
    )

    shell_ia_history_file: Path = Field(
        default=Path("~/.shell_ia_history"),
        description="Caminho do arquivo de histórico do REPL.",
    )
    shell_ia_ping_timeout: int = Field(
        default=30,
        ge=1,
        description="Tempo limite em segundos para o comando ping.",
    )
    shell_ia_max_file_size_mb: int = Field(
        default=5,
        ge=1,
        description="Tamanho máximo em MB de arquivos processados por read e grep.",
    )
    shell_ia_cache_ttl: int = Field(
        default=300,
        ge=0,
        description="Tempo de expiração em segundos do cache de tamanho de diretórios.",
    )
    shell_ia_max_scan_items: int = Field(
        default=50000,
        ge=1,
        description="Limite máximo de itens inspecionados ao calcular tamanho de diretórios.",
    )
    shell_ia_max_scan_depth: int = Field(
        default=16,
        ge=1,
        description="Profundidade máxima percorrida ao calcular tamanho de diretórios.",
    )
    shell_ia_memory_enabled: bool = Field(
        default=True,
        description="Habilita ou desabilita a memória contextual da sessão.",
    )
    shell_ia_memory_max_turns: int = Field(
        default=10,
        ge=1,
        description="Quantidade K de turnos recentes mantidos na janela deslizante.",
    )
    shell_ia_memory_max_output_chars: int = Field(
        default=1500,
        ge=100,
        description="Limite máximo de caracteres capturados por saída de comando.",
    )
    shell_ia_memory_compaction_enabled: bool = Field(
        default=True,
        description="Habilita compactação assíncrona progressiva de turnos antigos.",
    )
    shell_ia_memory_compaction_batch_size: int = Field(
        default=5,
        ge=1,
        description="Turnos excedentes acumulados para disparar um lote de compactação.",
    )
    shell_ia_memory_max_summary_chars: int = Field(
        default=2000,
        ge=200,
        description="Limite máximo de caracteres do resumo cumulativo da sessão.",
    )
    shell_ia_llm_validation_enabled: bool = Field(
        default=True,
        description="Habilita classificação via LLM para respostas livres de confirmação.",
    )

    @field_validator("llm_provider", mode="before")
    @classmethod
    def normalize_provider(cls, value: Any) -> Any:
        """Normaliza o nome do provedor para minúsculas removendo espaços externos.

        Args:
            value (Any): Valor bruto lido do ambiente ou passado ao construtor.

        Returns:
            Any: Valor normalizado para validação de ``Literal``.
        """
        if isinstance(value, str):
            return value.strip().lower()
        return value

    @field_validator("llm_model", "gemini_model", "llm_base_url", mode="before")
    @classmethod
    def normalize_optional_str(cls, value: Any) -> Any:
        """Converte strings vazias ou compostas apenas por espaços em ``None``.

        Args:
            value (Any): Valor bruto de campo textual opcional.

        Returns:
            Any: String aparada ou ``None`` quando vazia.
        """
        if isinstance(value, str):
            cleaned = value.strip()
            return cleaned or None
        return value

    @field_validator("gemini_api_key", "openai_api_key", "anthropic_api_key", mode="before")
    @classmethod
    def normalize_optional_secret(cls, value: Any) -> Any:
        """Trata chaves vazias vindas do ``.env`` como ``None`` em vez de segredo em branco.

        Args:
            value (Any): Valor bruto de chave secreta.

        Returns:
            Any: Valor limpo ou ``None`` se vazio.
        """
        if isinstance(value, SecretStr):
            cleaned = value.get_secret_value().strip()
            return SecretStr(cleaned) if cleaned else None
        if isinstance(value, str):
            cleaned = value.strip()
            return cleaned or None
        return value

    @model_validator(mode="after")
    def validate_provider_credentials(self) -> Self:
        """Valida que a credencial obrigatória do provedor selecionado está definida.

        Returns:
            Self: Instância validada.

        Raises:
            ValueError: Se a chave exigida pelo provedor ativo estiver ausente.
        """
        if self.llm_provider == "gemini" and self.gemini_api_key is None:
            raise ValueError("GEMINI_API_KEY é obrigatória quando LLM_PROVIDER='gemini'.")

        if self.llm_provider == "anthropic" and self.anthropic_api_key is None:
            raise ValueError("ANTHROPIC_API_KEY é obrigatória quando LLM_PROVIDER='anthropic'.")

        if (
            self.llm_provider == "openai"
            and self.openai_api_key is None
            and self.llm_base_url is None
        ):
            raise ValueError(
                "OPENAI_API_KEY é obrigatória quando LLM_PROVIDER='openai' sem LLM_BASE_URL."
            )

        return self

    @property
    def active_model(self) -> str:
        """Retorna o identificador de modelo efetivo para o provedor configurado.

        Prioriza ``LLM_MODEL``; no caso do provedor ``gemini``, aceita ``GEMINI_MODEL``
        como fallback legado antes de recorrer ao padrão de ``DEFAULT_MODELS``.

        Returns:
            str: Nome do modelo utilizado nas requisições.
        """
        if self.llm_model is not None:
            return self.llm_model
        if self.llm_provider == "gemini" and self.gemini_model is not None:
            return self.gemini_model
        return DEFAULT_MODELS[self.llm_provider]

    @property
    def active_api_key(self) -> str | None:
        """Retorna o valor em texto claro da chave correspondente ao provedor ativo.

        Returns:
            str | None: Chave da API configurada para o provedor ativo ou ``None``
            (permitido apenas em ``openai`` com ``LLM_BASE_URL`` local).
        """
        secret_by_provider = {
            "gemini": self.gemini_api_key,
            "openai": self.openai_api_key,
            "anthropic": self.anthropic_api_key,
        }
        secret = secret_by_provider[self.llm_provider]
        return secret.get_secret_value() if secret is not None else None

    @property
    def max_file_size_bytes(self) -> int:
        """Retorna o limite máximo de leitura de arquivo convertido para bytes.

        Returns:
            int: Tamanho máximo em bytes.
        """
        return self.shell_ia_max_file_size_mb * 1024 * 1024

    @property
    def resolved_history_file(self) -> Path:
        """Retorna o caminho expandido do arquivo de histórico do REPL.

        Returns:
            Path: Caminho absoluto ou expandido do arquivo de histórico.
        """
        return self.shell_ia_history_file.expanduser()


def load_settings(env_file: Path | str | None = ".env") -> Settings:
    """Carrega e valida as configurações do Shell-IA a partir do ambiente e de um arquivo ``.env``.

    O ``pydantic-settings`` utiliza ``python-dotenv`` internamente para ler ``env_file``
    sem poluir ``os.environ``, mantendo precedência para variáveis já exportadas no sistema.

    Args:
        env_file (Path | str | None, optional): Caminho do arquivo ``.env`` a ser lido.
            Use ``None`` para ler exclusivamente das variáveis de ambiente do processo.
            Padrão é ``".env"``.

    Returns:
        Settings: Instância imutável contendo todas as configurações validadas.

    Raises:
        ConfigurationError: Se alguma variável obrigatória estiver ausente ou com valor inválido.
    """
    try:
        return Settings(_env_file=env_file)  # type: ignore[call-arg]
    except ValidationError as exc:
        details: list[str] = []
        for error in exc.errors():
            field_loc = ".".join(str(part) for part in error.get("loc", ())).upper()
            raw_msg = str(error.get("msg", "valor inválido")).removeprefix("Value error, ")

            if not field_loc:
                details.append(f"- {raw_msg}")
            elif error.get("type") == "missing":
                details.append(f"- {field_loc}: variável obrigatória não definida")
            else:
                details.append(f"- {field_loc}: {raw_msg}")

        formatted_details = "\n".join(details)
        raise ConfigurationError(
            f"Configuração de ambiente inválida. Verifique seu arquivo .env:\n{formatted_details}"
        ) from exc
