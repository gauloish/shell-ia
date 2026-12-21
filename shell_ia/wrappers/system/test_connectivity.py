"""Wrapper do comando ``ping`` para verificação segura de conectividade de rede."""

import platform
import subprocess

from rich.console import Console

from shell_ia.core.command import SafeCommand
from shell_ia.core.exceptions import (
    HostWithoutResponseError,
    ShellIAError,
    TimeoutExpiredError,
)
from shell_ia.state import ShellState
from shell_ia.tools.buffer import OutputBuffer
from shell_ia.tools.parser import CommandParser
from shell_ia.utils.format import format_response, style_text

DEFAULT_TIMEOUT = 30


class TestConnectivityCommand(SafeCommand):
    """Implementa o comando ``ping`` utilizando lista de argumentos (``shell=False``)."""

    __test__ = False
    name = "ping"
    category = "Sistema"

    def __init__(self) -> None:
        """Configura o parser de argumentos para o comando ``ping``."""
        super().__init__()
        self.parser = CommandParser(prog=self.name)
        self.parser.add_argument("host", type=str)
        self.parser.add_argument("count", nargs="?", default=4, type=int)

    def execute(
        self,
        state: ShellState,
        console: Console,
        host: str,
        count: int = 4,
    ) -> None:
        """Testa a conectividade de rede com ``host`` enviando ``count`` pacotes ICMP.

        Args:
            state (ShellState): Estado atual do shell.
            console (Console): Console Rich para impressão do resultado.
            host (str): Endereço IP ou hostname de destino (não pode iniciar com ``-``).
            count (int, optional): Quantidade positiva de pacotes a enviar. Padrão é ``4``.

        Raises:
            ShellIAError: Se ``host`` ou ``count`` forem inválidos ou ocorrer erro de execução.
            TimeoutExpiredError: Se o comando exceder o tempo limite configurado.
            HostWithoutResponseError: Se o host não responder aos pacotes enviados.
        """
        cleaned_host = host.strip()
        if not cleaned_host or cleaned_host.startswith("-"):
            raise ShellIAError(f'Host inválido para teste de conectividade: "{host}"')

        if count < 1:
            raise ShellIAError("A quantidade de pacotes do ping deve ser maior ou igual a 1")

        timeout = (
            state.settings.shell_ia_ping_timeout if state.settings is not None else DEFAULT_TIMEOUT
        )

        system = platform.system()
        if system == "Windows":
            cmd = ["ping", "-n", str(count), cleaned_host]
        else:
            cmd = ["ping", "-c", str(count), "--", cleaned_host]

        try:
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=timeout,
                check=False,
            )

            if result.returncode != 0:
                raise HostWithoutResponseError().format(style_text(cleaned_host, "cyan"))

            buffer = OutputBuffer()
            buffer.insert(
                format_response(
                    title=(
                        f"{style_text('SUCESSO', 'bold green')}: "
                        f"{style_text('O host', 'white')} "
                        f'"{style_text(cleaned_host, "cyan")}" '
                        f"{style_text('está acessível.', 'white')}"
                    ),
                    message=result.stdout.strip(),
                )
            )
            buffer.print(state, console)
        except subprocess.TimeoutExpired as exc:
            raise TimeoutExpiredError().format(f"{timeout} segundos") from exc
        except HostWithoutResponseError:
            raise
        except OSError as exc:
            raise ShellIAError("Falha ao testar a conectividade do host {}").format(
                style_text(cleaned_host, "cyan")
            ) from exc
