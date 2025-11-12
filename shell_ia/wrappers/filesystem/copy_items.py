import shutil
from rich.console import Console

from shell_ia.core import BaseCommand
from shell_ia.state import ShellState
from shell_ia.utils import (
    style_text,
    style_texts,
    print_response,
)
from shell_ia.core import (
    PermissionDeniedError,
    PathNotFoundError,
    DirectoryExistsError,
)


class CopyItemCommand(BaseCommand):
    """Implementa o comando 'cp' para copiar um item para um destino
    """
    name = "cp"

    def execute(self, state: ShellState, console: Console, source: str, target: str):
        resolved_source = state.resolve_path(source)
        resolved_target = state.resolve_path(target)
        
        if not state.check_path_scope(resolved_target):
            raise PermissionDeniedError(resolved_target)
        
        if not resolved_source.exists():
            raise PathNotFoundError(resolved_source)
        
        if resolved_source.is_file():
            if resolved_target.exists():
                shutil.copy(resolved_source, resolved_target)
            else:
                pass

        elif resolved_source.is_dir():
            shutil.copytree(resolved_source, resolved_target)
        
        print_response(
            console,
            f"O item {style_text(str(resolved_source), "bold green")} foi copiado para {style_text(str(resolved_target), "bold green")}!!!"
        )
