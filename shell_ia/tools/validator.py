"""Validador interativo (human-in-the-loop) para confirmação de comandos críticos."""

from collections.abc import Callable
from typing import Literal

from prompt_toolkit import PromptSession
from prompt_toolkit.formatted_text import FormattedText
from prompt_toolkit.styles import Style
from rich.console import Console, RenderableType

from shell_ia.utils.format import style_text

OK_RESPONSES = frozenset({"sim", "s", "yes", "y", "ok"})
NOT_OK_RESPONSES = frozenset({"não", "nao", "n", "no"})

ConfirmationDecision = Literal["approve", "reject", "ambiguous"]
ConfirmationClassifier = Callable[[str, str], ConfirmationDecision]


class CommandValidator:
    """Solicita confirmação explícita do usuário antes de executar operações críticas.

    Utiliza um *fast-path* local determinístico para respostas diretas (``sim``, ``não``,
    etc.) e, opcionalmente, delega frases em linguagem natural para um classificador
    semântico *fail-closed* baseado em LLM.

    Attributes:
        session (PromptSession[str]): Sessão do ``prompt_toolkit`` para leitura da resposta.
        classifier (ConfirmationClassifier | None): Classificador semântico opcional para
            interpretar respostas em linguagem natural.
    """

    def __init__(self, classifier: ConfirmationClassifier | None = None) -> None:
        """Inicializa a sessão de prompt estilizada e o classificador opcional.

        Args:
            classifier (ConfirmationClassifier | None, optional): Callback
                ``(question, user_response) -> "approve" | "reject" | "ambiguous"``.
                Quando ``None``, aceita apenas respostas das listas determinísticas.
        """
        self.classifier = classifier
        self.session: PromptSession[str] = PromptSession(
            style=Style.from_dict(
                {
                    "placeholder": "fg:dimgrey",
                    "prompt.validation": "fg:white",
                }
            )
        )

    def _classify_natural_response(
        self,
        question: str,
        user_response: str,
    ) -> ConfirmationDecision:
        """Aciona o classificador semântico em modo *fail-closed* para respostas livres.

        Args:
            question (str): Pergunta original de confirmação.
            user_response (str): Texto livre digitado pelo usuário.

        Returns:
            ConfirmationDecision: ``"approve"``, ``"reject"`` ou ``"ambiguous"``.
        """
        if self.classifier is None:
            return "ambiguous"

        try:
            decision = self.classifier(question, user_response)
        except Exception:  # noqa: BLE001
            return "ambiguous"

        if decision in ("approve", "reject"):
            return decision
        return "ambiguous"

    def validate(
        self,
        console: Console,
        question: str,
        extra_content: RenderableType | None = None,
    ) -> bool:
        """Exibe uma pergunta de confirmação e aguarda decisão clara do usuário.

        Respostas diretas passam pelo *fast-path* local sem custo de API; frases livres
        podem ser interpretadas pelo classificador semântico. Em caso de ambiguidade,
        solicita uma resposta mais clara. Interrupções via ``Ctrl+C`` ou ``Ctrl+D``
        cancelam apenas a operação atual, retornando ``False`` sem encerrar o REPL.

        Args:
            console (Console): Console Rich onde a pergunta e prévia serão exibidas.
            question (str): Pergunta de confirmação apresentada ao usuário.
            extra_content (RenderableType | None, optional): Conteúdo visual adicional
                (como prévia de texto a ser gravado). Padrão é ``None``.

        Returns:
            bool: ``True`` se o usuário confirmar; ``False`` se recusar ou cancelar.
        """
        message = (
            f"\n{question} "
            f"{style_text('(', 'bright_black')}"
            f"{style_text('"Sim"', 'white')} "
            f"{style_text('para sim,', 'bright_black')} "
            f"{style_text('"Não"', 'white')} "
            f"{style_text('para não)', 'bright_black')}"
        )

        prompt_message = FormattedText([("class:prompt.validation", "Digite sua resposta: ")])
        placeholder = FormattedText([("class:placeholder", "Sua resposta...")])

        console.print(message, style="white")

        if extra_content is not None:
            console.print("", extra_content, "")

        while True:
            try:
                user_input = self.session.prompt(
                    message=prompt_message,
                    placeholder=placeholder,
                )
            except (KeyboardInterrupt, EOFError):
                return False

            raw_response = user_input.strip()
            if not raw_response:
                continue

            normalized = raw_response.lower()

            if normalized in NOT_OK_RESPONSES:
                return False

            if normalized in OK_RESPONSES:
                return True

            if self.classifier is not None:
                decision = self._classify_natural_response(question, raw_response)
                if decision == "approve":
                    return True
                if decision == "reject":
                    return False

                console.print(
                    style_text(
                        "Resposta ambígua. Por favor, confirme ou recuse de forma mais clara "
                        '(por exemplo, "Sim" ou "Não").',
                        "yellow",
                    )
                )
            else:
                console.print(
                    style_text('Resposta não reconhecida. Digite "Sim" ou "Não".', "yellow")
                )
