from rich.console import Console
from shell_ia.core import SafeCommand
from shell_ia.core import ArgumentParser
from shell_ia.state import ShellState


class ChangeDirectoryCommand(SafeCommand):
    """Implementa o comando 'cd' para mudar o diretório de trabalho atual do shell.
    """

    name = "cd"

    def __init__(self):
        """Cria o parser para o comando 'cd'.
        """
        self.parser = ArgumentParser(prog=self.name)

        self.parser.add_argument("path", default="~", type=str)

    def execute(self, state: ShellState, console: Console, path: str = "~"):
        """Muda o diretório de trabalho atual para o diretório
        dado no caminho 'path'.

        Args:
            state (ShellState): O estado do shell.
            console (Console): O console que irá imprimir as saída do comando.
            path (str): O caminho do novo diretório de trabalho. Defaults to '~'.
        """
        state.set_cwd(path)
