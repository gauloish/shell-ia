import sys
import os
import subprocess

from dotenv import load_dotenv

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
from shell_ia.utils.format import (
    style_text,
    print_error,
)


def check_requirements(state: ShellState, console: Console):
    """Faz a verificação dos requisitos mínimos de execução."""
    load_dotenv()

    if not os.getenv("GEMINI_API_KEY"):
        print_error(
            console,
            message="Você precisa definir uma chave GEMINI_API_KEY para executar o Shell-IA!!!"
        )
        sys.exit(0)

    version = (
        sys.version_info.major,
        sys.version_info.minor,
    )

    if version != (3, 13):
        print_error(
            console,
            message="A versão 3.13 do Python é necessário para executar o Shell-IA!!!"
        )
        sys.exit(0)
    
    if state.system == "Windows":
        subprocess.run("cls", shell=True)
        
    elif state.system in ("Linux", "Darwin"):
        subprocess.run(["clear"])


def start_loop(state: ShellState):
    """Inicia o loop principal do REPL."""

    console = Console()
    check_requirements(state, console)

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
