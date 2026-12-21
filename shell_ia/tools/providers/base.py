"""Contratos e modelos tipados para os adaptadores de provedores de LLM."""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any


@dataclass(frozen=True)
class CommandCall:
    """Representa uma chamada estruturada de comando retornada por um provedor de LLM.

    Attributes:
        command_name (str): Nome do comando registrado no ``COMMAND_MAP``.
        arguments (dict[str, Any]): Argumentos nomeados para execução do comando.
    """

    command_name: str
    arguments: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        """Converte a chamada para o formato de dicionário esperado pelo ``CommandExecutor``.

        Returns:
            dict[str, Any]: Dicionário com chaves ``command_name`` e ``arguments``.
        """
        return {
            "command_name": self.command_name,
            "arguments": dict(self.arguments),
        }


@dataclass(frozen=True)
class ProviderResult:
    """Resultado normalizado de uma requisição a qualquer provedor de LLM.

    Attributes:
        command_calls (list[CommandCall]): Sequência de chamadas de ferramentas retornadas.
        text (str | None): Resposta em linguagem natural quando nenhuma ferramenta é acionada.
    """

    command_calls: list[CommandCall] = field(default_factory=list)
    text: str | None = None


class LLMProvider(ABC):
    """Classe base abstrata que define o contrato obrigatório dos adaptadores de LLM.

    Attributes:
        provider_name (str): Identificador do provedor (``gemini``, ``openai`` ou ``anthropic``).
        model (str): Nome do modelo configurado no provedor.
    """

    provider_name: str
    model: str

    @abstractmethod
    def generate(
        self,
        user_input: str,
        system_instruction: str,
        tool_schemas: list[dict[str, Any]],
    ) -> ProviderResult:
        """Traduz a entrada do usuário em chamadas de ferramentas ou resposta textual.

        Args:
            user_input (str): Solicitação em linguagem natural digitada no REPL.
            system_instruction (str): Instrução de sistema com regras e contexto da sessão.
            tool_schemas (list[dict[str, Any]]): Schemas JSON das ferramentas disponíveis.

        Returns:
            ProviderResult: Resultado estruturado contendo chamadas de comandos ou texto livre.

        Raises:
            LLMToolingError: Se ocorrer erro de autenticação, API, rede ou resposta inválida.
        """
