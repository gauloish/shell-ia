import psutil

from rich.console import Console

from shell_ia.state import ShellState
from shell_ia.tools.buffer import OutputBuffer
from shell_ia.tools.parser import CommandParser
from shell_ia.core.command import NotSafeCommand
from shell_ia.core.exceptions import (
    ShellIAError,
    ProcessNotFoundError,
    PermissionDeniedError,
)
from shell_ia.tools.validator import CommandValidator
from shell_ia.utils.format import (
    style_text,
    format_response,
)


class StopProcessCommand(NotSafeCommand):
    """Implementa o comando 'kill' do POSIX.
    """
    name = "kill"

    def __init__(self):
        """Cria o parser para o comando 'kill'.
        """
        self.parser = CommandParser(prog=self.name)

        self.parser.add_argument("pid", type=int)

    def execute(self, state: ShellState, console: Console, pid: int):
        try:
            process = psutil.Process(pid)
            process.terminate()

            buffer = OutputBuffer()

            buffer.insert(format_response(
                message="Processo com PID {} encerrado com sucesso.".format(
                    style_text(str(pid), "bold cyan")
                )
            ))
            
            buffer.print(state, console)

        except psutil.NoSuchProcess:
            raise ProcessNotFoundError().format(style_text(str(pid), "bold purple"))

        except PermissionError:
            raise PermissionDeniedError("Permissão negada ao encerrar o processo com PID \"{}\"").format(
                style_text(str(pid), "bold purple")
            )

        except Exception:
            raise ShellIAError("Falha ao encerrar o processo com PID \"{}\"").format(
                style_text(str(pid), "bold purple")
            )

    def validate(self, validator: CommandValidator, *args, **kwargs) -> bool:
        """Valida com o usuário os argumentos do comando 'write'.

        Args:
            validator (CommandValidator): Validador do comando.

        Returns:
            bool: Se True, então o usuário confirma os argumentos do comando.
                Se False, o usuário não confirma.
        """
        console: Console = kwargs["console"]
        pid: int = kwargs["pid"]
        
        question = "Você tem certeza de que deseja encerrar o processo com PID {}?".format(
            style_text(str(pid), "bold purple")
        )

        return validator.validate(console, question)
