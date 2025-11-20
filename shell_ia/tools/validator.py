from rich.console import Console
from prompt_toolkit import PromptSession
from prompt_toolkit.formatted_text import FormattedText
from prompt_toolkit.styles import Style

from shell_ia.utils.format import style_text


class CommandValidator:
    """Classe que valida a entrada do usuário.
    """
    def __init__(self):
        self.session = PromptSession(
            style=Style.from_dict({
                "prompt.validation": "fg:white",
                "placeholder": "fg:dimgrey",
            })
        )
    
    def validate(self, console: Console, question: str, ok: str = "Sim", not_ok: str = "Não") -> bool:
        """Valida a entrada do usuário.

        Args:
            console (Console): Console que irá imprimir o texto para o usuário.
            question (str): Questão de validação para o usuário.
            ok (str, optional): Resposta para confirmação da validade da entrada. Defaults to "Sim".
            not_ok (str, optional): Resposta para não confirmação da validade da entrada. Defaults to "Não".

        Returns:
            bool: Se True, o usuário confirma a validade da entrada. Se False, ele não confirma.
        """
        message = "{} (\"{}\" para sim, \"{}\" para não)".format(
            style_text(question, "bold white"),
            style_text(ok, "bold green"),
            style_text(not_ok, "bold green"),
        )

        prompt_message = FormattedText([
            ("class:prompt.validation", "Digite sua resposta: "),
        ])

        placeholder = FormattedText([
            ("class:placeholder", "Sua resposta...")
        ])

        ok = ok.strip()
        not_ok = not_ok.strip()

        while True:
            console.print(message)

            user_input = self.session.prompt(
                message=prompt_message,
                placeholder=placeholder,
            )

            response = user_input.strip().lower()

            if response == not_ok.lower():
                return False
            elif response == ok.lower():
                break
        
        return True
