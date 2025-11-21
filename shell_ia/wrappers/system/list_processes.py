import psutil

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

        self.parser.add_argument("limit", nargs="?", default=-1, type=int)

    def execute(self, state: ShellState, console: Console, limit: int = -1):
        """Lista os processos ativos no momento.

        Args:
            state (ShellState): Variável que gerencia o estado interno do shell.
            console (Console): Console que irá imprimir as saídas do comando.
            limit (int, optional): A quantidade de processos que será listada.
                Se negativo, imprime todos os processos. Defaults to -1.

        Raises:
            ShellIAError: Lançada caso ocorra algum erro ao listar os processos.
        """
        table = Table(title="PROCESSOS ATIVOS", show_header=True, header_style="bold magenta")
        
        table.add_column("PID", style="cyan", width=6)
        table.add_column("Nome", style="white", min_width=20)
        table.add_column("CPU (%)", style="yellow", justify="right")
        table.add_column("Memória (%)", style="green", justify="right")

        try:
            processes = []

            for proc in psutil.process_iter(["pid", "name", "cpu_percent", "memory_percent"]):
                processes.append(proc.info)

            processes.sort(key=lambda x: x.get("memory_percent", 0.0), reverse=True)
            
            if limit <= 0 or limit > len(processes):
                limit = len(processes)

            for info in processes[:limit]:
                table.add_row(
                    str(info["pid"]),
                    info["name"][:30],
                    "{:.1f}".format(info["cpu_percent"]),
                    "{:.1f}".format(info["memory_percent"])
                )
            
            buffer = OutputBuffer()
            buffer.insert(table)
            
            buffer.print(state, console)

        except Exception:
            raise ShellIAError("falha ao listar os processos ativos")
