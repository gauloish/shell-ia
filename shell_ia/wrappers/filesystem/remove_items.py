import os
import shutil

from rich.console import Console

from shell_ia.core import BaseCommand
from shell_ia.state import ShellState
from shell_ia.utils import style_texts
from shell_ia.core import (
    PermissionDeniedError,
    PathNotFoundError,
)


class RemoveItemCommand(BaseCommand):
    """Implementa o comando 'rm' para arquivos e diretórios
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
            raise PermissionDeniedError(path)
        
        if not resolved_path.exists():
            raise PathNotFoundError(path)
            
        try:
            if resolved_path.is_dir():
                shutil.rmtree(resolved_path)
            else:
                os.remove(resolved_path)
                
            console.print(style_texts(
                ("Item removido: ", "white"),
                (str(resolved_path), "red"),
            ))
            
        except PermissionError:
            raise PermissionDeniedError(path)
