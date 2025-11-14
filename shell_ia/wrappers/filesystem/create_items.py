from rich.console import Console

from shell_ia.core import BaseCommand
from shell_ia.state import ShellState
from shell_ia.utils import (
    style_text,
    print_response,
)
from shell_ia.core import (
    PermissionDeniedError,
    DirectoryExistsError,
)


class CreateFileCommand(BaseCommand):
    """Implementa o comando 'touch' para criar arquivos
    """
    name = "touch"

    def execute(self, state: ShellState, console: Console, path: str):
        """Cria um novo arquivo no caminho dado por 'path'

        Args:
            state (ShellState): Estado do shell
            console (Console): Console que irá imprimir a saída do comando
            path (str): Caminho cujo novo arquivo será criado

        Raises:
            PermissionDeniedError: Lançada se o arquivo estiver fora da $HOME
            PermissionDeniedError: Lançada se o usuário não tiver permissão para criar o arquivo
            para criar o arquivo no caminho especificado
        """
        resolved_path = state.resolve_path(path)
        
        if not state.check_path_scope(resolved_path):
            raise PermissionDeniedError().format(resolved_path)
        
        try:
            resolved_path.touch()

            print_response(
                console,
                f"O arquivo {style_text(str(resolved_path), "bold green")} foi criado."
            )

        except PermissionError:
            raise PermissionDeniedError("Permissão negada ao criar o arquivo \"{}\"").format(resolved_path)


class CreateDirectoryCommand(BaseCommand):
    """Implementa o comando 'mkdir' para criar diretórios
    """
    name = "mkdir"

    def execute(self, state: ShellState, console: Console, path: str):
        """Cria um novo arquivo no caminho dado por 'path'

        Args:
            state (ShellState): Estado do shell
            console (Console): Console que irá imprimir a saída do comando
            path (str): Caminho cujo novo arquivo será criado

        Raises:
            PermissionDeniedError: Lançada se o arquivo estiver fora da $HOME
            PermissionDeniedError: Lançada se o usuário não tiver permissão
            para criar o arquivo no caminho especificado
        """
        resolved_path = state.resolve_path(path)
        
        if not state.check_path_scope(resolved_path):
            raise PermissionDeniedError().format(resolved_path)
        
        try:
            resolved_path.mkdir(parents=False, exist_ok=False)

            print_response(
                console,
                f"O diretório {style_text(str(resolved_path), "bold green")} foi criado."
            )

        except FileExistsError:
            raise DirectoryExistsError().format(resolved_path)
        
        except PermissionError:
            raise PermissionDeniedError("Permissão negada ao criar o diretório \"{}\"").format(resolved_path)
