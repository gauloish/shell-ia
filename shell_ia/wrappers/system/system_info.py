import platform
import psutil

from rich import box
from rich.console import Console
from rich.table import Table

from shell_ia.state import ShellState
from shell_ia.tools.parser import CommandParser
from shell_ia.tools.buffer import OutputBuffer
from shell_ia.core.command import SafeCommand
# from shell_ia.core.exceptions import CommandError, InvalidArgumentError


class SystemInfoCommand(SafeCommand):
    name = "info"

    def __init__(self):
        """Cria o parser para o comando 'info'.
        """
        self.parser = CommandParser(prog=self.name)

    def execute(self, state: ShellState, console: Console):
        """Imprime as informações do sistema operacional e dos recursos da máquina do usuário.

        Args:
            state (ShellState): Variável que gerencia o estado interno do shell.
            console (Console): Console que irá imprimir as saídas do comando.
        """
        table = Table(
            title="Informações do Sistema",
            title_style="white",
            show_header=True,
            border_style="bright_black",
            box=box.ROUNDED
        )

        table.add_column("Característica", style="bold cyan")
        table.add_column("Valor", style="white")

        table.add_row("Sistema Operacional", platform.system())
        table.add_row("Versão do Kernel", platform.release())
        table.add_row("Arquitetura", platform.machine())
        table.add_row("Nome do Host", platform.node())
        table.add_row("Plataforma", platform.platform())

        table.add_row("", "")
        table.add_row("CPU (Núcleos Lógicos)", str(psutil.cpu_count(logical=True)))
        table.add_row("Frequência da CPU", f"{psutil.cpu_freq().current:.0f} MHz")
        
        memory = psutil.virtual_memory()
        table.add_row("RAM Total", f"{memory.total / (1024**3):.2f} GB")
        table.add_row("RAM Disponível", f"{memory.available / (1024**3):.2f} GB")

        buffer = OutputBuffer()
        buffer.insert(table)

        buffer.print(state, console)
