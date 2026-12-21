"""Wrapper do comando ``ps`` para listagem de processos ativos do sistema operacional."""

import psutil
from rich import box
from rich.console import Console
from rich.table import Table

from shell_ia.core.command import SafeCommand
from shell_ia.core.exceptions import ShellIAError
from shell_ia.state import ShellState
from shell_ia.tools.buffer import OutputBuffer
from shell_ia.tools.parser import CommandParser


class ListProcessesCommand(SafeCommand):
    """Implementa o comando ``ps`` listando processos ativos ordenados por uso de CPU."""

    name = "ps"
    category = "Sistema"

    def __init__(self) -> None:
        """Configura o parser de argumentos para o comando ``ps``."""
        super().__init__()
        self.parser = CommandParser(prog=self.name)
        self.parser.add_argument("limit", nargs="?", default=20, type=int)

    def execute(self, state: ShellState, console: Console, limit: int = 20) -> None:
        """Lista os processos ativos no sistema ordenados de forma decrescente por CPU.

        Args:
            state (ShellState): Estado atual do shell.
            console (Console): Console Rich para renderização da tabela.
            limit (int, optional): Quantidade máxima de processos exibidos. Valores
                menores ou iguais a zero exibem todos os processos. Padrão é ``20``.

        Raises:
            ShellIAError: Se ocorrer erro ao consultar os processos do sistema.
        """
        table = Table(
            title="Processos Ativos",
            title_style="white",
            show_header=True,
            border_style="bright_black",
            header_style="bold white",
            box=box.ROUNDED,
        )

        table.add_column("PID", style="cyan")
        table.add_column("Nome", style="white")
        table.add_column("CPU", style="white", justify="right")
        table.add_column("Memória", style="white", justify="right")

        try:
            processes = [
                proc.info
                for proc in psutil.process_iter(["pid", "name", "cpu_percent", "memory_percent"])
            ]

            processes.sort(key=lambda item: item.get("cpu_percent") or 0.0, reverse=True)

            effective_limit = len(processes) if limit <= 0 or limit > len(processes) else limit
            total_memory = psutil.virtual_memory().total

            for info in processes[:effective_limit]:
                pid = info.get("pid")
                name = str(info.get("name") or "<desconhecido>")[:30]
                cpu_percent = float(info.get("cpu_percent") or 0.0)
                memory_percent = float(info.get("memory_percent") or 0.0)
                memory_gb = ((total_memory * memory_percent) / 100.0) / (1024.0**3)

                table.add_row(
                    str(pid),
                    name,
                    f"{cpu_percent:.2f} %",
                    f"{memory_gb:.2f} GB",
                )

            buffer = OutputBuffer()
            buffer.insert(table)
            buffer.print(state, console)
        except (psutil.Error, OSError) as exc:
            raise ShellIAError("Falha ao listar os processos ativos") from exc
