from pathlib import Path

from rich.console import Console
from prompt_toolkit import PromptSession
from prompt_toolkit.history import FileHistory
from prompt_toolkit.auto_suggest import AutoSuggestFromHistory
from prompt_toolkit.styles import Style

from shell_ia.state import ShellState
from shell_ia.utils import style_text, print_error
from shell_ia.wrappers import (
    ListItemsCommand,
    ChangeDirectoryCommand,
)
from shell_ia.core import (
    ShellIAError,
)

COMMAND_REGISTRY = [
    ListItemsCommand(),
    ChangeDirectoryCommand(),
]

COMMAND_MAP = {cmd.name: cmd for cmd in COMMAND_REGISTRY}


def start_loop(state: ShellState):
    """Inicia o loop principal do REPL."""

    console = Console()
    console.print(style_text("Bem-vindo ao Shell-IA!", "bold green"))

    history_file_path = Path.home() / ".shell_ia_history"
    history = FileHistory(history_file_path)

    custom_style = Style.from_dict({
        "placeholder": "fg:dimgrey",
        "prompt.shell": "bold fg:white",
        "prompt.separator": "fg:white",
        "prompt.path": "fg:white",
        "prompt.dollar": "fg:white",
    })

    session = PromptSession(
        history=history,
        style=custom_style,
        auto_suggest=AutoSuggestFromHistory()
    )

    while True:
        try:
            cwd = state.get_display_cwd()

            prompt_message = [
                ("class:prompt.shell", "shell-ia"),
                ("class:prompt.separator", ":"),
                ("class:prompt.path", f"({str(cwd)})"),
                ("class:prompt.dollar", "$ "),
            ]

            placeholder = [
                ("class:placeholder", "Peça ao alfa-IA...para mogar os betinhas")
            ]

            user_input = session.prompt(
                prompt_message,
                placeholder=placeholder
            )

            try:
                user_input = user_input.split()

                cmd = user_input[0]
                arg = user_input[1]

                COMMAND_MAP[cmd].execute(state, console, arg)
            except ShellIAError as e:
                print_error(console, e)
            except Exception:
                print_error(console, ShellIAError())

        except KeyboardInterrupt:
            break
        except EOFError:
            break

    console.print(style_text("Saindo...", "bold yellow"))
