"""Wrapper do comando ``ls`` para listagem simples e detalhada de arquivos e diretórios."""

import contextlib
import os
import stat
import time
from collections import deque
from concurrent.futures import ProcessPoolExecutor, as_completed
from datetime import datetime
from multiprocessing import cpu_count
from pathlib import Path
from typing import Any

from rich import box
from rich.console import Console
from rich.panel import Panel
from rich.table import Table

from shell_ia.core.command import SafeCommand
from shell_ia.core.exceptions import PathNotFoundError
from shell_ia.state import ShellState
from shell_ia.tools.buffer import OutputBuffer
from shell_ia.tools.parser import CommandParser
from shell_ia.utils.format import style_path, style_text, style_texts

DEFAULT_CACHE_TTL = 300
DEFAULT_MAX_ITEMS = 50000
DEFAULT_MAX_DEPTH = 16

directory_size_cache: dict[Path, dict[str, Any]] = {}
subdirectories_size_cache: dict[Path, dict[str, Any]] = {}


def _compute_directory_size(path: Path, max_items: int, max_depth: int) -> tuple[int, bool]:
    """Calcula iterativamente o tamanho aproximado de um diretório em bytes.

    Definida em nível de módulo para ser serializável via ``pickle`` em plataformas
    com ``spawn`` ou ``forkserver`` ao usar ``ProcessPoolExecutor``.

    Args:
        path (Path): Caminho do diretório raiz da varredura.
        max_items (int): Quantidade máxima de arquivos inspecionados antes de interromper.
        max_depth (int): Profundidade máxima de subdiretórios percorridos.

    Returns:
        tuple[int, bool]: Par ``(tamanho_em_bytes, calculo_completo)``.
    """
    size = 0
    subdirectories: deque[tuple[Path, int]] = deque([(path, 0)])
    item_count = 0

    while subdirectories and item_count < max_items:
        directory, depth = subdirectories.popleft()

        if depth >= max_depth:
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
                                if item_count >= max_items:
                                    break
                        elif entry.is_dir(follow_symlinks=False):
                            subdirectories.append((Path(entry.path), depth + 1))
                    except (PermissionError, OSError):
                        continue
        except (PermissionError, OSError):
            continue

    return size, item_count < max_items


def format_size(size_bytes: int, is_complete: bool = True) -> str:
    """Converte um tamanho em bytes para representação legível (``B``, ``KB``, ``MB``, etc.).

    Args:
        size_bytes (int): Tamanho em bytes (não negativo).
        is_complete (bool, optional): Se ``False``, prefixa o valor com ``~`` para indicar
            que o cálculo atingiu o limite de itens configurados. Padrão é ``True``.

    Returns:
        str: Tamanho formatado com unidade apropriada.
    """
    suffixes = ("B", "KB", "MB", "GB", "TB", "PB")
    factor = 1024.0
    value = float(max(0, size_bytes))
    unit_index = 0

    while value >= factor and unit_index < len(suffixes) - 1:
        value /= factor
        unit_index += 1

    formatted = f"{int(value)} B" if unit_index == 0 else f"{value:.1f} {suffixes[unit_index]}"
    return formatted if is_complete else f"~{formatted}"


class ListItemsCommand(SafeCommand):
    """Implementa o comando ``ls`` simulando listagem simples e detalhada (``-a``, ``-l``)."""

    name = "ls"
    category = "Arquivos"

    def __init__(self) -> None:
        """Configura o parser de argumentos para o comando ``ls``."""
        super().__init__()
        self.parser = CommandParser(prog=self.name)
        self.parser.add_argument("path", nargs="?", default=".", type=str)
        self.parser.add_argument("-a", action="store_true", dest="show_hidden")
        self.parser.add_argument("-l", action="store_true", dest="detailed")

    def execute(
        self,
        state: ShellState,
        console: Console,
        path: str = ".",
        detailed: bool = False,
        show_hidden: bool = False,
    ) -> None:
        """Lista os arquivos e diretórios presentes em ``path``.

        Args:
            state (ShellState): Estado atual do shell.
            console (Console): Console Rich para impressão da listagem.
            path (str, optional): Caminho do diretório ou arquivo a listar. Padrão é ``"."``.
            detailed (bool, optional): Se ``True``, exibe tabela com tamanho e data de modificação.
                Padrão é ``False``.
            show_hidden (bool, optional): Se ``True``, inclui arquivos ocultos (``.``).
                Padrão é ``False``.

        Raises:
            PathNotFoundError: Se ``path`` não existir.
        """
        resolved_path = state.resolve_path(path)

        if not resolved_path.exists() and not resolved_path.is_symlink():
            raise PathNotFoundError().format(style_path(resolved_path))

        cache_ttl = (
            state.settings.shell_ia_cache_ttl if state.settings is not None else DEFAULT_CACHE_TTL
        )
        max_items = (
            state.settings.shell_ia_max_scan_items
            if state.settings is not None
            else DEFAULT_MAX_ITEMS
        )
        max_depth = (
            state.settings.shell_ia_max_scan_depth
            if state.settings is not None
            else DEFAULT_MAX_DEPTH
        )

        items = self.list_items(
            resolved_path,
            detailed=detailed,
            show_hidden=show_hidden,
            cache_ttl=cache_ttl,
            max_items=max_items,
            max_depth=max_depth,
        )

        buffer = OutputBuffer()
        if detailed:
            buffer.insert(self.get_detailed_list(resolved_path, items))
        else:
            buffer.insert(self.get_simple_list(resolved_path, items))

        buffer.print(state, console)

    def get_pretty_item(self, item: dict[str, Any], detailed: bool) -> dict[str, Any]:
        """Formata um item de diretório para exibição amigável no terminal.

        Args:
            item (dict[str, Any]): Metadados brutos coletados do item.
            detailed (bool): Indica se tamanho e data de modificação devem ser formatados.

        Returns:
            dict[str, Any]: Dicionário com campos formatados para o Rich.
        """
        pretty_item: dict[str, Any] = {}

        if item["is_symlink"]:
            pretty_item["name"] = f":link: {style_text(item['name'], 'cyan')}"
        elif item["is_dir"]:
            pretty_item["name"] = (
                f":file_folder: {style_texts((item['name'], 'bold blue'), ('/', 'white'))}"
            )
        else:
            pretty_item["name"] = f":page_facing_up: {style_text(item['name'], 'white')}"

        if detailed:
            size_bytes, is_completed = item["size"]
            pretty_item["size"] = format_size(size_bytes, is_completed)
            pretty_item["modified_time"] = item["modified_time"].strftime("%d.%m.%Y às %H:%M")

        return pretty_item

    def get_pretty_items(self, items: list[dict[str, Any]], detailed: bool) -> list[dict[str, Any]]:
        """Formata todos os itens de uma listagem.

        Args:
            items (list[dict[str, Any]]): Lista de metadados brutos.
            detailed (bool): Indica se os detalhes extras serão formatados.

        Returns:
            list[dict[str, Any]]: Lista de dicionários formatados.
        """
        return [self.get_pretty_item(item, detailed) for item in items]

    def get_simple_list(self, path: Path, items: list[dict[str, Any]]) -> Panel:
        """Constrói um painel compacto com os nomes dos itens listados.

        Args:
            path (Path): Caminho listado.
            items (list[dict[str, Any]]): Itens coletados para exibição.

        Returns:
            Panel: Painel Rich formatado.
        """
        pretty_items = self.get_pretty_items(items, detailed=False)
        output = Table.grid(expand=False)
        output.add_column()

        if not pretty_items:
            output.add_row(style_text("(vazio)", "dim white"))
        else:
            for item in pretty_items:
                output.add_row(item["name"])

        return Panel.fit(
            output,
            title=style_texts(("Conteúdo de ", "white"), style_path(path)),
            border_style="bright_black",
            style="white",
            safe_box=True,
        )

    def get_detailed_list(self, path: Path, items: list[dict[str, Any]]) -> Table:
        """Constrói uma tabela Rich detalhada com nome, tamanho e data de modificação.

        Args:
            path (Path): Caminho listado.
            items (list[dict[str, Any]]): Itens coletados para exibição.

        Returns:
            Table: Tabela Rich pronta para renderização.
        """
        table = Table(
            title=style_texts(("Detalhes de ", "white"), style_path(path)),
            title_style="white",
            show_header=True,
            border_style="bright_black",
            box=box.ROUNDED,
        )

        table.add_column("Nome", header_style="bold white", style="white", no_wrap=True)
        table.add_column("Tamanho", header_style="bold white", style="white", justify="right")
        table.add_column("Data de Modificação", header_style="bold white", style="white")

        for item in self.get_pretty_items(items, detailed=True):
            table.add_row(item["name"], item["size"], item["modified_time"])

        return table

    def set_size_cache(
        self,
        path: Path,
        cache: dict[Path, dict[str, Any]],
        value: Any,
    ) -> None:
        """Registra um valor calculado no cache com timestamp e ``mtime`` do diretório.

        Args:
            path (Path): Caminho usado como chave no cache.
            cache (dict[Path, dict[str, Any]]): Dicionário de cache alvo.
            value (Any): Valor calculado a armazenar.
        """
        try:
            current_mtime = path.stat().st_mtime
        except OSError:
            current_mtime = -1.0

        cache[path] = {
            "value": value,
            "mtime": current_mtime,
            "timestamp": time.time(),
        }

    def check_size_cache(
        self,
        path: Path,
        cache: dict[Path, dict[str, Any]],
        cache_ttl: int = DEFAULT_CACHE_TTL,
    ) -> bool:
        """Verifica se há entrada de cache válida e não expirada para ``path``.

        Args:
            path (Path): Caminho consultado no cache.
            cache (dict[Path, dict[str, Any]]): Dicionário de cache consultado.
            cache_ttl (int, optional): Tempo de vida do cache em segundos.
                Padrão é ``DEFAULT_CACHE_TTL``.

        Returns:
            bool: ``True`` se o cache estiver válido; ``False`` caso contrário.
        """
        if path not in cache or cache_ttl <= 0:
            return False

        try:
            current_mtime = path.stat().st_mtime
        except OSError:
            return False

        cached_data = cache[path]
        mtime = cached_data["mtime"]
        timestamp = cached_data["timestamp"]

        if current_mtime != mtime or mtime == -1.0:
            return False

        return (time.time() - timestamp) <= cache_ttl

    def clear_size_cache(
        self,
        cache: dict[Path, dict[str, Any]],
        cache_ttl: int = DEFAULT_CACHE_TTL,
    ) -> None:
        """Remove entradas inválidas ou expiradas do dicionário de cache fornecido.

        Args:
            cache (dict[Path, dict[str, Any]]): Dicionário de cache a limpar.
            cache_ttl (int, optional): Tempo de vida do cache em segundos.
                Padrão é ``DEFAULT_CACHE_TTL``.
        """
        expired_paths = [
            cached_path
            for cached_path in list(cache)
            if not self.check_size_cache(cached_path, cache, cache_ttl)
        ]

        for cached_path in expired_paths:
            cache.pop(cached_path, None)

    def get_directory_size(
        self,
        path: Path,
        cache: dict[Path, dict[str, Any]],
        cache_ttl: int = DEFAULT_CACHE_TTL,
        max_items: int = DEFAULT_MAX_ITEMS,
        max_depth: int = DEFAULT_MAX_DEPTH,
    ) -> tuple[int, bool]:
        """Obtém o tamanho de um diretório usando cache ou cálculo iterativo.

        Args:
            path (Path): Caminho do diretório.
            cache (dict[Path, dict[str, Any]]): Cache utilizado para consulta e gravação.
            cache_ttl (int, optional): TTL do cache em segundos.
            max_items (int, optional): Limite máximo de arquivos inspecionados.
            max_depth (int, optional): Profundidade máxima de varredura.

        Returns:
            tuple[int, bool]: Par ``(tamanho_em_bytes, calculo_completo)``.
        """
        if self.check_size_cache(path, cache, cache_ttl):
            return cache[path]["value"]

        result = _compute_directory_size(path, max_items=max_items, max_depth=max_depth)
        self.set_size_cache(path, cache, result)
        return result

    def get_subdirectories_size(
        self,
        path: Path,
        cache_ttl: int = DEFAULT_CACHE_TTL,
        max_items: int = DEFAULT_MAX_ITEMS,
        max_depth: int = DEFAULT_MAX_DEPTH,
    ) -> dict[Path, tuple[int, bool]]:
        """Calcula o tamanho de todos os filhos imediatos de um diretório, com paralelismo.

        Args:
            path (Path): Diretório pai a inspecionar.
            cache_ttl (int, optional): TTL do cache em segundos.
            max_items (int, optional): Limite de arquivos por subdiretório.
            max_depth (int, optional): Profundidade máxima por subdiretório.

        Returns:
            dict[Path, tuple[int, bool]]: Mapa de caminho filho para ``(bytes, completo)``.
        """
        if self.check_size_cache(path, subdirectories_size_cache, cache_ttl):
            return subdirectories_size_cache[path]["value"]

        items: dict[Path, tuple[int, bool]] = {}
        subdirectories: list[Path] = []

        try:
            with os.scandir(path) as entries:
                for entry in entries:
                    try:
                        entry_path = Path(entry.path)
                        if entry.is_symlink():
                            link_stat = entry.stat(follow_symlinks=False)
                            items[entry_path] = (link_stat.st_size, True)
                            continue

                        if entry.is_file(follow_symlinks=False):
                            item_stat = entry.stat(follow_symlinks=False)
                            if stat.S_ISREG(item_stat.st_mode):
                                items[entry_path] = (item_stat.st_size, True)
                        elif entry.is_dir(follow_symlinks=False):
                            if self.check_size_cache(entry_path, directory_size_cache, cache_ttl):
                                items[entry_path] = directory_size_cache[entry_path]["value"]
                            else:
                                subdirectories.append(entry_path)
                    except (PermissionError, OSError):
                        continue
        except (PermissionError, OSError):
            pass

        # PERF: evita overhead de spawn de processos quando há zero ou apenas um subdiretório.
        if len(subdirectories) == 1:
            subdir = subdirectories[0]
            result = _compute_directory_size(subdir, max_items=max_items, max_depth=max_depth)
            items[subdir] = result
            self.set_size_cache(subdir, directory_size_cache, result)
        elif len(subdirectories) > 1:
            max_workers = min(len(subdirectories), 32, (cpu_count() or 1) + 4)
            with ProcessPoolExecutor(max_workers=max_workers) as executor:
                futures = {
                    executor.submit(
                        _compute_directory_size,
                        subdirectory,
                        max_items,
                        max_depth,
                    ): subdirectory
                    for subdirectory in subdirectories
                }

                for future in as_completed(futures):
                    subdirectory = futures[future]
                    try:
                        result = future.result()
                        items[subdirectory] = result
                        self.set_size_cache(subdirectory, directory_size_cache, result)
                    except OSError:
                        continue

        self.set_size_cache(path, subdirectories_size_cache, items)
        return items

    def get_item_info(self, path: Path, detailed: bool) -> dict[str, Any]:
        """Coleta metadados básicos ou detalhados de um item usando ``lstat()``.

        Args:
            path (Path): Caminho do arquivo, diretório ou link simbólico.
            detailed (bool): Se ``True``, inclui tamanho, ``mtime`` e modo.

        Returns:
            dict[str, Any]: Dicionário com metadados do item.
        """
        info = path.lstat()
        is_symlink = stat.S_ISLNK(info.st_mode)
        is_dir = stat.S_ISDIR(info.st_mode)

        if not detailed:
            return {
                "name": path.name,
                "path": path,
                "is_dir": is_dir,
                "is_symlink": is_symlink,
            }

        return {
            "name": path.name,
            "path": path,
            "size": (info.st_size, True),
            "is_dir": is_dir,
            "is_symlink": is_symlink,
            "modified_time": datetime.fromtimestamp(info.st_mtime),
            "mode": info.st_mode,
        }

    def list_items(
        self,
        path: Path,
        detailed: bool,
        show_hidden: bool,
        cache_ttl: int = DEFAULT_CACHE_TTL,
        max_items: int = DEFAULT_MAX_ITEMS,
        max_depth: int = DEFAULT_MAX_DEPTH,
    ) -> list[dict[str, Any]]:
        """Retorna lista ordenada dos metadados de itens contidos em ``path``.

        Args:
            path (Path): Caminho do arquivo ou diretório alvo.
            detailed (bool): Se ``True``, calcula tamanhos e datas de modificação.
            show_hidden (bool): Se ``True``, inclui ocultos e entradas especiais ``.`` e ``..``.
            cache_ttl (int, optional): TTL do cache em segundos.
            max_items (int, optional): Limite de arquivos por diretório.
            max_depth (int, optional): Profundidade máxima de varredura.

        Returns:
            list[dict[str, Any]]: Lista de itens ordenada por tipo (diretórios primeiro) e nome.
        """
        self.clear_size_cache(directory_size_cache, cache_ttl)
        self.clear_size_cache(subdirectories_size_cache, cache_ttl)

        items_data: list[dict[str, Any]] = []

        if path.is_dir():
            items_sizes: dict[Path, tuple[int, bool]] = {}
            if detailed:
                items_sizes = self.get_subdirectories_size(
                    path,
                    cache_ttl=cache_ttl,
                    max_items=max_items,
                    max_depth=max_depth,
                )

            for item in path.iterdir():
                if not show_hidden and item.name.startswith("."):
                    continue

                try:
                    info = self.get_item_info(item, detailed)
                    if detailed:
                        info["size"] = items_sizes.get(item, info["size"])
                    items_data.append(info)
                except OSError:
                    continue

            if show_hidden:
                for special_name, target in ((".", path), ("..", path.parent)):
                    try:
                        info = self.get_item_info(target, detailed)
                        info["name"] = special_name
                        if detailed:
                            info["size"] = self.get_directory_size(
                                target,
                                directory_size_cache,
                                cache_ttl=cache_ttl,
                                max_items=max_items,
                                max_depth=max_depth,
                            )
                        items_data.append(info)
                    except OSError:
                        continue
        elif show_hidden or not path.name.startswith("."):
            with contextlib.suppress(OSError):
                items_data.append(self.get_item_info(path, detailed))

        items_data.sort(key=lambda item: (not item["is_dir"], item["name"].lower()))
        return items_data
