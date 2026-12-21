"""Loop principal de leitura, interpretação e execução (REPL) do Shell-IA."""

from prompt_toolkit import PromptSession
from prompt_toolkit.auto_suggest import AutoSuggestFromHistory
from prompt_toolkit.formatted_text import FormattedText
from prompt_toolkit.history import FileHistory
from prompt_toolkit.styles import Style
from rich.console import Console

from shell_ia.core.exceptions import ShellExit
from shell_ia.state import ShellState
from shell_ia.tools.executor import CommandExecutor
from shell_ia.tools.llm_client import LLMClient
from shell_ia.tools.memory import SessionMemory
from shell_ia.tools.validator import CommandValidator
from shell_ia.utils.format import print_error, style_text


def start_loop(state: ShellState, console: Console | None = None) -> None:
    """Inicia o loop interativo do REPL do Shell-IA com memória por sessão.

    Args:
        state (ShellState): Estado inicializado do shell contendo configurações e CWD.
        console (Console | None, optional): Console Rich utilizado na renderização.
            Quando omitido, cria uma nova instância de ``Console``.
    """
    active_console = console or Console()
    active_console.clear()
    active_console.print(style_text("Bem-vindo ao Shell-IA!\n", "bold green"))

    if state.settings is not None:
        history_file_path = state.settings.resolved_history_file
    else:
        history_file_path = state.home / ".shell_ia_history"

    history_file_path.parent.mkdir(parents=True, exist_ok=True)
    history = FileHistory(str(history_file_path))

    custom_style = Style.from_dict(
        {
            "placeholder": "fg:dimgrey",
            "prompt.shell": "bold fg:white",
            "prompt.username": "bold fg:white",
            "prompt.separator": "fg:white",
            "prompt.path": "fg:white",
            "prompt.dollar": "fg:white",
        }
    )

    session: PromptSession[str] = PromptSession(
        history=history,
        style=custom_style,
        auto_suggest=AutoSuggestFromHistory(),
    )

    executor = CommandExecutor()
    llm_client = LLMClient(settings=state.settings)
    llm_validation_enabled = (
        state.settings.shell_ia_llm_validation_enabled if state.settings is not None else True
    )
    validator = CommandValidator(
        classifier=llm_client.classify_confirmation if llm_validation_enabled else None
    )
    memory = SessionMemory.from_settings(state.settings, summarizer=llm_client.summarize)

    try:
        while True:
            try:
                cwd = state.get_display_cwd()

                prompt_message = FormattedText(
                    [
                        ("class:prompt.shell", "shell-ia"),
                        ("class:prompt.separator", ":"),
                        ("class:prompt.path", f"({cwd})"),
                        ("class:prompt.dollar", "$ "),
                    ]
                )

                placeholder = FormattedText([("class:placeholder", "Peça ao Shell-IA...")])

                user_input = session.prompt(
                    prompt_message,
                    placeholder=placeholder,
                )

                executor.execute(
                    state,
                    active_console,
                    validator,
                    llm_client,
                    user_input,
                    memory=memory,
                )

            except (ShellExit, KeyboardInterrupt, EOFError):
                break
            except Exception as exc:  # noqa: BLE001
                # Proteção de último nível para impedir que falhas inesperadas encerrem a sessão.
                print_error(active_console, f"Erro inesperado na sessão: {exc}")
    finally:
        if memory is not None:
            memory.close(wait=False)

    active_console.print(style_text("\nSaindo...", "bold yellow"))
