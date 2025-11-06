import os
import stat
import time
from pathlib import Path
from collections import deque
from datetime import datetime
from typing import List, Dict, Any
from concurrent.futures import ProcessPoolExecutor, as_completed
from multiprocessing import cpu_count


DIRECTORY_SIZE_CACHE = {}
SIZE_CACHE_VALIDATE_TIME = 300


def update_directory_size_cache(path: Path, size: int):
    """Atualiza a cache do caminho do diretório

    Args:
        path (Path): Caminho do diretório
        size (int): Tamanho do diretório
    """
    try:
        current_mtime = path.stat().st_mtime
    except Exception:
        current_mtime = -1
    
    DIRECTORY_SIZE_CACHE[path] = {
        "size": size,
        "mtime": current_mtime,
        "timestamp": time.time(),
    }


def check_directory_size_cache(path: Path) -> bool:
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
    
    if time.time() - timestamp > SIZE_CACHE_VALIDATE_TIME:
        return False
    
    return True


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
                            entry_path = Path(entry.path)

                            if check_directory_size_cache(entry_path):
                                size += DIRECTORY_SIZE_CACHE[entry_path]["size"]
                            else:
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
    
    if check_directory_size_cache(path):
        return DIRECTORY_SIZE_CACHE[path]["size"]
    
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
                        entry_path = Path(entry.path)

                        if check_directory_size_cache(entry_path):
                            size += DIRECTORY_SIZE_CACHE[entry_path]["size"]
                        else:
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
                partial_size = future.result()
                size += partial_size

                update_directory_size_cache(future_to_path[future], partial_size)
                
            except Exception:
                continue

    update_directory_size_cache(path, size)
    
    return size


def get_item_info(path: Path, detailed: bool) -> Dict[str, Any]:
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


def list_items(path: Path, detailed: bool, show_hidden: bool) -> List[Dict[str, Any]]:
    """Gera uma lista com as informações dos items em um caminho específico

    Args:
        path (pathlib.Path): Caminho dado
        detailed (bool): Se True, as informações serão detalhadas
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
                info = get_item_info(item, detailed)
                items_data.append(info)
            except Exception:
                continue
        
        if show_hidden:
            try:
                info = get_item_info(path, detailed)
                info["name"] = "."
                items_data.append(info)
            except Exception:
                pass

            try:
                info = get_item_info(path.parent, detailed)
                info["name"] = ".."
                items_data.append(info)
            except Exception:
                pass
    else:
        if show_hidden or not path.name.startswith('.'):
            try:
                info = get_item_info(path, detailed)
                items_data.append(info)
            except Exception:
                pass

    items_data.sort(key=lambda x: (not x["is_dir"], x["name"].lower()))

    return items_data
