import os
import stat
import time
from pathlib import Path
from collections import deque
from datetime import datetime
from typing import List, Dict, Tuple, Any, Union
from concurrent.futures import ProcessPoolExecutor, as_completed
from multiprocessing.managers import DictProxy
from multiprocessing import Manager, cpu_count

from rich import box
from rich.console import Console
from rich.table import Table
from rich.panel import Panel

from shell_ia.core.command import SafeCommand
from shell_ia.tools.parser import CommandParser
from shell_ia.tools.buffer import OutputBuffer
from shell_ia.state import ShellState
from shell_ia.utils.format import (
    style_text,
    style_path,
    style_texts
)

from shell_ia.core.exceptions import (
    PathNotFoundError,
)

DEFAULT_CACHE_TTL = 300
DEFAULT_MAX_ITEMS = 50000
DEFAULT_MAX_DEPTH = 16

directory_size_cache = {}
subdirectories_size_cache = {}


class ListItemsCommand(SafeCommand):
    """Essa classe simula os comandos ls/dir no UNIX/Windows.
    """
    name = "ls"

    def __init__(self):
        """Cria o parser para o comando 'ls'.
        """
        self.parser = CommandParser(prog=self.name)

        self.parser.add_argument("path", nargs="?", default=".", type=str)
        self.parser.add_argument("-a", action="store_true", dest="show_hidden")
        self.parser.add_argument("-l", action="store_true", dest="detailed")

    def execute(self,
                state: ShellState,
                console: Console,
                path: str = ".",
                detailed: bool = False,
                show_hidden: bool = False):
        """Lista todos os itens no diretório dado por 'path'.

        Args:
            state (ShellState): Estado do shell.
            console (Console): Console que irá imprimir a saída.
            path (str, optional): Caminho do diretório. Defaults to '.'.
            detailed (bool, optional): Se True, então as informações dos itens serão detalhadas. Defaults to False.
            show_hidden (bool, optional): Se True, então os itens ocultos também serão listados. Defaults to False.
            
        Raises:
            PathNotFoundError: Lançada caso o caminho do diretório não seja encontrado.
        """
        resolved_path = state.resolve_path(path)

        if not resolved_path.exists():
            raise PathNotFoundError().format(style_path(resolved_path))
        
        items = self.list_items(resolved_path, detailed, show_hidden)

        buffer = OutputBuffer()

        if detailed:
            buffer.insert(self.get_detailed_list(resolved_path, items))
        else:
            buffer.insert(self.get_simple_list(resolved_path, items))

        buffer.print(state, console)
    
    def get_pretty_item(self, item: Dict[str, Any], detailed: bool) -> Dict[str, Any]:
        """Formata um item específico com uma visualização user-friendly.

        Args:
            item (Dict[str, Any]): Item que será formatado.
            detailed (bool): Indica se o item deve conter informações detalhadas.

        Returns:
            Dict[str, Any]: Item formatado.
        """
        pretty_item = {}

        # Formatar o nome do item
        if item["is_dir"]:
            pretty_item["name"] = ":file_folder: {}".format(style_texts((item["name"], "bold blue"), ("/", "white")))
        elif item["is_symlink"]:
            pretty_item["name"] = ":link: {}".format(style_text(item["name"], "cyan"))
        else:
            pretty_item["name"] = ":page_facing_up: {}".format(style_text(item["name"], "white"))
        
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
        uma visualização user-friendly.

        Args:
            items (List[Dict]): Os itens que serão formatados.
            detailed (bool): Indica se a lista deve ser detalhada.

        Returns:
            List[Dict]: A lista de itens formatada.
        """
        pretty_items = []

        for item in items:
            pretty_items.append(self.get_pretty_item(item, detailed))
        
        return pretty_items

    def get_simple_list(self, path: Path, items: List[Dict]) -> Panel:
        """Gera uma lista simples dos itens de um diretório específico.

        Args:
            path (Path): Caminho do diretório.
            items (List[Dict]): Os itens a serem listados.
        """
        items = self.get_pretty_items(items, detailed=False)
        output = Table.grid(expand=False)
        output.add_column()

        for item in items:
            output.add_row(item["name"])

        panel = Panel.fit(
            output,
            title=style_texts(("Conteúdo de ", "white"), style_path(path)),
            border_style="bright_black",
            style="white",
            safe_box=True,
        )

        return panel

    def get_detailed_list(self, path: Path, items: List[Dict]) -> Table:
        """Gera uma lista detalhada dos itens de um diretório específico.

        Args:
            path (Path): Caminho do diretório.
            items (List[Dict]): Os itens a serem listados.
        """
        table = Table(
            title=style_texts(("Detalhes de ", "white"), style_path(path)),
            title_style="white",
            show_header=True,
            border_style="bright_black",
            box=box.ROUNDED
        )

        table.add_column("Nome", header_style="bold white", style="white", no_wrap=True)
        table.add_column("Tamanho", header_style="bold white", style="white", justify="right")
        table.add_column("Data de Modificação", header_style="bold white", style="white")

        items = self.get_pretty_items(items, detailed=True)

        for item in items:
            table.add_row(item["name"], item["size"], item["modified_time"])

        return table

    def set_size_cache(self, path: Path, cache: Union[Dict[Path, Any], DictProxy[Path, Any]], value: Any):
        """Atualiza o cache do caminho.

        Args:
            path (Path): Caminho cujo cache será atualizado.
            cache (Union[Dict[Path, Any], DictProxy[Path, Any]]): Cache.
            value (Any): Novo valor associado ao caminho.
        """
        try:
            current_mtime = path.stat().st_mtime
        except Exception:
            current_mtime = -1
        
        cache[path] = {
            "value": value,
            "mtime": current_mtime,
            "timestamp": time.time(),
        }

    def check_size_cache(self, path: Path, cache: Union[Dict[Path, Any], DictProxy[Path, Any]]) -> bool:
        """Verifica se a cache existe, é válida e se não expirou.

        Args:
            path (Path): Caminho cuja cache será verificada.
            cache (Union[Dict[Path, Any], DictProxy[Path, Any]]): Cache.

        Returns:
            bool: True, se a cache está ok. False, caso contrário.
        """
        if path not in cache:
            return False

        try:
            current_mtime = path.stat().st_mtime
        except Exception:
            return False
        
        cached_data = cache[path]

        mtime = cached_data["mtime"]
        timestamp = cached_data["timestamp"]
        
        if current_mtime != mtime or mtime == -1:
            return False
        
        if time.time() - timestamp > DEFAULT_CACHE_TTL:
            return False
        
        return True

    def clear_size_cache(self, cache: Union[Dict[Path, Any], DictProxy[Path, Any]]):
        """Limpa os valores de cache inválidos e expirados.

        Args:
            cache (Union[Dict[Path, Any], DictProxy[Path, Any]]): Cache que será limpa.
        """
        missing_cache = []

        for path, _ in cache.items():
            if not self.check_size_cache(path, cache):
                missing_cache.append(path)
        
        for path in missing_cache:
            cache.pop(path, None)

    def get_directory_size(self, path: Path, cache: Union[Dict[Path, Any], DictProxy[Path, Any]]) -> Tuple[int, bool]:
        """Calcula o tamanho, em bytes, do diretório.

        Args:
            path (Path): Caminho do diretório.
            cache (Union[Dict[Path, Any], DictProxy[Path, Any]]): Cache para otimização.

        Returns:
            Tuple[int, bool]: O tamanho do diretório e se o cálculo é exato.
        """
        if self.check_size_cache(path, cache):
            return cache[path]["value"]

        size = 0
        subdirectories = deque([(path, 0)])
        directory = path
        item_count = 0

        while subdirectories and item_count < DEFAULT_MAX_ITEMS:
            directory, depth = subdirectories.popleft()

            if depth >= DEFAULT_MAX_DEPTH:
                continue

            try:
                with os.scandir(directory) as entries:
                    for entry in entries:
                        try:
                            if entry.is_symlink():
                                continue

                            if entry.is_file(follow_symlinks=False):
                                entry_stat = entry.stat(follow_symlinks=False)

                                if stat.S_ISREG(entry_stat.st_mode):
                                    size += entry_stat.st_size
                                    item_count += 1

                                    if item_count >= DEFAULT_MAX_ITEMS:
                                        break

                            elif entry.is_dir(follow_symlinks=False):
                                subdirectories.append((Path(entry.path), depth + 1))

                        except (PermissionError, OSError):
                            continue
            except (PermissionError, OSError):
                continue
        
        is_correct = item_count < DEFAULT_MAX_ITEMS
        self.set_size_cache(path, cache, (size, is_correct))

        return size, is_correct

    def get_subdirectories_size(self, path: Path) -> Dict[Path, List]:
        """Calcula o tamanho dos subdiretórios de um dado diretório.

        Args:
            path (Path): Diretório pai.

        Returns:
            Dict[Path, List]: Lista com os tamanhos dos subdiretórios.
        """
        if self.check_size_cache(path, subdirectories_size_cache):
            return subdirectories_size_cache[path]["value"]

        global directory_size_cache

        items = {}
        subdirectories = []

        try:
            with os.scandir(path) as entries:
                for entry in entries:
                    try:
                        if entry.is_symlink():
                            continue

                        if entry.is_file(follow_symlinks=False):
                            item_stat = entry.stat(follow_symlinks=False)

                            if stat.S_ISREG(item_stat.st_mode):
                                items[Path(entry.path)] = (item_stat.st_size, True)

                        elif entry.is_dir(follow_symlinks=False):
                            entry_path = Path(entry.path)

                            if self.check_size_cache(entry_path, directory_size_cache):
                                items[entry_path] = directory_size_cache[entry_path]["value"]
                            else:
                                subdirectories.append(Path(entry.path))

                    except (PermissionError, OSError):
                        continue
        except (PermissionError, OSError):
            pass
        
        max_workers = min(32, cpu_count() + 4)

        with Manager() as manager:
            cache = manager.dict()

            with ProcessPoolExecutor(max_workers=max_workers) as executor:
                futures = {
                    executor.submit(self.get_directory_size, subdirectory, cache): subdirectory
                    for subdirectory in subdirectories
                }

                for future in as_completed(futures):
                    try:
                        subdirectory = futures[future]
                        items[subdirectory] = future.result()
                    
                    except Exception:
                        continue
            
            directory_size_cache = dict(cache)

        self.set_size_cache(path, subdirectories_size_cache, items)

        return items

    def get_item_info(self, path: Path, detailed: bool) -> Dict[str, Any]:
        """Obtém as estatísticas do diretório/arquivo.

        Args:
            path (Path): Caminho do diretório/arquivo.
            detailed (bool): Se True, as estatísticas serão detalhadas.

        Returns:
            Dict[str, Any]: Estatísticas do diretório/arquivo.
        """
        info = path.stat()

        if not detailed:
            return {
                "name": path.name,
                "path": path,
                "is_dir": path.is_dir(),
                "is_symlink": path.is_symlink(),
            }

        return {
            "name": path.name,
            "path": path,
            "size": (0, True),
            "is_dir": path.is_dir(),
            "is_symlink": path.is_symlink(),
            "modified_time": datetime.fromtimestamp(info.st_mtime),
            "mode": info.st_mode
        }

    def list_items(self, path: Path, detailed: bool, show_hidden: bool) -> List[Dict[str, Any]]:
        """Gera uma lista com as informações dos items em um caminho específico.

        Args:
            path (pathlib.Path): Caminho dado.
            detailed (bool): Se True, as informações serão detalhadas.
            show_hidden (bool): Se True, mostra arquivos e pastas ocultas.

        Returns:
            List[Dict[str, Any]]: Lista com os items do caminho do diretório.
        """
        self.clear_size_cache(directory_size_cache)
        self.clear_size_cache(subdirectories_size_cache)

        items_data = []

        if path.is_dir():
            if detailed:
                items_sizes = self.get_subdirectories_size(path)

            for item in path.iterdir():
                if not show_hidden and item.name.startswith('.'):
                    continue

                try:
                    info = self.get_item_info(item, detailed)

                    if detailed:
                        info["size"] = items_sizes.get(item, info["size"])

                    items_data.append(info)
                except Exception:
                    continue
            
            if show_hidden:
                try:
                    info = self.get_item_info(path, detailed)
                    info["name"] = "."
                    info["size"] = self.get_directory_size(path, directory_size_cache)
                    items_data.append(info)
                except Exception:
                    pass

                try:
                    info = self.get_item_info(path.parent, detailed)
                    info["name"] = ".."
                    info["size"] = self.get_directory_size(path.parent, directory_size_cache)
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
