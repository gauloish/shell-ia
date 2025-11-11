from rich.console import Console
from shell_ia.core.command import BaseCommand
from shell_ia.state import ShellState
from shell_ia.core import ShellIAError
from shell_ia.utils import style_text


class ChangeDirectoryCommand(BaseCommand):
    """Implementa o comando 'cd' para mudar o diretório de trabalho atual do shell
    """

    name = "cd"

    def execute(self, state: ShellState, console: Console, path: str):
        """Muda o diretório de trabalho atual para o diretório
        dado no caminho 'path'.

        Args:
            state (ShellState): O estado do shell
            console (Console): O console que irá imprimir as saída do comando
            path (str): O caminho do novo diretório de trabalho

        Raises:
            e: _description_
        """
        try:
            state.set_cwd(path)

        except ShellIAError as e:
            target_path = state.resolve_path(path)
            styled_path = style_text(str(target_path), "bold italic green")

            console.print(f"Não foi possível mudar para o diretório \"{styled_path}\".")
            raise e
