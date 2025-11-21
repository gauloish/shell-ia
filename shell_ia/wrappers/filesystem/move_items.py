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
    PathNotADirectoryError,
)


class MoveItemCommand(NotSafeCommand):
    """Implementa o comando 'mv' que move/renomeia um diretório.
    """
    name = "mv"

    def __init__(self):
        """Cria o parser para o comando 'mv'.
        """
        self.parser = CommandParser(prog=self.name)

        self.parser.add_argument("source", type=str)
        self.parser.add_argument("target", type=str)

    def execute(self, state: ShellState, console: Console, source: str, target: str):
        """Move o conteúdo de 'source' para 'target'.

        Args:
            state (ShellState): Estado do shell.
            console (Console): Console que irá imprimir as saídas do comando.
            source (str): Item a ser movido (origem).
            target (str): Item que recebera 'source' (destino).

        Raises:
            PermissionDeniedError: Lançada se o 'target' estiver fora da $HOME.
            PathNotFoundError: Lançada se 'source' não existir.
            PermissionDeniedError: Lançada se o usuário não tiver permissão para
                manipular os itens de 'source' e 'target'.
        """
        resolved_source = state.resolve_path(source)
        resolved_target = state.resolve_path(target)
        
        if not state.check_path_scope(resolved_target):
            raise PermissionDeniedError().format(style_path(resolved_target))

        if not resolved_source.exists():
            raise PathNotFoundError().format(style_path(resolved_source))

        try:
            shutil.move(resolved_source, resolved_target)

            buffer = OutputBuffer()

            if resolved_source.is_dir():
                buffer.insert(format_response(
                    message="O diretório {} foi movido para {}.".format(
                        style_path(resolved_source),
                        style_path(resolved_target)
                    )
                ))

            else:
                buffer.insert(format_response(
                    message="O arquivo {} foi movido para {}.".format(
                        style_path(resolved_source),
                        style_path(resolved_target)
                    )
                ))
            
            buffer.print(state, console)
            
        except PermissionError:
            raise PermissionDeniedError("Permissão negada ao ler {} e/ou copiar para {}").format(
                style_path(resolved_source),
                style_path(resolved_target)
            )
        
        except FileExistsError:
            raise PathNotADirectoryError("Não é possível mover o diretório {} para o arquivo {}").format(
                style_path(resolved_source),
                style_path(resolved_target)
            )

    def validate(self, validator: CommandValidator, **kwargs) -> bool:
        """Valida com o usuário os argumentos para o comando 'mv'.

        Args:
            validator (CommandValidator): Validador do comando.

        Returns:
            bool: Se True, então o usuário confirma os argumentos do comando.
                Se False, o usuário não confirma.
        """
        state: ShellState = kwargs["state"]
        console: Console = kwargs["console"]

        source: str = kwargs["source"]
        target: str = kwargs["target"]

        try:
            resolved_source = state.resolve_path(source)
        except Exception:
            resolved_source = source

        try:
            resolved_target = state.resolve_path(target)
        except Exception:
            resolved_target = target
        
        question = "Você tem certeza que deseja mover o conteúdo de {} para {}?".format(
            style_path(resolved_source),
            style_path(resolved_target)
        )

        return validator.validate(console, question)
