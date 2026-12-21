"""Wrapper do comando ``cd`` para alteração do diretório de trabalho atual."""

from rich.console import Console

from shell_ia.core.command import SafeCommand
from shell_ia.state import ShellState
from shell_ia.tools.parser import CommandParser


class ChangeDirectoryCommand(SafeCommand):
    """Implementa o comando ``cd`` para alterar o diretório de trabalho atual do shell."""

    name = "cd"
    category = "Navegação"

    def __init__(self) -> None:
        """Configura o parser de argumentos para o comando ``cd``."""
        super().__init__()
        self.parser = CommandParser(prog=self.name)
        self.parser.add_argument("path", nargs="?", default="~", type=str)

    def execute(self, state: ShellState, console: Console, path: str = "~") -> None:
        """Altera o diretório de trabalho atual para ``path``.

        Args:
            state (ShellState): Estado atual do shell.
            console (Console): Console Rich (não utilizado diretamente pelo comando).
            path (str, optional): Caminho do diretório de destino. Padrão é ``"~"``.
        """
        state.set_cwd(path)
