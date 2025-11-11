import os
import shutil
from rich.console import Console
# from pathlib import Path
from shell_ia.core.command import BaseCommand
from shell_ia.state import ShellState
from shell_ia.core.exceptions import (
    PermissionDeniedError,
    PathNotFoundError,
)


class RemoveItemCommand(BaseCommand):
    name = "rm"

    def execute(self, state: ShellState, console: Console, path: str):
        resolved_path = state.resolve_path(path)
        
        # state.check_scope_for_write(resolved_path)
        
        if not resolved_path.exists():
            raise PathNotFoundError(path)
            
        try:
            if resolved_path.is_dir():
                shutil.rmtree(resolved_path)
            else:
                os.remove(resolved_path)
                
            console.print(f"[green]Removido:[/green] {resolved_path.name}")
            
        except PermissionError:
            raise PermissionDeniedError(path)
