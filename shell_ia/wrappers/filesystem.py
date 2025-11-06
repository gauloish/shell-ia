from pathlib import Path
from typing import List, Dict, Tuple, Any

from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.columns import Columns

from shell_ia.core.command import BaseCommand
from shell_ia.state import ShellState
from shell_ia.utils.format import style_text
from ._fs_impl import list_items

from shell_ia.core.exceptions import (
    ShellIAError,
    PathNotFoundError,
)


class ListItemsCommand(BaseCommand):
    """Essa classe simula os comandos ls/dir no UNIX/Windows.
    """
    name = "ls"

    def execute(self,
                state: ShellState,
                console: Console,
                path: str = '.',
                detailed: bool = False,
                show_hidden: bool = False):
        """Lista todos os itens no diretório dado por 'path'

        Args:
            state (ShellState): Estado do shell
            console (Console): Console que irá imprimir a saída
            path (str, optional): Caminho do diretório. Defaults to '.'.
            detailed (bool, optional): Se True, então as informações dos itens serão detalhadas. Defaults to False.
            show_hidden (bool, optional): Se True, então os itens ocultos também serão listados. Defaults to False.

        Raises:
            PathNotFoundError: Lançada caso o caminho do diretório não seja encontrado
            ShellIAError: Lançada caso ocorra alguma falha inesperada na função
        """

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
        """Retorna a formatação estilizada do item

        Args:
            item (Dict[str, Any]): Item

        Returns:
            Tuple[str, str]: Formatação estilizada do item
        """
        if item["is_dir"]:
            return ":file_folder:", "bold blue"

        elif item["is_symlink"]:
            return ":link:", "cyan"

        return ":page_facing_up:", "white"

    def _get_item_size(self, item: Dict[str, Any]) -> str:
        """Retorna o tamanho do item com o sufixo de memória

        Args:
            item (Dict[str, Any]): Item

        Returns:
            str: Tamanho do item com o sufixo de memória
        """
        size = item["size"]
        suffix = ["kb", "mb", "gb", "tb", "pb"]
        scale = 1024.0

        for i in range(len(suffix)):
            size /= scale

            if size < scale or i == len(suffix) - 1:
                break
        
        return f"{size:.1f} {suffix[i]}"

    def _get_item_name(self, item: Dict[str, Any]) -> str:
        """Retorna o nome do item com formatação estilizada

        Args:
            item (Dict[str, Any]): Item cujo nome será formatado

        Returns:
            str: Nome formatado do item
        """
        icon, style = self._get_item_style(item)
        name = f"{icon} {style_text(item["name"], style)}"

        if item["is_dir"]:
            name += "/"
        
        return name

    def _print_simple_list(self, path: Path, console: Console, items: List[Dict]):
        """Imprime uma lista simples dos itens de um diretório específico

        Args:
            path (Path): Caminho do diretório
            console (Console): Console
            items (List[Dict]): Os itens a serem impressos
        """
        output = []

        for item in items:
            output.append(self._get_item_name(item))
        
        console.print(Panel(
            Columns(output, equal=True),
            title=f"Conteúdo de {style_text(str(path), "green")}",
            border_style="bold dim"
        ))

    def _print_detailed_list(self, path: Path, console: Console, items_data: List[Dict]):
        """Imprime um lista detalhada dos itens de um diretório específico

        Args:
            path (Path): Caminho do diretório
            console (Console): Console
            items_data (List[Dict]): Os itens a serem impressos
        """
        table = Table(
            title=f"Detalhes de {style_text(str(path), "green")}",
            show_header=True,
            header_style="bold white",
            border_style="dim"
        )

        table.add_column("Nome", style="bold", no_wrap=True)
        table.add_column("Tamanho", justify="right", style="white")
        table.add_column("Data de Modificação", style="white")

        for item in items_data:
            size = self._get_item_size(item)

            table.add_row(
                self._get_item_name(item),
                style_text(size, "grey"),
                style_text(f"{item["modified"]}", "grey"),
            )

        console.print(table)
