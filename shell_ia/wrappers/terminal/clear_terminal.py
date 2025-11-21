import subprocess

from rich.console import Console

from shell_ia.state import ShellState
from shell_ia.core.command import SafeCommand
from shell_ia.tools.parser import CommandParser


class ClearTerminalCommand(SafeCommand):
    """Implementa o comando 'clear', que limpa a tela do terminal.
    """
    name = "clear"

    def __init__(self):
        """Cria o parser para o comando 'clear'.
        """
        self.parser = CommandParser(prog=self.name)

    def execute(self, state: ShellState, console: Console):
        """Limpa a tela do terminal.

        Args:
            state (ShellState): Variável que controla o estado interno do shell.
            console (Console): Console que irá imprimir a saída do comando.
        """
        if state.system == "Windows":
            subprocess.run("cls", shell=True)
        
        elif state.system in ("Linux", "Darwin"):
            subprocess.run(["clear"])
