"""Wrapper do comando ``info`` para exibição de informações do sistema e hardware."""

import platform

import psutil
from rich import box
from rich.console import Console
from rich.table import Table

from shell_ia.core.command import SafeCommand
from shell_ia.state import ShellState
from shell_ia.tools.buffer import OutputBuffer
from shell_ia.tools.parser import CommandParser


class SystemInfoCommand(SafeCommand):
    """Implementa o comando ``info`` exibindo metadados do SO, CPU e memória RAM."""

    name = "info"
    category = "Sistema"

    def __init__(self) -> None:
        """Configura o parser de argumentos para o comando ``info``."""
        super().__init__()
        self.parser = CommandParser(prog=self.name)

    def execute(self, state: ShellState, console: Console) -> None:
        """Coleta e imprime informações do sistema operacional e recursos de hardware.

        Trata graciosamente ambientes (containers, VMs ou Apple Silicon) onde
        ``psutil.cpu_freq()`` ou ``psutil.cpu_count()`` retornam ``None``.

        Args:
            state (ShellState): Estado atual do shell.
            console (Console): Console Rich para impressão da tabela.
        """
        table = Table(
            title="Informações do Sistema",
            title_style="white",
            show_header=True,
            border_style="bright_black",
            box=box.ROUNDED,
        )

        table.add_column("Característica", style="bold cyan")
        table.add_column("Valor", style="white")

        table.add_row("Sistema Operacional", platform.system())
        table.add_row("Versão do Kernel", platform.release())
        table.add_row("Arquitetura", platform.machine())
        table.add_row("Nome do Host", platform.node())
        table.add_row("Plataforma", platform.platform())

        cpu_cores = psutil.cpu_count(logical=True)
        cpu_freq_fn = getattr(psutil, "cpu_freq", None)
        cpu_freq = cpu_freq_fn() if callable(cpu_freq_fn) else None
        cpu_freq_display = f"{cpu_freq.current:.0f} MHz" if cpu_freq is not None else "N/A"

        table.add_row("", "")
        table.add_row("CPU (Núcleos Lógicos)", str(cpu_cores) if cpu_cores is not None else "N/A")
        table.add_row("Frequência da CPU", cpu_freq_display)

        memory = psutil.virtual_memory()
        table.add_row("RAM Total", f"{memory.total / (1024**3):.2f} GB")
        table.add_row("RAM Disponível", f"{memory.available / (1024**3):.2f} GB")

        buffer = OutputBuffer()
        buffer.insert(table)
        buffer.print(state, console)
