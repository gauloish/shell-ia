import os
import stat
from pathlib import Path
from collections import deque
from datetime import datetime
from typing import List, Dict, Any
from concurrent.futures import ProcessPoolExecutor, as_completed
from multiprocessing import cpu_count


def get_directory_size(path: Path) -> int:
    """Calcula o tamanho do diretório dado

    Args:
        path (Path): Caminho do diretório

    Returns:
        int: Tamanho do diretório em bytes
    """
    size = 0
    paths = deque([path])

    while paths:
        path = paths.pop()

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
                            paths.append(Path(entry.path))
                    except (PermissionError, OSError):
                        continue
        except (PermissionError, OSError):
            continue
    
    return size


def get_item_size(path: Path) -> int:
    """Calcula, de forma otimizada, o tamanho
    do diretório/arquivo dado

    Args:
        path (Path): Caminho do diretório/arquivo

    Returns:
        int: Tamanho do diretório/arquivo
    """
    if not path.is_dir():
        try:
            return path.stat().st_size
        except Exception:
            return 0
    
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
        return size
    
    max_workers = min(32, cpu_count() + 4)
    
    with ProcessPoolExecutor(max_workers=max_workers) as executor:
        future_to_path = {
            executor.submit(get_directory_size, subdirectory): subdirectory
            for subdirectory in subdirectories
        }

        for future in as_completed(future_to_path):
            try:
                size += future.result()
            except Exception:
                continue
    
    return size


def get_item_info(path: Path) -> Dict[str, Any]:
    """Obtém as estatísticas do diretório/arquivo

    Args:
        path (Path): Caminho do diretório/arquivo

    Returns:
        Dict[str, Any]: Estatísticas do diretório/arquivo
    """
    info = path.stat()
    modified_time = datetime.fromtimestamp(info.st_mtime)

    return {
        "name": path.name,
        "path": path,
        "size": get_item_size(path),
        "is_dir": path.is_dir(),
        "is_symlink": path.is_symlink(),
        "modified": modified_time.strftime("%d/%m/%Y às %H:%M"),
        "mode": info.st_mode
    }


def list_items(path: Path, show_hidden: bool) -> List[Dict[str, Any]]:
    """Gera uma lista com as informações dos items em um caminho específico

    Args:
        path (pathlib.Path): Caminho dado
        show_hidden (bool): Se True, mostra arquivos e pastas ocultas

    Returns:
        List[Dict[str, Any]]: Lista com os items do caminho do diretório
    """
    items_data = []

    if path.is_dir():
        for item in path.iterdir():
            if not show_hidden and item.name.startswith('.'):
                continue

            try:
                info = get_item_info(item)
                items_data.append(info)
            except Exception:
                continue
    else:
        if show_hidden or not path.name.startswith('.'):
            try:
                info = get_item_info(path)
                items_data.append(info)
            except Exception:
                pass

    items_data.sort(key=lambda x: (not x["is_dir"], x["name"].lower()))

    return items_data


# Adicionar uma função de formatação de permissões seria um bom toque
def _format_permissions(mode: int) -> str:
    # Apenas um placeholder simples, a lógica completa é complexa
    return "drwxr-xr-x" if os.path.isdir(mode) else "-rw-r--r--"
