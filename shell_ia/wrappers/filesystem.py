import os
from datetime import datetime
from pathlib import Path
from shell_ia.core.command import BaseCommand
from shell_ia.state import ShellState


class ListItemsCommand(BaseCommand):
    """Implementa o comando 'ls'."""
    name = "list_items"

    def execute(self,
                state: ShellState,
                path: str = '.',
                show_hidden: bool = False,
                detailed: bool = False):
        """
        Lista arquivos e diretórios em um caminho específico.

        Args:
            path (str): O caminho do diretório a ser listado. O padrão é '.'.
            show_hidden (bool): Se True, mostra arquivos e pastas ocultos.
            detailed (bool): Se True, mostra uma lista detalhada (formato longo).
        """
        resolved_path = state.resolve_path(path)

        try:
            return self.list_items(Path(resolved_path), show_hidden, detailed)
        except Exception as e:
            return f"Erro ao listar '{resolved_path}': {e}"

    def list_items(self, directory_path: Path, show_hidden: bool = False, detailed: bool = False):
        if not directory_path.is_dir():
            raise ValueError("Caminho não é um diretório")

        items = []

        for name in os.listdir(directory_path):
            if not show_hidden and name.startswith("."):
                continue

            stat = os.stat(directory_path / name)

            item = {
                "name": name,
                "mode": "Diretório" if os.stat.S_ISDIR(stat.st_mode) else "Arquivo"
            }

            if detailed:
                item["size"] = f"{stat.st_size} bytes"
                item["time"] = datetime.fromtimestamp(stat.st_mtime).strftime("%d de %B de %Y às %Hh:%M")

            items.append(item)

        sizes = {
            "mode": len("Tipo"),
            "name": len("Nome"),
            "size": len("Tamanho"),
            "time": len("Data de Modificação"),
        }

        for item in items:
            for key, value in item.items():
                sizes[key] = max(sizes.get(key, 0), len(value))

        for i in range(len(items)):
            for key, value in item.items():
                items[i][key] += " "*(sizes[key] - len(items[i][key]))

        out = ["Tipo", "Nome"]

        if detailed:
            out.extend(["Tamanho", "Data de Modificação"])

        for i in range(len(out)):
            out[i] += " "*(sizes[out[i]] - len(out[i]))

        out = "\n".join(items)

        for item in items:
            for key, value in item.items():
                out += f"{value} "

            out += "\n"

        return out
