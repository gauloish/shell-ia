import os
import shutil

from rich.console import Console

from shell_ia.core import BaseCommand
from shell_ia.state import ShellState
from shell_ia.utils import (
    style_text,
    print_response,
)
from shell_ia.core import (
    PermissionDeniedError,
    PathNotFoundError,
)


class RemoveItemCommand(BaseCommand):
    """Implementa o comando 'rm' para remover arquivos e diretórios
    """
    name = "rm"

    def execute(self, state: ShellState, console: Console, path: str):
        """Remove o item no caminho de 'path'.

        Args:
            state (ShellState): Estado do shell
            console (Console): Console que irá imprimir as saídas do comando
            path (str): Caminho do item que será removido

        Raises:
            PermissionDeniedError: Lançada caso o caminho esteja fora da $HOME
            PathNotFoundError: Lançada caso o caminho não exista
            PermissionDeniedError: Lançada caso o usuário não tenha permissão
            para excluir o item
        """
        resolved_path = state.resolve_path(path)
        
        if not state.check_path_scope(resolved_path):
            raise PermissionDeniedError().format(resolved_path)
        
        if not resolved_path.exists():
            raise PathNotFoundError().format(resolved_path)
            
        try:
            if resolved_path.is_dir():
                shutil.rmtree(resolved_path)

                print_response(
                    console,
                    message="O diretório \"{}\" foi removido.".format(style_text(str(resolved_path), "bold green"))
                )
            
            else:
                os.remove(resolved_path)

                print_response(
                    console,
                    message="O arquivo \"{}\" foi removido.".format(style_text(str(resolved_path), "bold green"))
                )
            
        except PermissionError:
            raise PermissionDeniedError().format(resolved_path)
