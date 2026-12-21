"""Wrapper do comando ``pwd`` para exibição do diretório de trabalho atual."""

from rich.console import Console

from shell_ia.core.command import SafeCommand
from shell_ia.state import ShellState
from shell_ia.tools.buffer import OutputBuffer
from shell_ia.tools.parser import CommandParser
from shell_ia.utils.format import format_response, style_path, style_text


class GetCurrentDirectoryCommand(SafeCommand):
    """Implementa o comando ``pwd`` do padrão POSIX."""

    name = "pwd"
    category = "Navegação"

    def __init__(self) -> None:
        """Configura o parser de argumentos para o comando ``pwd``."""
        super().__init__()
        self.parser = CommandParser(prog=self.name)

    def execute(self, state: ShellState, console: Console) -> None:
        """Imprime o caminho absoluto do diretório de trabalho atual do shell.

        Args:
            state (ShellState): Estado atual do shell.
            console (Console): Console Rich para exibição do resultado.
        """
        cwd = state.get_display_cwd(short=False)
        buffer = OutputBuffer()
        buffer.insert(
            format_response(
                title=style_text("Diretório de Trabalho Atual", "bold white"),
                message=style_path(cwd),
            )
        )
        buffer.print(state, console)
