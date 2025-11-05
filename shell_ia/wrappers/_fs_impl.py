import pathlib
import datetime
from typing import List, Dict, Any


def get_item_info(path: pathlib.Path) -> Dict[str, Any]:
    """Obtém as estatísticas do diretório/arquivo

    Args:
        path (pathlib.Path): Caminho do diretório/arquivo

    Returns:
        Dict[str, Any]: Estatísticas do diretório/arquivo
    """
    stats = path.stat()
    modified_time = datetime.datetime.fromtimestamp(stats.st_mtime)

    return {
        "name": path.name,
        "path": path,
        "size": stats.st_size,
        "is_dir": path.is_dir(),
        "is_symlink": path.is_symlink(),
        "modified": modified_time.strftime("%d/%m/%Y às %H:%M:%S"),
        "mode": stats.st_mode
    }


def list_items(directory_path: pathlib.Path, show_hidden: bool) -> List[Dict[str, Any]]:
    """Gera uma lista com as informações dos items em um caminho específico

    Args:
        directory_path (pathlib.Path): Caminho dado
        show_hidden (bool): Se True, mostra arquivos e pastas ocultas

    Returns:
        List[Dict[str, Any]]: Lista com os items do caminho
    """
    items_data = []

    for item in directory_path.iterdir():
        if not show_hidden and item.name.startswith('.'):
            continue

        try:
            stats = get_item_info(item)
            items_data.append(stats)
        except OSError:
            continue

    items_data.sort(key=lambda x: (not x["is_dir"], x["name"].lower()))

    return items_data
