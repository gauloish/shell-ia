from rich.markup import escape
from rich.console import Console

from shell_ia.core.exceptions import ShellIAError


def style_text(text: str, tags: str) -> str:
    if not text:
        return ""

    return f"[{tags}]{escape(text)}[/]"


def print_error(console: Console, exception: ShellIAError):
    message_prefix = style_text("Erro", "red bold")
    message_suffix = style_text(exception.message, "white bold")

    console.print(f"{message_prefix}: {message_suffix}")
