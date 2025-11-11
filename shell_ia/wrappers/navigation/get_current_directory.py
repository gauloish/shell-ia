from rich.console import Console
from rich.panel import Panel
from rich.columns import Columns
from shell_ia.core.command import BaseCommand
from shell_ia.state import ShellState
from shell_ia.utils import style_text


class GetCurrentDirectoryCommand(BaseCommand):
    """Simula o comando "pwd" do padrão POSIX

    Args:
        BaseCommand (_type_): _description_
    """
    name = "pwd"

    def execute(self, state: ShellState, console: Console):
        """Imprime o diretório de trabalho atual do shell.

        Args:
            state (ShellState): Variável que gerencia o estado do shell
            console (Console): Console usado para imprimir as saídas do comando
        """
        display_cwd = state.get_display_cwd(short=False)
        display_cwd = style_text(display_cwd, "bold green")

        if True:
            console.print(Panel(
                Columns([display_cwd], expand=False),
                title=style_text("Diretório de Trabalho Atual", "bold white"),
                border_style="bold dim",
                style="white",
                expand=False,
                title_align="left",
            ))
        else:
            console.print(f"Diretório de trabalho atual: {display_cwd}.\n")


