import platform
import subprocess

from rich.console import Console

from shell_ia.state import ShellState
from shell_ia.tools.parser import CommandParser
from shell_ia.tools.buffer import OutputBuffer
from shell_ia.core.command import SafeCommand
from shell_ia.utils.format import (
    style_text,
    format_response,
)
from shell_ia.core.exceptions import (
    ShellIAError,
    TimeoutExpiredError,
)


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
        """Testa a conectividade de rede com o 'host' (ping).

        Args:
            state (ShellState): Variável que gerencia o estado interno do shell.
            console (Console): Console que irá imprimir as saídas do comando.
            host (str): Endereço de IP ou nome do host.
            count (int, optional): Número de pacotes a enviar. Defaults to 4.
        """
        system = platform.system()
        
        if system == "Windows":
            cmd = ["ping", "-n", str(count), host]
        else:
            cmd = ["ping", "-c", str(count), host]
        
        try:
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=5, check=False)
            buffer = OutputBuffer()
            
            if result.returncode == 0:
                title = "{}: {} {} {}".format(
                    style_text("SUCESSO", "bold green"),
                    style_text("O host", "white"),
                    style_text(host, "cyan"),
                    style_text("está acessível.", "white")
                )
            else:
                title = "{}: {} {} {}".format(
                    style_text("FALHA", "bold red"),
                    style_text("O host", "white"),
                    style_text(host, "cyan"),
                    style_text("não respondeu.", "white")
                )

            buffer.insert(format_response(
                title=title,
                message=result.stdout
            ))
                
            buffer.print(state, console)
            
        except subprocess.TimeoutExpired:
            raise TimeoutExpiredError().format("5 segundos")

        except Exception:
            raise ShellIAError("Falha ao testar a conectividade do host {}").format(
                style_text(host, "cyan")
            )
