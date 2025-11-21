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


class CopyItemCommand(NotSafeCommand):
    """Implementa o comando 'cp' para copiar um item para um destino.
    """
    name = "cp"

    def __init__(self):
        """Cria o parser para o comando 'cp'.
        """
        self.parser = CommandParser(prog=self.name)

        self.parser.add_argument("source", type=str)
        self.parser.add_argument("target", type=str)

    def execute(self, state: ShellState, console: Console, source: str, target: str):
        """Copia o conteúdo de 'source' para 'target'.

        Args:
            state (ShellState): Estado do shell.
            console (Console): Console que irá imprimir a saída do comando.
            source (str): Item a ser copiado (origem).
            target (str): Item que receberá a cópia (destino).

        Raises:
            PermissionDeniedError: Lançada quando 'target' está fora da $HOME.
            PathNotFoundError: Lançada quando o caminho de 'source' não existe.
            PermissionDeniedError: Lançada quando o usuário não tem permissão para
                manipular os arquivos de 'source' ou 'target'.
        """
        resolved_source = state.resolve_path(source)
        resolved_target = state.resolve_path(target)
        
        if not state.check_path_scope(resolved_target):
            raise PermissionDeniedError().format(style_path(resolved_target))
        
        if not resolved_source.exists():
            raise PathNotFoundError().format(style_path(resolved_source))
        
        try:
            buffer = OutputBuffer()

            if resolved_source.is_dir():
                shutil.copytree(resolved_source, resolved_target, dirs_exist_ok=True)

                buffer.insert(format_response(
                    message="O diretório {} foi copiado para {}.".format(
                        style_path(resolved_source),
                        style_path(resolved_target)
                    )
                ))

            else:
                shutil.copy2(resolved_source, resolved_target)

                buffer.insert(format_response(
                    message="O arquivo {} foi copiado para {}.".format(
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
            raise PathNotADirectoryError("Não é possível copiar o diretório {} para o arquivo {}").format(
                style_path(resolved_source),
                style_path(resolved_target)
            )
    
    def validate(self, validator: CommandValidator, **kwargs) -> bool:
        """Valida com o usuário os argumentos para o comando 'cp'.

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
        
        question = "Você tem certeza que deseja copiar de {} para {}?".format(
            style_path(resolved_source),
            style_path(resolved_target)
        )

        return validator.validate(console, question)
