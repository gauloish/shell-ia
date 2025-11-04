# Em shell_ia/wrappers/_fs_impl.py
import os
import pathlib
import datetime
from typing import List, Dict, Any


def get_file_stats(p: pathlib.Path) -> Dict[str, Any]:
    """
    Obtém estatísticas detalhadas de um item de arquivo ou diretório.
    """
    stats = p.stat()
    
    # Formata a data de modificação
    modified_time = datetime.datetime.fromtimestamp(stats.st_mtime)
    
    return {
        'name': p.name,
        'path': p,
        'size': stats.st_size,
        'is_dir': p.is_dir(),
        'is_symlink': p.is_symlink(),
        'modified': modified_time.strftime("%b %d %H:%M"), # Ex: Nov 04 15:36
        'mode': stats.st_mode # Permissões
    }

def list_items_logic(directory_path: pathlib.Path, show_hidden: bool) -> List[Dict[str, Any]]:
    """
    Função pura que lista os itens e coleta suas estatísticas.
    Não lida com o console ou formatação.
    """
    items_data = []
    
    # 1. Itera sobre o diretório
    for item in directory_path.iterdir():
        # 2. Aplica filtro de oculto
        if not show_hidden and item.name.startswith('.'):
            continue
            
        try:
            # 3. Coleta as estatísticas de forma segura
            stats = get_file_stats(item)
            items_data.append(stats)
        except OSError:
            # Ignora itens que não podem ser lidos (ex: links quebrados sem permissão)
            continue 

    # 4. (Opcional) Ordena os itens (ex: diretórios primeiro, depois por nome)
    items_data.sort(key=lambda x: (not x['is_dir'], x['name'].lower()))

    return items_data

# Adicionar uma função de formatação de permissões seria um bom toque
def _format_permissions(mode: int) -> str:
    # Apenas um placeholder simples, a lógica completa é complexa
    return "drwxr-xr-x" if os.path.isdir(mode) else "-rw-r--r--"