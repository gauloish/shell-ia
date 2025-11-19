from rich.console import Console
from prompt_toolkit import PromptSession
from prompt_toolkit.formatted_text import FormattedText
from prompt_toolkit.history import FileHistory
from prompt_toolkit.auto_suggest import AutoSuggestFromHistory
from prompt_toolkit.styles import Style

from shell_ia.state import ShellState
from shell_ia.core import (
    ShellIAError,
    CommandValidator,
)
from shell_ia.utils import (
    style_text,
    print_error,
)
from shell_ia.cli_parser import parse_cli_command
from shell_ia.wrappers import (
    ListItemsCommand,
    RemoveItemCommand,
    CopyItemCommand,
    MoveItemCommand,
    CreateFileCommand,
    CreateDirectoryCommand,
    ChangeDirectoryCommand,
    GetCurrentDirectoryCommand,
    ReadFileCommand,
    WriteFileCommand,
    FindTextCommand,
    FindItemsCommand,
)


COMMAND_REGISTRY = [
    # Comandos do "filesystem/"
    ListItemsCommand(),
    RemoveItemCommand(),
    CopyItemCommand(),
    MoveItemCommand(),
    CreateFileCommand(),
    CreateDirectoryCommand(),

    # Comandos de "navigation/"
    ChangeDirectoryCommand(),
    GetCurrentDirectoryCommand(),

    # Comandos de "operations/
    ReadFileCommand(),
    WriteFileCommand(),

    # Comandos de "search/"
    FindTextCommand(),
    FindItemsCommand(),
]

COMMAND_MAP = {cmd.name: cmd for cmd in COMMAND_REGISTRY}


def start_loop(state: ShellState):
    """Inicia o loop principal do REPL."""

    console = Console()
    console.print(style_text("Bem-vindo ao Shell-IA!!!\n", "bold green"))

    history_file_path = state.home / ".shell_ia_history"
    history = FileHistory(history_file_path)

    custom_style = Style.from_dict({
        "placeholder": "fg:dimgrey",
        "prompt.shell": "bold fg:white",
        "prompt.username": "bold fg:white",
        "prompt.separator": "fg:white",
        "prompt.path": "fg:white",
        "prompt.dollar": "fg:white",
    })

    session = PromptSession(
        history=history,
        style=custom_style,
        auto_suggest=AutoSuggestFromHistory()
    )

    # TODO: usar o validador no executor antes de prosseguir para os comandos
    validator = CommandValidator() # noqa: F841, E261

    while True:
        try:
            cwd = state.get_display_cwd()

            prompt_message = FormattedText([
                ("class:prompt.shell", "shell-ia"),
                ("class:prompt.separator", ":"),
                # ("class:prompt.username", f"{state.username}"),
                ("class:prompt.path", f"({cwd})"),
                ("class:prompt.dollar", "$ "),
            ])

            placeholder = FormattedText([
                ("class:placeholder", "Peça ao Shell-IA...")
            ])

            user_input = session.prompt(
                prompt_message,
                placeholder=placeholder
            )

            result = parse_cli_command(user_input)

            if result is None:
                continue

            cmd = result["cmd"]
            args = result["args"]

            try:
                COMMAND_MAP[cmd].execute(state, console, **args)
            except ShellIAError as e:
                print_error(console, f"{e.message}!!!")

        except KeyboardInterrupt:
            break
        except EOFError:
            break

    console.print(style_text("Saindo...", "bold yellow"))
