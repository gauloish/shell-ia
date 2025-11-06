from pathlib import Path
from typing import List, Dict, Tuple, Any

from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.columns import Columns

from shell_ia.core.command import BaseCommand
from shell_ia.state import ShellState
from shell_ia.utils.format import style_text
from ._fs_impl import list_items, _format_permissions

from shell_ia.core.exceptions import (
    ShellIAError,
    PathNotFoundError,
)


class ListItemsCommand(BaseCommand):
    name = "ls"

    def execute(self,
                state: ShellState,
                console: Console,
                path: str = '.',
                detailed: bool = False,
                show_hidden: bool = False):

        resolved_path = state.resolve_path(path)

        if not resolved_path.exists():
            raise PathNotFoundError(resolved_path)
        
        try:
            items = list_items(resolved_path, detailed, show_hidden)

            if detailed:
                self._print_detailed_list(resolved_path, console, items)
            else:
                self._print_simple_list(resolved_path, console, items)
    
        except Exception:
            raise ShellIAError(f"Falha inesperada ao listar os items de \"{resolved_path}\"")

    def _get_item_style(self, item: Dict[str, Any]) -> Tuple[str, str]:
        if item["is_dir"]:
            return ":file_folder:", "bold blue"

        elif item["is_symlink"]:
            return ":link:", "cyan"

        return ":page_facing_up:", "white"

    def _get_item_size(self, item: Dict[str, Any]) -> str:
        size = item["size"]
        suffix = ["kb", "mb", "gb", "tb", "pb"]
        scale = 1024.0

        for i in range(len(suffix)):
            size /= scale

            if size < scale or i == len(suffix) - 1:
                break
        
        return f"{size:.1f} {suffix[i]}"

    def _print_simple_list(self, path: Path, console: Console, items: List[Dict]):
        output = []

        for item in items:
            icon, style = self._get_item_style(item)

            output.append(f"{icon} {style_text(item["name"], style)}")
        
        console.print(Panel(
            Columns(output, equal=True),
            title=f"Conteúdo de {style_text(str(path), "green")}",
            border_style="bold dim"
        ))

    def _print_detailed_list(self, path: Path, console: Console, items_data: List[Dict]):
        table = Table(
            title=f"Detalhes de {style_text(str(path), "green")}",
            show_header=True,
            header_style="bold white",
            border_style="dim"
        )

        table.add_column("Nome", style="bold", no_wrap=True)
        table.add_column("Tamanho", justify="right", style="white")
        table.add_column("Data de Modificação", style="white")
        table.add_column("Permissões", style="dim")

        for item in items_data:
            icon, style = self._get_item_style(item)
            size = self._get_item_size(item)

            table.add_row(
                f"{icon} {style_text(item["name"], style)}",
                style_text(size, "grey"),
                style_text(f"{item["modified"]}", "grey"),
                _format_permissions(item["mode"]),
            )

        console.print(table)
