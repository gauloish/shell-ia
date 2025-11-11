import os
import stat
import time
from pathlib import Path
from collections import deque
from datetime import datetime
from typing import List, Dict, Tuple, Any
from concurrent.futures import ProcessPoolExecutor, as_completed
from multiprocessing import cpu_count


DIRECTORY_SIZE_CACHE = {}
DEFAULT_CACHE_VALIDATE_TIME = 100
DEFAULT_MAX_FILES = 1000
DEFAULT_MAX_DEPTH = 10


def update_directory_size_cache(path: Path, size: int, is_completed: bool):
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
    
    if time.time() - timestamp > DEFAULT_CACHE_VALIDATE_TIME:
        return False
    
    return True


def get_directory_size(path: Path) -> Tuple[int, bool]:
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


def get_item_size(path: Path) -> Tuple[int, bool]:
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
    
    if check_directory_size_cache(path):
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
            executor.submit(get_directory_size, subdirectory): subdirectory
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

    update_directory_size_cache(path, size, is_completed)
    
    return size, is_completed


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
    missing_cache = []

    for key, _ in DIRECTORY_SIZE_CACHE.items():
        if not check_directory_size_cache(key):
            missing_cache.append(key)
    
    for key in missing_cache:
        DIRECTORY_SIZE_CACHE.pop(key, None)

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
