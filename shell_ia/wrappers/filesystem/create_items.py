from rich.console import Console

from shell_ia.core.command import NotSafeCommand
from shell_ia.tools.parser import CommandParser
from shell_ia.tools.validator import CommandValidator
from shell_ia.tools.buffer import OutputBuffer
from shell_ia.state import ShellState
from shell_ia.utils.format import (
    style_path,
    format_response,
)
from shell_ia.core.exceptions import (
    PermissionDeniedError,
    DirectoryExistsError,
)


class CreateFileCommand(NotSafeCommand):
    """Implementa o comando 'touch' para criar arquivos.
    """
    name = "touch"

    def __init__(self):
        """Cria o parser para o comando 'touch'.
        """
        self.parser = CommandParser(prog=self.name)

        self.parser.add_argument("path", type=str)

    def execute(self, state: ShellState, console: Console, path: str):
        """Cria um novo arquivo dado pelo caminho 'path'.

        Args:
            state (ShellState): Estado do shell.
            console (Console): Console que irá imprimir a saída do comando.
            path (str): Caminho cujo novo arquivo será criado.

        Raises:
            PermissionDeniedError: Lançada se o arquivo estiver fora da $HOME.
            PermissionDeniedError: Lançada se o usuário não tiver permissão para
                criar o arquivo no caminho especificado.
        """
        resolved_path = state.resolve_path(path)
        
        if not state.check_path_scope(resolved_path):
            raise PermissionDeniedError().format(style_path(resolved_path))
        
        try:
            buffer = OutputBuffer()

            if resolved_path.exists():
                resolved_path.touch(exist_ok=True)

                buffer.insert(format_response(
                    message="O arquivo {} já existe e foi atualizado.".format(style_path(resolved_path))
                ))
                
            else:
                resolved_path.touch(exist_ok=True)

                buffer.insert(format_response(
                    message="O arquivo {} foi criado.".format(style_path(resolved_path))
                ))
            
            buffer.print(state, console)

        except PermissionError:
            raise PermissionDeniedError("Permissão negada ao criar o arquivo {}").format(style_path(resolved_path))
        
    def validate(self, validator: CommandValidator, **kwargs) -> bool:
        """Valida com o usuário os argumentos para o comando 'touch'.

        Args:
            validator (CommandValidator): Validador do comando.

        Returns:
            bool: Se True, então o usuário confirma os argumentos do comando.
                Se False, o usuário não confirma.
        """
        state: ShellState = kwargs["state"]
        console: Console = kwargs["console"]

        path: str = kwargs["path"]

        try:
            resolved_path = state.resolve_path(path)
        except Exception:
            resolved_path = path

        question = "Você tem certeza que deseja criar o arquivo {}?".format(
            resolved_path,
        )

        return validator.validate(console, question)


class CreateDirectoryCommand(NotSafeCommand):
    """Implementa o comando 'mkdir' para criar diretórios.
    """
    name = "mkdir"

    def __init__(self):
        """Cria o parser para o comando 'mkdir'.
        """
        self.parser = CommandParser(prog=self.name)

        self.parser.add_argument("path", type=str)

    def execute(self, state: ShellState, console: Console, path: str):
        """Cria um novo diretório dado pelo caminho 'path'.

        Args:
            state (ShellState): Estado do shell.
            console (Console): Console que irá imprimir a saída do comando.
            path (str): Caminho cujo novo arquivo será criado.

        Raises:
            PermissionDeniedError: Lançada se o arquivo estiver fora da $HOME.
            PermissionDeniedError: Lançada se o usuário não tiver permissão para criar o arquivo no caminho especificado.
        """
        resolved_path = state.resolve_path(path)
        
        if not state.check_path_scope(resolved_path):
            raise PermissionDeniedError().format(style_path(resolved_path))
        
        try:
            resolved_path.mkdir(parents=True, exist_ok=False)

            buffer = OutputBuffer()

            buffer.insert(format_response(
                message="O diretório {} foi criado.".format(style_path(resolved_path))
            ))

            buffer.print(state, console)

        except FileExistsError:
            raise DirectoryExistsError().format(style_path(resolved_path))
        
        except PermissionError:
            raise PermissionDeniedError("Permissão negada ao criar o diretório {}").format(style_path(resolved_path))

    def validate(self, validator: CommandValidator, **kwargs) -> bool:
        """Valida com o usuário os argumentos para o comando 'mkdir'.

        Args:
            validator (CommandValidator): Validador do comando.

        Returns:
            bool: Se True, então o usuário confirma os argumentos do comando.
                Se False, o usuário não confirma.
        """
        state: ShellState = kwargs["state"]
        console: Console = kwargs["console"]

        path: str = kwargs["path"]

        try:
            resolved_path = state.resolve_path(path)
        except Exception:
            resolved_path = path

        question = "Você tem certeza que deseja criar o diretório {}?".format(
            style_path(resolved_path),
        )

        return validator.validate(console, question)
