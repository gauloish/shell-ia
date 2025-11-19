from rich.console import Console

from shell_ia.core import SafeCommand
from shell_ia.core import ArgumentParser
from shell_ia.state import ShellState
from shell_ia.utils import (
    style_path,
    print_response,
)


class GetCurrentDirectoryCommand(SafeCommand):
    """Simula o comando "pwd" do padrão POSIX.
    """
    name = "pwd"

    def __init__(self):
        """Cria o parser para o comando 'pwd'.
        """
        self.parser = ArgumentParser(prog=self.name)

    def execute(self, state: ShellState, console: Console):
        """Imprime o diretório de trabalho atual do shell.

        Args:
            state (ShellState): Variável que gerencia o estado do shell.
            console (Console): Console usado para imprimir as saídas do comando.
        """
        cwd = state.get_display_cwd(short=False)

        print_response(
            console,
            title="Diretório de Trabalho Atual",
            message=style_path(cwd)
        )
