import re
from pathlib import Path
from typing import List

from rich.console import Console

from shell_ia.core import BaseCommand
from shell_ia.state import ShellState
from shell_ia.utils import (
    style_path,
    style_text,
    style_texts,
    print_response,
)
from shell_ia.core import (
    ShellIAError,
    PermissionDeniedError,
    PathNotFoundError,
    PathNotADirectoryError,
)

MAX_LENGTH = 80


# TODO: escrever a documentação da classe
class FindFilesCommand(BaseCommand):
    name = "find"

    # TODO: escrever a documentação do método
    def execute(self,
                state: ShellState,
                console: Console,
                pattern: str,
                path: str = ".",
                recursive: bool = True):
        resolved_path = state.resolve_path(path)

        if not resolved_path.exists():
            raise PathNotFoundError().format(style_path(resolved_path))
        
        if not resolved_path.is_dir():
            raise PathNotADirectoryError().format(style_path(resolved_path))

        try:
            files = self.get_files(resolved_path, pattern, recursive)

        except PermissionError:
            raise PermissionDeniedError().format(style_path(resolved_path))

        except OSError:
            raise ShellIAError("Não foi possível buscar pelo padrão \"{}\" em {}").format(
                pattern,
                style_path(resolved_path)
            )

        results = []

        for file_number, file in enumerate(files):
            try:
                result = "{}. {}".format(
                    style_text(str(file_number + 1), "bold white"),
                    self.style_file(file)
                )

                results.append(result)

            # TODO: tratar exceções mais específicas
            except Exception:
                continue

        console.print()

        print_response(
            console,
            title="{} {}".format(
                style_text("Arquivos/Diretórios encontrados em", "bold white"),
                style_path(resolved_path)
            ),
            message=results
        )

        console.print()

    # TODO: documentar o método
    def get_files(self, path: Path, pattern: str, recursive: bool) -> List[Path]:
        files = []

        if recursive:
            files = list(path.rglob(pattern))
        else:
            files = list(path.glob(pattern))
        
        return files
    
    # TODO: documentar o método
    def style_file(self, file: Path) -> str:
        name = file.name
        file_str = str(file)

        for match in re.finditer(name, file_str):
            continue

        start, end = match.span()

        return style_texts(
            (file_str[:start], "white"),
            (file_str[start:end], "bold purple"),
            (file_str[end:], "white")
        )
