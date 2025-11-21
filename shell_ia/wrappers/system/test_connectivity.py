import platform
import subprocess

from rich.console import Console

from shell_ia.state import ShellState
from shell_ia.tools.parser import CommandParser
from shell_ia.core.command import SafeCommand
# from shell_ia.core.exceptions import


class TestConnectivityCommand(SafeCommand):
    """Implementa o comando 'ping' do POSIX.
    """
    name = "ping"

    def __init__(self):
        """Cria o parser para o comando 'ping'.
        """
        self.parser = CommandParser(prog=self.name)

        self.parser.add_argument("host", type=str)
        self.parser.add_argument("count", nargs="?", default=4, type=int)

    def execute(self, state: ShellState, console: Console, host: str, count: int = 4):
        system = platform.system()
        
        if system == "Windows":
            cmd = ["ping", "-n", str(count), host]
        else:
            cmd = ["ping", "-c", str(count), host]
        
        try:
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=5, check=False)
            
            if result.returncode == 0:
                console.print(f"[green]✅ SUCESSO:[/green] O host [cyan]{host}[/cyan] está acessível.")
            else:
                console.print(f"[bold red]❌ FALHA:[/bold red] O host [yellow]{host}[/yellow] não respondeu ou o comando falhou.")
                
            # Exibe a saída completa do ping (para detalhes)
            console.print("\n[dim]--- Saída Detalhada ---[/dim]")
            console.print(result.stdout)
            
        except subprocess.TimeoutExpired:
            console.print("[bold red]❌ TIMEOUT:[/bold red] A operação ping expirou após 5 segundos.")

        except Exception as e:
            pass
            # raise CommandError(f"Falha ao executar ping: {e}")
