"""Wrapper do comando ``clear`` para limpeza multiplataforma do terminal."""

from rich.console import Console

from shell_ia.core.command import SafeCommand
from shell_ia.state import ShellState
from shell_ia.tools.parser import CommandParser


class ClearTerminalCommand(SafeCommand):
    """Implementa o comando ``clear`` usando a limpeza nativa do console Rich."""

    name = "clear"
    category = "Terminal"

    def __init__(self) -> None:
        """Configura o parser de argumentos para o comando ``clear``."""
        super().__init__()
        self.parser = CommandParser(prog=self.name)

    def execute(self, state: ShellState, console: Console) -> None:
        """Limpa a tela do terminal de forma portável sem invocar subshell do SO.

        Args:
            state (ShellState): Estado atual do shell.
            console (Console): Console Rich cuja tela será limpa.
        """
        console.clear()
