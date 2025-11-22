import psutil

from rich import box
from rich.console import Console
from rich.table import Table

from shell_ia.state import ShellState
from shell_ia.core.command import SafeCommand
from shell_ia.tools.buffer import OutputBuffer
from shell_ia.tools.parser import CommandParser
from shell_ia.core.exceptions import ShellIAError


class ListProcessesCommand(SafeCommand):
    """Implementa o comando 'ps' do POSIX.
    """
    name = "ps"

    def __init__(self):
        """Criar o parser para o comando 'ps'.
        """
        self.parser = CommandParser(prog=self.name)

        self.parser.add_argument("limit", nargs="?", default=20, type=int)

    def execute(self, state: ShellState, console: Console, limit: int = 20):
        """Lista os processos ativos no momento.

        Args:
            state (ShellState): Variável que gerencia o estado interno do shell.
            console (Console): Console que irá imprimir as saídas do comando.
            limit (int, optional): A quantidade de processos que será listada.
                Se negativo, imprime todos os processos. Defaults to 20.

        Raises:
            ShellIAError: Lançada caso ocorra algum erro ao listar os processos.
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
            processes = []

            for proc in psutil.process_iter(["pid", "name", "cpu_percent", "memory_percent"]):
                processes.append(proc.info)

            processes.sort(key=lambda x: x.get("cpu_percent", 0.0), reverse=True)
            
            if limit <= 0 or limit > len(processes):
                limit = len(processes)

            total_memory = psutil.virtual_memory().total

            for info in processes[:limit]:
                memory_usage = (total_memory * info["memory_percent"]) / 100.0
                memory_usage /= (1024.0**3)

                table.add_row(
                    str(info["pid"]),
                    info["name"][:30],
                    "{:.2f} %".format(info["cpu_percent"]),
                    "{:.2f} GB".format(memory_usage)
                )
            
            buffer = OutputBuffer()
            buffer.insert(table)
            
            buffer.print(state, console)

        except Exception:
            raise ShellIAError("Falha ao listar os processos ativos")
