from pathlib import Path
from rich.console import Console
from prompt_toolkit import PromptSession
from prompt_toolkit.history import FileHistory
from prompt_toolkit.auto_suggest import AutoSuggestFromHistory
from prompt_toolkit.styles import Style

from shell_ia.state import ShellState


def start_loop(state: ShellState):
    """Inicia o loop principal do REPL."""

    console = Console()
    console.print("[bold green]Bem-vindo ao Shell-IA![/bold green]\n")

    history_file_path = Path.home() / ".shell_ia_history"
    history = FileHistory(history_file_path)

    custom_style = Style.from_dict({
        'placeholder': 'fg:dimgrey',
        'prompt.shell': 'bold fg:white',
        'prompt.separator': 'fg:white',
        'prompt.path': 'fg:white',
        'prompt.dollar': 'fg:white',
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
                ("class:placeholder", "Peça ao Shell-IA...")
            ]

            user_input = session.prompt(
                prompt_message,
                placeholder=placeholder
            )

        except KeyboardInterrupt:
            break
        except EOFError:
            break

    console.print("[bold yellow]Saindo...[/bold yellow]")
