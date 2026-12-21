"""Wrapper do comando ``find`` para busca de arquivos e diretórios por padrão glob."""

import os
from pathlib import Path

from rich.console import Console

from shell_ia.core.command import SafeCommand
from shell_ia.core.exceptions import (
    PathNotADirectoryError,
    PathNotFoundError,
    PermissionDeniedError,
    ShellIAError,
)
from shell_ia.state import ShellState
from shell_ia.tools.buffer import OutputBuffer
from shell_ia.tools.parser import CommandParser
from shell_ia.utils.format import format_response, style_path, style_text, style_texts


class FindItemsCommand(SafeCommand):
    """Implementa o comando ``find`` buscando itens por padrão glob em um diretório."""

    name = "find"
    category = "Busca"

    def __init__(self) -> None:
        """Configura o parser de argumentos para o comando ``find``."""
        super().__init__()
        self.parser = CommandParser(prog=self.name)
        self.parser.add_argument("pattern", type=str)
        self.parser.add_argument("path", nargs="?", default=".", type=str)
        self.parser.add_argument("-r", action="store_true", dest="recursive")

    def execute(
        self,
        state: ShellState,
        console: Console,
        pattern: str,
        path: str = ".",
        recursive: bool = False,
    ) -> None:
        """Lista os caminhos de arquivos e diretórios que correspondem ao padrão ``pattern``.

        Args:
            state (ShellState): Estado atual do shell.
            console (Console): Console Rich para impressão dos resultados.
            pattern (str): Padrão glob aplicado aos nomes dos itens (por exemplo, ``"*.py"``).
            path (str, optional): Diretório base onde a busca será executada. Padrão é ``"."``.
            recursive (bool, optional): Se ``True``, percorre subdiretórios recursivamente.
                Padrão é ``False``.

        Raises:
            PathNotFoundError: Se o diretório base não existir.
            PathNotADirectoryError: Se o caminho base não for um diretório.
            PermissionDeniedError: Se faltar permissão para percorrer o diretório.
            ShellIAError: Se o padrão for inválido ou ocorrer erro de E/S na busca.
        """
        resolved_path = state.resolve_path(path)

        if not resolved_path.exists():
            raise PathNotFoundError().format(style_path(resolved_path))

        if not resolved_path.is_dir():
            raise PathNotADirectoryError().format(style_path(resolved_path))

        try:
            items = self.get_items(resolved_path, pattern, recursive)
        except PermissionError as exc:
            raise PermissionDeniedError().format(style_path(resolved_path)) from exc
        except (OSError, ValueError) as exc:
            raise ShellIAError('Não foi possível buscar pelo padrão "{}" em {}').format(
                pattern,
                style_path(resolved_path),
            ) from exc

        buffer = OutputBuffer()

        if not items:
            buffer.insert(
                format_response(
                    message=(
                        "Nenhum item correspondente ao padrão "
                        f'"{style_text(pattern, "bold purple")}" '
                        f"foi encontrado em {style_path(resolved_path)}."
                    )
                )
            )
            buffer.print(state, console)
            return

        results = [
            f"{style_text(str(item_number), 'bold white')}. {self.style_item(item)}"
            for item_number, item in enumerate(items, start=1)
        ]

        buffer.insert(
            format_response(
                title=(
                    f"{style_text('Arquivos/Diretórios encontrados em', 'bold white')} "
                    f"{style_path(resolved_path)}"
                ),
                message=results,
            )
        )
        buffer.print(state, console)

    def get_items(self, path: Path, pattern: str, recursive: bool) -> list[Path]:
        """Retorna os itens sob ``path`` cujo nome corresponde ao padrão glob fornecido.

        Args:
            path (Path): Diretório raiz da busca.
            pattern (str): Padrão glob aplicado aos nomes.
            recursive (bool): Se ``True``, usa ``rglob``; caso contrário, usa ``glob``.

        Returns:
            list[Path]: Lista ordenada de caminhos encontrados.
        """
        matches = path.rglob(pattern) if recursive else path.glob(pattern)
        return sorted(matches, key=lambda item: str(item).lower())

    def style_item(self, item: Path) -> str:
        """Destaca o nome final do arquivo ou diretório sem depender de regex.

        Args:
            item (Path): Caminho completo do item encontrado.

        Returns:
            str: Caminho formatado com o componente final destacado em roxo.
        """
        parent_str = str(item.parent)
        name = item.name

        if not name:
            return style_text(str(item), "bold purple")

        prefix = parent_str if parent_str.endswith(os.sep) else f"{parent_str}{os.sep}"
        return style_texts((prefix, "white"), (name, "bold purple"))
