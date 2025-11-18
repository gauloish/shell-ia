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


class FindFilesCommand(BaseCommand):
    """Implementa o comando 'find' que busca arquivos/diretórios cujos nomes/caminhos
    correspondem a algum padrão de texto.
    """
    name = "find"

    # TODO: escrever a documentação do método
    def execute(self,
                state: ShellState,
                console: Console,
                pattern: str,
                path: str = ".",
                recursive: bool = True):
        """Imprime uma lista com os caminhos completos de arquivos/diretórios cujos
        nomes/caminhos correspondem a algum padrão de texto

        Args:
            state (ShellState): Variável que gerencia o estado interno do shell
            console (Console): Console que irá imprimir as saídas do comando
            pattern (str): Padrão de texto que será aplicado nos nomes/caminhos dos arquivos/diretórios
            path (str, optional): Caminho do diretório onde a busca será realizada. Defaults to ".".
            recursive (bool, optional): Se True, a busca é feita recursivamente em todos os
            subdiretórios. Se False, a busca é feita apenas dentro do diretório. Defaults to True.

        Raises:
            PathNotFoundError: Lançada caso o caminho dado não exista
            PathNotADirectoryError: Lançada caso o caminho dado não seja um diretório
            PermissionDeniedError: Lançada caso o usuário não tenha permissão para acessar
            os arquivos do diretório
            ShellIAError: Lançada caso ocorra algum problema na busca
        """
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

    def get_files(self, path: Path, pattern: str, recursive: bool) -> List[Path]:
        """Retorna os arquivos/diretórios cujos nomes correspondem ao padrão fornecido

        Args:
            path (Path): Caminho onde a busca será realizada
            pattern (str): Padrão de texto do nome dos arquivos/diretórios
            recursive (bool): Se True, a busca é recursiva no diretório. Caso contrário,
            a busca ocorre apenas no nível do diretório

        Returns:
            List[Path]: Lista com os arquivos/diretórios cujos nomes corresponderam
            ao padrão fornecido
        """
        files = []

        if recursive:
            files = list(path.rglob(pattern))
        else:
            files = list(path.glob(pattern))
        
        return files
    
    def style_file(self, file: Path) -> str:
        """Estiliza o nome do arquivo/diretório para destacá-lo com uma cor diferente

        Args:
            file (Path): Caminho do arquivo/diretório

        Returns:
            str: String contendo o caminho do arquivo/diretório e o nome estilizado
        """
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
