from rich.console import Console
from prompt_toolkit import PromptSession
from prompt_toolkit.formatted_text import FormattedText
from prompt_toolkit.history import FileHistory
from prompt_toolkit.auto_suggest import AutoSuggestFromHistory
from prompt_toolkit.styles import Style

from shell_ia.state import ShellState
from shell_ia.tools.validator import CommandValidator
from shell_ia.tools.executor import CommandExecutor
from shell_ia.tools.llm_client import LLMClient
from shell_ia.core.exceptions import ShellExit
from shell_ia.utils.format import style_text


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

    validator = CommandValidator()
    executor = CommandExecutor()
    llm_client = LLMClient()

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

            executor.execute(state, console, validator, llm_client, user_input)

        except (ShellExit, KeyboardInterrupt, EOFError):
            break

        # TODO: descomentar quando o shell estiver pronto.
        # except Exception:
        #     continue

    console.print(style_text("\nSaindo...", "bold yellow"))
