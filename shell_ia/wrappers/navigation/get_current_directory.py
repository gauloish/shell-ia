from rich.console import Console

from shell_ia.core.command import SafeCommand
from shell_ia.tools.parser import CommandParser
from shell_ia.tools.buffer import OutputBuffer
from shell_ia.utils.format import (
    style_path,
    style_text,
    format_response,
)
from shell_ia.state import ShellState


class GetCurrentDirectoryCommand(SafeCommand):
    """Simula o comando "pwd" do padrão POSIX.
    """
    name = "pwd"

    def __init__(self):
        """Cria o parser para o comando 'pwd'.
        """
        self.parser = CommandParser(prog=self.name)

    def execute(self, state: ShellState, console: Console):
        """Imprime o diretório de trabalho atual do shell.

        Args:
            state (ShellState): Variável que gerencia o estado do shell.
            console (Console): Console usado para imprimir as saídas do comando.
        """
        cwd = state.get_display_cwd(short=False)
        buffer = OutputBuffer()

        buffer.insert(format_response(
            title=style_text("Diretório de Trabalho Atual", "bold white"),
            message=style_path(cwd)
        ))

        buffer.print(state, console)
