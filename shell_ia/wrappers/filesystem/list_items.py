import os
import stat
import time
from pathlib import Path
from collections import deque
from datetime import datetime
from typing import List, Dict, Tuple, Any
from concurrent.futures import ProcessPoolExecutor, as_completed
from multiprocessing import cpu_count

from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.columns import Columns

from shell_ia.core import BaseCommand
from shell_ia.state import ShellState
from shell_ia.utils import style_text, style_texts

from shell_ia.core.exceptions import (
    PathNotFoundError,
)

DIRECTORY_SIZE_CACHE = {}
DEFAULT_CACHE_VALIDATE_TIME = 100
DEFAULT_MAX_FILES = 1000
DEFAULT_MAX_DEPTH = 10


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
        
        items = self.list_items(resolved_path, detailed, show_hidden)
        console.print()

        if detailed:
            self.print_detailed_list(resolved_path, console, items)
        else:
            self.print_simple_list(resolved_path, console, items)

        console.print()
    
    def get_pretty_item(self, item: Dict[str, Any], detailed: bool) -> Dict[str, Any]:
        """Formata um item específico com uma visualização user-friendly

        Args:
            item (Dict[str, Any]): Item que será formatado
            detailed (bool): Indica se o item deve conter informações detalhadas

        Returns:
            Dict[str, Any]: Item formatado
        """
        pretty_item = {}

        # Formatar o nome do item
        if item["is_dir"]:
            pretty_item["name"] = f":file_folder: {style_text(item["name"], "bold blue")}/"
        elif item["is_symlink"]:
            pretty_item["name"] = f":link: {style_text(item["name"], "cyan")}"
        else:
            pretty_item["name"] = f":page_facing_up: {style_text(item["name"], "white")}"
        
        if detailed:
            # Formatar o tamanho do item
            size = item["size"][0]
            is_completed = item["size"][1]
            memory_suffix = ["kb", "mb", "gb", "tb", "pb"]
            memory_factor = 1024.0

            for i in range(len(memory_suffix)):
                size /= memory_factor

                if size < memory_factor or i == len(memory_suffix) - 1:
                    break
            
            pretty_item["size"] = f"{size:.1f} {memory_suffix[i]}"

            if not is_completed:
                pretty_item["size"] = "~" + pretty_item["size"]
            
            # Formatar a data de modificação do item
            pretty_item["modified_time"] = item["modified_time"].strftime("%d.%m.%Y às %H:%M")
        
        return pretty_item

    def get_pretty_items(self, items: List[Dict], detailed: bool) -> List[Dict]:
        """Gera a lista de itens com as informações formatadas e com
        uma visualização user-friendly

        Args:
            items (List[Dict]): Os itens que serão formatados
            detailed (bool): Indica se a lista deve ser detalhada

        Returns:
            List[Dict]: A lista de itens formatada
        """
        pretty_items = []

        for item in items:
            pretty_items.append(self.get_pretty_item(item, detailed))
        
        return pretty_items

    def print_simple_list(self, path: Path, console: Console, items: List[Dict]):
        """Imprime uma lista simples dos itens de um diretório específico

        Args:
            path (Path): Caminho do diretório
            console (Console): Console
            items (List[Dict]): Os itens a serem impressos
        """
        items = self.get_pretty_items(items, detailed=False)
        output = []

        for item in items:
            output.append(item["name"])
        
        console.print(Panel(
            Columns(output, equal=True),
            title=style_texts(("Conteúdo de ", "white"), (str(path), "bold green")),
            border_style="bright_black",
        ))

    def print_detailed_list(self, path: Path, console: Console, items: List[Dict]):
        """Imprime um lista detalhada dos itens de um diretório específico

        Args:
            path (Path): Caminho do diretório
            console (Console): Console
            items (List[Dict]): Os itens a serem impressos
        """
        table = Table(
            title=style_texts(("Detalhes de ", "white"), (str(path), "bold green")),
            title_style="white",
            show_header=True,
            border_style="bright_black"
        )

        table.add_column("Nome", header_style="bold white", style="white", no_wrap=True)
        table.add_column("Tamanho", header_style="bold white", style="white", justify="right")
        table.add_column("Data de Modificação", header_style="bold white", style="white")

        items = self.get_pretty_items(items, detailed=True)

        for item in items:
            table.add_row(item["name"], item["size"], item["modified_time"])

        console.print(table)

    def update_directory_size_cache(self, path: Path, size: int, is_completed: bool):
        """Atualiza a cache do caminho do diretório

        Args:
            path (Path): Caminho do diretório
            size (int): Tamanho do diretório
            is_completed (bool): Se True, o tamanho do diretório é preciso
        """
        try:
            current_mtime = path.stat().st_mtime
        except Exception:
            current_mtime = -1
        
        DIRECTORY_SIZE_CACHE[path] = {
            "size": size,
            "mtime": current_mtime,
            "timestamp": time.time(),
            "is_completed": is_completed,
        }

    def check_directory_size_cache(self, path: Path) -> bool:
        """Verifica se a cache do caminho do
        diretório existe e é válida

        Args:
            path (Path): Caminho do diretório

        Returns:
            bool: True se a cache do caminho é válida. False, caso contrário
        """
        if path not in DIRECTORY_SIZE_CACHE:
            return False

        try:
            current_mtime = path.stat().st_mtime
        except Exception:
            return False
        
        cached_data = DIRECTORY_SIZE_CACHE[path]

        mtime = cached_data["mtime"]
        timestamp = cached_data["timestamp"]
        
        if current_mtime != mtime or mtime == -1:
            return False
        
        if time.time() - timestamp > DEFAULT_CACHE_VALIDATE_TIME:
            return False
        
        return True

    def get_directory_size(self, path: Path) -> Tuple[int, bool]:
        """Calcula o tamanho do diretório dado

        Args:
            path (Path): Caminho do diretório

        Returns:
            Tuple[int, bool]: Tamanho do diretório em bytes e se o tamanho é preciso
        """
        size = 0
        paths = deque([(path, 0)])
        file_count = 0

        while paths and file_count < DEFAULT_MAX_FILES:
            path, depth = paths.pop()

            if depth >= DEFAULT_MAX_DEPTH:
                continue

            try:
                with os.scandir(path) as entries:
                    for entry in entries:
                        try:
                            if entry.is_symlink():
                                continue

                            if entry.is_file():
                                file_stat = entry.stat(follow_symlinks=False)

                                if stat.S_ISREG(file_stat.st_mode):
                                    size += file_stat.st_size
                                    file_count += 1

                                    if file_count >= DEFAULT_MAX_FILES:
                                        break

                            elif entry.is_dir(follow_symlinks=False):
                                paths.append((Path(entry.path), depth + 1))

                        except (PermissionError, OSError):
                            continue
            except (PermissionError, OSError):
                continue
        
        return size, file_count < DEFAULT_MAX_FILES

    def get_item_size(self, path: Path) -> Tuple[int, bool]:
        """Calcula, de forma otimizada, o tamanho
        do diretório/arquivo dado

        Args:
            path (Path): Caminho do diretório/arquivo

        Returns:
            int: Tamanho do diretório/arquivo e se o tamanho é preciso
        """
        if not path.is_dir():
            try:
                return path.stat().st_size, True
            except Exception:
                return 0, True
        
        if self.check_directory_size_cache(path):
            cached_data = DIRECTORY_SIZE_CACHE[path]

            return cached_data["size"], cached_data["is_completed"]
        
        subdirectories = []
        size = 0

        try:
            with os.scandir(path) as entries:
                for entry in entries:
                    try:
                        if entry.is_symlink():
                            continue

                        if entry.is_file():
                            file_stat = entry.stat(follow_symlinks=False)

                            if stat.S_ISREG(file_stat.st_mode):
                                size += file_stat.st_size

                        elif entry.is_dir(follow_symlinks=False):
                            subdirectories.append(Path(entry.path))

                    except (PermissionError, OSError):
                        continue
        except (PermissionError, OSError):
            pass

        if not subdirectories:
            return size, True
        
        max_workers = min(32, cpu_count() + 4)
        is_completed = True
        
        with ProcessPoolExecutor(max_workers=max_workers) as executor:
            future_to_path = {
                executor.submit(self.get_directory_size, subdirectory): subdirectory
                for subdirectory in subdirectories
            }

            for future in as_completed(future_to_path):
                try:
                    result = future.result()
                    size += result[0]

                    if not result[1]:
                        is_completed = False
                    
                except Exception:
                    continue

        self.update_directory_size_cache(path, size, is_completed)
        
        return size, is_completed

    def get_item_info(self, path: Path, detailed: bool) -> Dict[str, Any]:
        """Obtém as estatísticas do diretório/arquivo

        Args:
            path (Path): Caminho do diretório/arquivo
            detailed (bool): Se True, as estatísticas serão detalhadas

        Returns:
            Dict[str, Any]: Estatísticas do diretório/arquivo
        """
        info = path.stat()

        if not detailed:
            return {
                "name": path.name,
                "is_dir": path.is_dir(),
                "is_symlink": path.is_symlink(),
            }

        return {
            "name": path.name,
            "path": path,
            "size": self.get_item_size(path),
            "is_dir": path.is_dir(),
            "is_symlink": path.is_symlink(),
            "modified_time": datetime.fromtimestamp(info.st_mtime),
            "mode": info.st_mode
        }

    def list_items(self, path: Path, detailed: bool, show_hidden: bool) -> List[Dict[str, Any]]:
        """Gera uma lista com as informações dos items em um caminho específico

        Args:
            path (pathlib.Path): Caminho dado
            detailed (bool): Se True, as informações serão detalhadas
            show_hidden (bool): Se True, mostra arquivos e pastas ocultas

        Returns:
            List[Dict[str, Any]]: Lista com os items do caminho do diretório
        """
        missing_cache = []

        for key, _ in DIRECTORY_SIZE_CACHE.items():
            if not self.check_directory_size_cache(key):
                missing_cache.append(key)
        
        for key in missing_cache:
            DIRECTORY_SIZE_CACHE.pop(key, None)

        items_data = []

        if path.is_dir():
            for item in path.iterdir():
                if not show_hidden and item.name.startswith('.'):
                    continue

                try:
                    info = self.get_item_info(item, detailed)
                    items_data.append(info)
                except Exception:
                    continue
            
            if show_hidden:
                try:
                    info = self.get_item_info(path, detailed)
                    info["name"] = "."
                    items_data.append(info)
                except Exception:
                    pass

                try:
                    info = self.get_item_info(path.parent, detailed)
                    info["name"] = ".."
                    items_data.append(info)
                except Exception:
                    pass
        else:
            if show_hidden or not path.name.startswith('.'):
                try:
                    info = self.get_item_info(path, detailed)
                    items_data.append(info)
                except Exception:
                    pass

        items_data.sort(key=lambda x: (not x["is_dir"], x["name"].lower()))

        return items_data
