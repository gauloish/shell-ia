from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from shell_ia.core.command import BaseCommand
from shell_ia.state import ShellState
from shell_ia.utils import style_text


class GetCurrentDirectoryCommand(BaseCommand):
    """Simula o comando "pwd" do padrão POSIX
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

        grid = Table.grid(expand=False)

        grid.add_column()
        grid.add_row(display_cwd)

        panel = Panel.fit(
            grid,
            title=style_text("Diretório de Trabalho Atual", "bold white"),
            border_style="bright_black",
            style="white",
            title_align="left",
        )

        console.print(panel)
