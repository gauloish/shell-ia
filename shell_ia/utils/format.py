from rich.markup import escape
from rich.console import Console

from shell_ia.core.exceptions import ShellIAError


def style_text(text: str, tags: str) -> str:
    """Adiciona formatação estilizada para o texto

    Args:
        text (str): Texto a ser formatado
        tags (str): Tags de estilização

    Returns:
        str: Retorna string com o texto formatado
    """
    if not text:
        return ""

    return f"[{tags}]{escape(text)}[/]"


def print_error(console: Console, exception: ShellIAError):
    """Imprime erros do Shell de maneira formata e estilizada

    Args:
        console (Console): Console para imprimir o erro no shell
        exception (ShellIAError): Exceção do que erro que será impresso
    """
    message_prefix = style_text("Erro", "red bold")
    message_suffix = style_text(exception.message, "white")

    console.print(f"\n{message_prefix}: {message_suffix}!!!\n")
