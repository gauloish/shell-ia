import os
import shutil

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
    PathNotFoundError,
)


class RemoveItemCommand(NotSafeCommand):
    """Implementa o comando 'rm' para remover arquivos e diretórios.
    """
    name = "rm"

    def __init__(self):
        """Cria o parser para o comando 'rm'.
        """
        self.parser = CommandParser(prog=self.name)

        self.parser.add_argument("path", type=str)

    def execute(self, state: ShellState, console: Console, path: str):
        """Remove o item no caminho de 'path'.

        Args:
            state (ShellState): Estado do shell.
            console (Console): Console que irá imprimir as saídas do comando.
            path (str): Caminho do item que será removido.

        Raises:
            PermissionDeniedError: Lançada caso o caminho esteja fora da $HOME.
            PathNotFoundError: Lançada caso o caminho não exista.
            PermissionDeniedError: Lançada caso o usuário não tenha permissão para excluir o item.
        """
        resolved_path = state.resolve_path(path)
        
        if not state.check_path_scope(resolved_path):
            raise PermissionDeniedError().format(style_path(resolved_path))
        
        if not resolved_path.exists():
            raise PathNotFoundError().format(style_path(resolved_path))
            
        try:
            buffer = OutputBuffer()

            if resolved_path.is_dir():
                shutil.rmtree(resolved_path)

                buffer.insert(format_response(
                    message="O diretório {} foi removido.".format(style_path(resolved_path))
                ))
            
            else:
                os.remove(resolved_path)

                buffer.insert(format_response(
                    message="O arquivo {} foi removido.".format(style_path(resolved_path))
                ))
            
            buffer.print(state, console)
            
        except PermissionError:
            raise PermissionDeniedError().format(style_path(resolved_path))

    def validate(self, validator: CommandValidator, **kwargs) -> bool:
        """Valida com o usuário os argumentos para o comando 'rm'.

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

        question = "Você tem certeza que deseja remover {}?".format(
            style_path(resolved_path),
        )

        return validator.validate(console, question)
