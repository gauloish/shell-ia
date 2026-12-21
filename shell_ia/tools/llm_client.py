"""Fachada agnóstica de provedor para tradução de linguagem natural via Function Calling."""

from typing import TYPE_CHECKING, Any, Literal

from shell_ia.config import Settings
from shell_ia.core.exceptions import (
    LLM_TOOLING_DEFAULT_MESSAGE,
    LLMToolingError,
    LLMToolingResponse,
)
from shell_ia.core.registry import COMMAND_MAP
from shell_ia.state import ShellState

from .providers import LLMProvider, create_provider

if TYPE_CHECKING:
    from .memory import SessionMemory

ConfirmationDecision = Literal["approve", "reject", "ambiguous"]

CONFIRMATION_SYSTEM_INSTRUCTION = (
    "Você é um classificador estritamente conservador de segurança para confirmações de "
    "operações críticas em um shell interativo. Analise a pergunta de confirmação e a "
    "resposta do usuário e responda EXATAMENTE com UMA única palavra em maiúsculas:\n"
    "- APPROVE: somente se o usuário autorizar a execução de forma clara e inequívoca.\n"
    "- REJECT: se o usuário recusar, cancelar ou desistir da execução.\n"
    "- AMBIGUOUS: se houver qualquer dúvida, hesitação, condição, ironia ou texto irrelevante."
)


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

    def _build_system_instruction(
        self,
        state: ShellState | None = None,
        memory_summary: str = "",
    ) -> str:
        """Monta a instrução de sistema enviada ao modelo, incluindo contexto e resumo da sessão.

        Args:
            state (ShellState | None, optional): Estado atual do shell para contextualizar
                diretório de trabalho, ``$HOME`` e sistema operacional. Padrão é ``None``.
            memory_summary (str, optional): Resumo cumulativo de interações anteriores
                compactadas pela ``SessionMemory``. Padrão é ``""``.

        Returns:
            str: Instrução de sistema formatada.
        """
        sections: list[str] = [
            "Você é um parser de comandos de terminal seguro e eficiente. Sua única tarefa "
            "é traduzir a intenção do usuário para chamadas às funções disponíveis. "
            "NUNCA gere ou execute código arbitrário fora das funções declaradas. "
            "Se a intenção não corresponder a nenhuma função disponível, retorne apenas "
            "uma resposta curta, clara e útil em português."
        ]

        if state is not None:
            sections.append(
                "Contexto atual da sessão:\n"
                f"- Sistema operacional: {state.display_system}\n"
                f"- Diretório de trabalho atual (CWD): {state.get_display_cwd(short=False)}\n"
                f"- Diretório raiz permitido (HOME): {state.home}"
            )

        if memory_summary.strip():
            sections.append(
                "Resumo cumulativo de interações anteriores desta sessão:\n"
                f"{memory_summary.strip()}"
            )

        return "\n\n".join(sections)

    def get_command_calls(
        self,
        user_input: str,
        state: ShellState | None = None,
        memory: "SessionMemory | None" = None,
    ) -> list[dict[str, Any]]:
        """Traduz a entrada em linguagem natural em uma sequência de chamadas de comandos.

        Args:
            user_input (str): Solicitação em texto livre digitada pelo usuário.
            state (ShellState | None, optional): Estado atual do shell usado como contexto.
                Padrão é ``None``.
            memory (SessionMemory | None, optional): Memória da sessão contendo resumo
                cumulativo e turnos recentes. Padrão é ``None``.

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

        memory_summary = ""
        history = None
        if memory is not None:
            snapshot = memory.get_snapshot()
            memory_summary = snapshot.summary
            history = memory.build_history_messages() or None

        system_instruction = self._build_system_instruction(state, memory_summary=memory_summary)
        result = self.provider.generate(
            user_input=user_input,
            system_instruction=system_instruction,
            tool_schemas=self.tool_schemas,
            history=history,
        )

        if result.command_calls:
            return [call.to_dict() for call in result.command_calls]

        if result.text:
            raise LLMToolingResponse(result.text)

        raise LLMToolingError("Desculpe, a IA não conseguiu processar sua solicitação.")

    def summarize(self, prompt: str, system_instruction: str) -> str:
        """Delega a compactação textual de histórico ao provedor ativo.

        Args:
            prompt (str): Conteúdo contendo resumo anterior e turnos antigos.
            system_instruction (str): Diretriz de formato do resumo.

        Returns:
            str: Resumo atualizado produzido pelo modelo.

        Raises:
            LLMToolingError: Se nenhum provedor estiver inicializado ou falhar a requisição.
        """
        if self.provider is None:
            raise LLMToolingError(self._init_error or LLM_TOOLING_DEFAULT_MESSAGE)

        return self.provider.summarize(prompt=prompt, system_instruction=system_instruction)

    def classify_confirmation(self, question: str, user_response: str) -> ConfirmationDecision:
        """Classifica semanticamente uma resposta livre de confirmação em modo *fail-closed*.

        Qualquer resposta incerta, condicional, inesperada ou falha de comunicação com o
        provedor retorna ``"ambiguous"`` para impedir aprovações acidentais.

        Args:
            question (str): Pergunta de confirmação apresentada ao usuário.
            user_response (str): Resposta em linguagem natural digitada pelo usuário.

        Returns:
            ConfirmationDecision: ``"approve"``, ``"reject"`` ou ``"ambiguous"``.
        """
        cleaned_response = user_response.strip()
        if self.provider is None or not cleaned_response:
            return "ambiguous"

        prompt = (
            f"Pergunta exibida ao usuário: {question}\n"
            f"Resposta do usuário: {cleaned_response}\n"
            "Classificação (APPROVE, REJECT ou AMBIGUOUS):"
        )

        try:
            raw_decision = self.provider.summarize(
                prompt=prompt,
                system_instruction=CONFIRMATION_SYSTEM_INSTRUCTION,
            )
        except Exception:  # noqa: BLE001
            # Fail-closed: erro de rede ou API nunca pode resultar em aprovação.
            return "ambiguous"

        tokens = raw_decision.strip().upper().split()
        if not tokens:
            return "ambiguous"

        verdict = tokens[0].strip(".,!?:;\"'`")
        if verdict == "APPROVE":
            return "approve"
        if verdict == "REJECT":
            return "reject"
        return "ambiguous"
