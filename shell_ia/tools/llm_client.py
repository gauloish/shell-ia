"""Fachada agnóstica de provedor para tradução de linguagem natural via Function Calling."""

from typing import Any

from shell_ia.config import Settings
from shell_ia.core.exceptions import (
    LLM_TOOLING_DEFAULT_MESSAGE,
    LLMToolingError,
    LLMToolingResponse,
)
from shell_ia.core.registry import COMMAND_MAP
from shell_ia.state import ShellState

from .providers import LLMProvider, create_provider


class LLMClient:
    """Orquestra schemas de ferramentas, contexto da sessão e delegação ao provedor de LLM.

    Desacopla o restante do Shell-IA dos SDKs específicos (``google-genai``, ``openai``
    e ``anthropic``), delegando as chamadas ao adaptador que implementa ``LLMProvider``.

    Attributes:
        tool_schemas (list[dict[str, Any]]): Schemas JSON das ferramentas registradas.
        provider (LLMProvider | None): Adaptador ativo responsável pela comunicação com o LLM.
    """

    def __init__(
        self,
        settings: Settings | None = None,
        provider: LLMProvider | None = None,
    ) -> None:
        """Inicializa os schemas das ferramentas e o adaptador do provedor configurado.

        Args:
            settings (Settings | None, optional): Configurações validadas usadas pela fábrica
                ``create_provider`` quando ``provider`` não é injetado diretamente.
            provider (LLMProvider | None, optional): Adaptador pré-construído (útil em testes
                ou injeção customizada). Padrão é ``None``.
        """
        self.tool_schemas: list[dict[str, Any]] = [
            command.get_tool_schema() for command in COMMAND_MAP.values()
        ]
        self.provider: LLMProvider | None = provider
        self._init_error: str | None = None

        if self.provider is None and settings is not None:
            try:
                self.provider = create_provider(settings)
            except Exception as exc:  # noqa: BLE001
                self._init_error = f"{LLM_TOOLING_DEFAULT_MESSAGE}: {exc}"

    @property
    def model(self) -> str | None:
        """Retorna o identificador do modelo configurado no provedor ativo.

        Returns:
            str | None: Nome do modelo ou ``None`` se nenhum provedor estiver inicializado.
        """
        return self.provider.model if self.provider is not None else None

    @property
    def provider_name(self) -> str | None:
        """Retorna o identificador do provedor ativo (``gemini``, ``openai`` ou ``anthropic``).

        Returns:
            str | None: Nome do provedor ou ``None`` se não inicializado.
        """
        return self.provider.provider_name if self.provider is not None else None

    def _build_system_instruction(self, state: ShellState | None = None) -> str:
        """Monta a instrução de sistema enviada ao modelo, incluindo contexto da sessão.

        Args:
            state (ShellState | None, optional): Estado atual do shell para contextualizar
                diretório de trabalho, ``$HOME`` e sistema operacional. Padrão é ``None``.

        Returns:
            str: Instrução de sistema formatada.
        """
        base_instruction = (
            "Você é um parser de comandos de terminal seguro e eficiente. Sua única tarefa "
            "é traduzir a intenção do usuário para chamadas às funções disponíveis. "
            "NUNCA gere ou execute código arbitrário fora das funções declaradas. "
            "Se a intenção não corresponder a nenhuma função disponível, retorne apenas "
            "uma resposta curta, clara e útil em português."
        )

        if state is None:
            return base_instruction

        return (
            f"{base_instruction}\n\n"
            f"Contexto atual da sessão:\n"
            f"- Sistema operacional: {state.display_system}\n"
            f"- Diretório de trabalho atual (CWD): {state.get_display_cwd(short=False)}\n"
            f"- Diretório raiz permitido (HOME): {state.home}"
        )

    def get_command_calls(
        self,
        user_input: str,
        state: ShellState | None = None,
    ) -> list[dict[str, Any]]:
        """Traduz a entrada em linguagem natural em uma sequência de chamadas de comandos.

        Args:
            user_input (str): Solicitação em texto livre digitada pelo usuário.
            state (ShellState | None, optional): Estado atual do shell usado como contexto.
                Padrão é ``None``.

        Returns:
            list[dict[str, Any]]: Lista ordenada de dicionários com ``command_name`` e
            ``arguments`` prontos para o ``CommandExecutor``.

        Raises:
            LLMToolingError: Se nenhum provedor estiver inicializado, houver erro na API/rede
                ou o modelo retornar resposta vazia.
            LLMToolingResponse: Se o modelo responder em texto livre sem acionar ferramentas.
        """
        if self.provider is None:
            raise LLMToolingError(self._init_error or LLM_TOOLING_DEFAULT_MESSAGE)

        system_instruction = self._build_system_instruction(state)
        result = self.provider.generate(
            user_input=user_input,
            system_instruction=system_instruction,
            tool_schemas=self.tool_schemas,
        )

        if result.command_calls:
            return [call.to_dict() for call in result.command_calls]

        if result.text:
            raise LLMToolingResponse(result.text)

        raise LLMToolingError("Desculpe, a IA não conseguiu processar sua solicitação.")
