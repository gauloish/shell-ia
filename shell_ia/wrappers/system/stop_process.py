"""Wrapper do comando ``kill`` para encerramento controlado de processos por PID."""

import os
from typing import Any

import psutil
from rich.console import Console

from shell_ia.core.command import NotSafeCommand
from shell_ia.core.exceptions import (
    PermissionDeniedError,
    ProcessNotFoundError,
    ShellIAError,
)
from shell_ia.state import ShellState
from shell_ia.tools.buffer import OutputBuffer
from shell_ia.tools.parser import CommandParser
from shell_ia.tools.validator import CommandValidator
from shell_ia.utils.format import format_response, style_text


class StopProcessCommand(NotSafeCommand):
    """Implementa o comando ``kill`` do padrão POSIX com proteções adicionais de segurança."""

    name = "kill"
    category = "Sistema"

    def __init__(self) -> None:
        """Configura o parser de argumentos para o comando ``kill``."""
        super().__init__()
        self.parser = CommandParser(prog=self.name)
        self.parser.add_argument("pid", type=int)

    def execute(self, state: ShellState, console: Console, pid: int) -> None:
        """Envia sinal de encerramento (``SIGTERM``) ao processo identificado por ``pid``.

        Bloqueia o encerramento de PIDs críticos do sistema (``<= 1``) e do próprio
        processo do Shell-IA.

        Args:
            state (ShellState): Estado atual do shell.
            console (Console): Console Rich para impressão do resultado.
            pid (int): Identificador numérico positivo do processo alvo.

        Raises:
            PermissionDeniedError: Se ``pid`` for ``<= 1``, corresponder ao próprio shell
                ou faltar permissão do sistema operacional.
            ProcessNotFoundError: Se não existir processo ativo com o PID informado.
            ShellIAError: Se ocorrer outra falha ao encerrar o processo.
        """
        if pid <= 1:
            raise PermissionDeniedError(
                'Não é permitido encerrar processos críticos do sistema (PID "{}")'
            ).format(style_text(str(pid), "bold purple"))

        if pid == os.getpid():
            raise PermissionDeniedError(
                'Não é permitido encerrar o próprio processo do Shell-IA (PID "{}"). '
                'Use o comando "exit" para sair'
            ).format(style_text(str(pid), "bold purple"))

        try:
            process = psutil.Process(pid)
            process.terminate()

            buffer = OutputBuffer()
            buffer.insert(
                format_response(
                    message=(
                        f"Processo com PID {style_text(str(pid), 'bold cyan')} "
                        "encerrado com sucesso."
                    )
                )
            )
            buffer.print(state, console)
        except psutil.NoSuchProcess as exc:
            raise ProcessNotFoundError().format(style_text(str(pid), "bold purple")) from exc
        except (psutil.AccessDenied, PermissionError) as exc:
            raise PermissionDeniedError(
                'Permissão negada ao encerrar o processo com PID "{}"'
            ).format(style_text(str(pid), "bold purple")) from exc
        except (psutil.Error, OSError) as exc:
            raise ShellIAError('Falha ao encerrar o processo com PID "{}"').format(
                style_text(str(pid), "bold purple")
            ) from exc

    def validate(self, validator: CommandValidator, *args: Any, **kwargs: Any) -> bool:
        """Solicita confirmação explícita do usuário antes de encerrar o processo.

        Args:
            validator (CommandValidator): Validador interativo do REPL.
            *args (Any): Argumentos posicionais ignorados.
            **kwargs (Any): Deve conter ``console`` e ``pid``.

        Returns:
            bool: ``True`` se confirmado pelo usuário; ``False`` caso contrário.
        """
        console: Console = kwargs["console"]
        pid: int = kwargs["pid"]

        question = (
            f"Você tem certeza de que deseja encerrar o processo com PID "
            f"{style_text(str(pid), 'bold purple')}?"
        )
        return validator.validate(console, question)
