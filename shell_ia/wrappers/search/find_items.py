import re
from pathlib import Path
from typing import List

from rich.console import Console

from shell_ia.core.command import SafeCommand
from shell_ia.tools.parser import CommandParser
from shell_ia.tools.buffer import OutputBuffer
from shell_ia.state import ShellState
from shell_ia.utils.format import (
    style_path,
    style_text,
    style_texts,
    format_response,
)
from shell_ia.core.exceptions import (
    ShellIAError,
    PermissionDeniedError,
    PathNotFoundError,
    PathNotADirectoryError,
)

MAX_LENGTH = 80


class FindItemsCommand(SafeCommand):
    """Implementa o comando 'find' que busca arquivos/diretórios cujos nomes/caminhos
    correspondem a algum padrão de texto.
    """
    name = "find"

    def __init__(self):
        """Criar o parser para o comando 'find'.
        """
        self.parser = CommandParser(prog=self.name)

        self.parser.add_argument("pattern", type=str)
        self.parser.add_argument("path", nargs="?", default=".", type=str)
        self.parser.add_argument("-r", action="store_true", dest="recursive")

    def execute(self,
                state: ShellState,
                console: Console,
                pattern: str,
                path: str = ".",
                recursive: bool = False):
        """Imprime uma lista com os caminhos completos de arquivos/diretórios cujos
        nomes/caminhos correspondem a algum padrão de texto.

        Args:
            state (ShellState): Variável que gerencia o estado interno do shell.
            console (Console): Console que irá imprimir as saídas do comando.
            pattern (str): Padrão de texto que será aplicado nos nomes/caminhos dos arquivos/diretórios.
            path (str, optional): Caminho do diretório onde a busca será realizada. Defaults to ".".
            recursive (bool, optional): Se True, a busca é feita recursivamente em todos os subdiretórios.
                Se False, a busca é feita apenas dentro do diretório. Defaults to False.

        Raises:
            PathNotFoundError: Lançada caso o caminho dado não exista.
            PathNotADirectoryError: Lançada caso o caminho dado não seja um diretório.
            PermissionDeniedError: Lançada caso o usuário não tenha permissão para acessar os arquivos do diretório.
            ShellIAError: Lançada caso ocorra algum problema na busca.
        """
        resolved_path = state.resolve_path(path)

        if not resolved_path.exists():
            raise PathNotFoundError().format(style_path(resolved_path))
        
        if not resolved_path.is_dir():
            raise PathNotADirectoryError().format(style_path(resolved_path))

        try:
            items = self.get_items(resolved_path, pattern, recursive)

        except PermissionError:
            raise PermissionDeniedError().format(style_path(resolved_path))

        except OSError:
            raise ShellIAError("Não foi possível buscar pelo padrão \"{}\" em {}").format(
                pattern,
                style_path(resolved_path)
            )

        results = []

        for item_number, item in enumerate(items):
            try:
                result = "{}. {}".format(
                    style_text(str(item_number + 1), "bold white"),
                    self.style_items(item)
                )

                results.append(result)

            # TODO: tratar exceções mais específicas
            except Exception:
                continue

        buffer = OutputBuffer()

        buffer.insert(format_response(
            title="{} {}".format(
                style_text("Arquivos/Diretórios encontrados em", "bold white"),
                style_path(resolved_path)
            ),
            message=results
        ))

        buffer.print(state, console)

    def get_items(self, path: Path, pattern: str, recursive: bool) -> List[Path]:
        """Retorna os arquivos/diretórios cujos nomes correspondem ao padrão fornecido.

        Args:
            path (Path): Caminho onde a busca será realizada.
            pattern (str): Padrão de texto do nome dos arquivos/diretórios.
            recursive (bool): Se True, a busca é recursiva no diretório. Caso contrário,
            a busca ocorre apenas no nível do diretório.

        Returns:
            List[Path]: Lista com os arquivos/diretórios cujos nomes corresponderam
            ao padrão fornecido.
        """
        items = []

        if recursive:
            items = list(path.rglob(pattern))
        else:
            items = list(path.glob(pattern))
        
        return items
    
    def style_items(self, items: Path) -> str:
        """Estiliza o nome do arquivo/diretório para destacá-lo com uma cor diferente.

        Args:
            items (Path): Caminho do arquivo/diretório.

        Returns:
            str: String contendo o caminho do arquivo/diretório e o nome estilizado.
        """
        name = items.name
        item_str = str(items)

        for match in re.finditer(name, item_str):
            continue

        start, end = match.span()

        return style_texts(
            (item_str[:start], "white"),
            (item_str[start:end], "bold purple"),
            (item_str[end:], "white")
        )
