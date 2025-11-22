from typing import Any

from rich.console import Console
from prompt_toolkit import PromptSession
from prompt_toolkit.formatted_text import FormattedText
from prompt_toolkit.styles import Style

from shell_ia.utils.format import style_text

OK_RESPONSES = ["sim", "s", "yes", "y", "ok"]
NOT_OK_RESPONSES = ["não", "nao", "n", "no"]


class CommandValidator:
    """Classe que valida a entrada do usuário.
    """
    def __init__(self):
        self.session = PromptSession(
            style=Style.from_dict({
                "placeholder": "fg:dimgrey",
                "prompt.validation": "fg:white",
            })
        )
    
    def validate(self, console: Console, question: str, extra_content: Any = None) -> bool:
        """Valida a entrada do usuário.

        Args:
            console (Console): Console que irá imprimir o texto para o usuário.
            question (str): Questão de validação para o usuário.

        Returns:
            bool: Se True, o usuário confirma a validade da entrada. Se False, ele não confirma.
        """
        message = "\n{} {}{} {} {} {}".format(
            question,
            style_text("(", "bright_black"),
            style_text("\"Sim\"", "white"),
            style_text("para sim,", "bright_black"),
            style_text("\"Não\"", "white"),
            style_text("para não)", "bright_black")
        )

        prompt_message = FormattedText([
            ("class:prompt.validation", "Digite sua resposta: "),
        ])

        placeholder = FormattedText([
            ("class:placeholder", "Sua resposta...")
        ])

        console.print(message, style="white")

        if extra_content:
            console.print("", extra_content, "")

        while True:
            user_input = self.session.prompt(
                message=prompt_message,
                placeholder=placeholder,
            )

            response = user_input.strip().lower()

            if response in NOT_OK_RESPONSES:
                return False
            
            elif response in OK_RESPONSES:
                break
        
        return True
