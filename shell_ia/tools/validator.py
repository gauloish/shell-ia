"""Validador interativo (human-in-the-loop) para confirmação de comandos críticos."""

from prompt_toolkit import PromptSession
from prompt_toolkit.formatted_text import FormattedText
from prompt_toolkit.styles import Style
from rich.console import Console, RenderableType

from shell_ia.utils.format import style_text

OK_RESPONSES = frozenset({"sim", "s", "yes", "y", "ok"})
NOT_OK_RESPONSES = frozenset({"não", "nao", "n", "no"})


class CommandValidator:
    """Solicita confirmação explícita do usuário antes de executar operações críticas.

    Attributes:
        session (PromptSession[str]): Sessão do ``prompt_toolkit`` para leitura da resposta.
    """

    def __init__(self) -> None:
        """Inicializa a sessão de prompt estilizada para confirmações."""
        self.session: PromptSession[str] = PromptSession(
            style=Style.from_dict(
                {
                    "placeholder": "fg:dimgrey",
                    "prompt.validation": "fg:white",
                }
            )
        )

    def validate(
        self,
        console: Console,
        question: str,
        extra_content: RenderableType | None = None,
    ) -> bool:
        """Exibe uma pergunta de confirmação e aguarda resposta explícita do usuário.

        Interrupções via ``Ctrl+C`` ou ``Ctrl+D`` cancelam apenas a operação atual,
        retornando ``False`` sem encerrar o REPL.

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

            response = user_input.strip().lower()

            if response in NOT_OK_RESPONSES:
                return False

            if response in OK_RESPONSES:
                return True
