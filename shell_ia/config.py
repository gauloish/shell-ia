"""Módulo de configuração centralizada do Shell-IA.

Carrega e valida variáveis de ambiente a partir do sistema operacional e do
arquivo ``.env`` utilizando ``pydantic-settings`` e ``python-dotenv``.
"""

from pathlib import Path

from dotenv import load_dotenv
from pydantic import Field, SecretStr, ValidationError, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

from shell_ia.core.exceptions import ConfigurationError


class Settings(BaseSettings):
    """Configurações tipadas e validadas da aplicação Shell-IA.

    Attributes:
        gemini_api_key (SecretStr): Chave de autenticação da API Google Gemini.
        gemini_model (str): Identificador do modelo Gemini utilizado na tradução de intenções.
        shell_ia_history_file (Path): Caminho do arquivo de histórico do REPL.
        shell_ia_ping_timeout (int): Tempo limite em segundos para o comando ``ping``.
        shell_ia_max_file_size_mb (int): Tamanho máximo em MB permitido em leituras de arquivo.
        shell_ia_cache_ttl (int): Tempo de vida em segundos do cache de tamanho de diretórios.
        shell_ia_max_scan_items (int): Máximo de itens analisados por diretório no ``ls -l``.
        shell_ia_max_scan_depth (int): Profundidade máxima da varredura de diretórios no ``ls -l``.
    """

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        frozen=True,
    )

    gemini_api_key: SecretStr = Field(
        ...,
        description="Chave de API do Google Gemini.",
    )
    gemini_model: str = Field(
        default="gemini-2.5-flash",
        description="Modelo Gemini usado para interpretar comandos em linguagem natural.",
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

    @field_validator("gemini_api_key")
    @classmethod
    def validate_api_key(cls, value: SecretStr) -> SecretStr:
        """Valida que a chave da API Gemini não está vazia nem composta apenas por espaços.

        Args:
            value (SecretStr): Chave secreta informada no ambiente.

        Returns:
            SecretStr: Chave validada com espaços externos removidos.

        Raises:
            ValueError: Se a chave estiver vazia.
        """
        cleaned = value.get_secret_value().strip()
        if not cleaned:
            raise ValueError("GEMINI_API_KEY não pode estar vazia.")
        return SecretStr(cleaned)

    @field_validator("gemini_model")
    @classmethod
    def validate_model(cls, value: str) -> str:
        """Valida que o identificador do modelo Gemini não está vazio.

        Args:
            value (str): Nome do modelo configurado.

        Returns:
            str: Nome do modelo sem espaços extras nas extremidades.

        Raises:
            ValueError: Se o nome do modelo estiver vazio.
        """
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("GEMINI_MODEL não pode estar vazio.")
        return cleaned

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

    Variáveis já exportadas no ambiente do sistema têm precedência sobre o arquivo ``.env``.

    Args:
        env_file (Path | str | None, optional): Caminho do arquivo ``.env`` a ser lido.
            Use ``None`` para ler exclusivamente das variáveis de ambiente do processo.
            Padrão é ``".env"``.

    Returns:
        Settings: Instância imutável contendo todas as configurações validadas.

    Raises:
        ConfigurationError: Se alguma variável obrigatória estiver ausente ou com valor inválido.
    """
    if env_file is not None:
        # Carrega sem sobrescrever variáveis já definidas no ambiente do processo.
        load_dotenv(dotenv_path=env_file, override=False)

    try:
        return Settings(_env_file=env_file)  # type: ignore[call-arg]
    except ValidationError as exc:
        details: list[str] = []
        for error in exc.errors():
            field_loc = ".".join(str(part) for part in error.get("loc", ())).upper()
            if error.get("type") == "missing":
                details.append(f"- {field_loc}: variável obrigatória não definida")
            else:
                details.append(f"- {field_loc}: {error.get('msg', 'valor inválido')}")

        formatted_details = "\n".join(details)
        raise ConfigurationError(
            f"Configuração de ambiente inválida. Verifique seu arquivo .env:\n{formatted_details}"
        ) from exc
