"""Ponto de entrada CLI do Shell-IA."""

import sys

from rich.console import Console

from shell_ia import repl, state
from shell_ia.config import load_settings
from shell_ia.core.exceptions import ShellIAError
from shell_ia.utils.format import print_error


def main() -> None:
    """Inicializa as configurações, o estado do shell e o loop interativo do REPL.

    Em caso de falha de configuração, política de segurança ou plataforma não
    suportada, exibe mensagem formatada e encerra o processo com código ``1``.
    """
    console = Console()

    try:
        settings = load_settings()
        shell_state = state.ShellState(settings=settings)
    except ShellIAError as exc:
        print_error(console, exc.message)
        sys.exit(1)

    repl.start_loop(shell_state, console=console)


if __name__ == "__main__":
    main()
