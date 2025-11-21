import re
import unicodedata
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
)

MAX_LENGTH = 80


class FindTextCommand(SafeCommand):
    """Implementa o comando 'grep', buscando um padrão de texto nos arquivos de um caminho específico.
    """
    name = "grep"

    def __init__(self):
        """Criar o parser para o comando 'grep'.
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
        """Busca por um padrão de texto nos arquivos dentro de um caminho específico.
        Se o caminho for um arquivo, então a busca é feita no arquivo. Se for um diretório,
        então a busca é feita nos arquivos do diretório.

        Args:
            state (ShellState): Variável que gerencia o estado do shell.
            console (Console): Console que irá imprimir as saídas da função.
            pattern (str): Padrão de texto.
            path (str, optional): Caminho que será analisado. Defaults to ".".
            recursive (bool, optional): Se True, a busca é recursiva. Se False, a busca
                ocorre apenas nos arquivos do caminho. Defaults to False.

        Raises:
            PathNotFoundError: Lançada caso o caminho não exista.
            PermissionDeniedError: Lançada quando o usuário não tem permissão para acessar o caminho.
            ShellIAError: Lançada caso algum erro aconteça ao listar os arquivos no caminho.
        """
        resolved_path = state.resolve_path(path)

        if not resolved_path.exists():
            raise PathNotFoundError().format(style_path(resolved_path))

        try:
            files = self.get_files(resolved_path, recursive)

        except PermissionError:
            raise PermissionDeniedError().format(style_path(resolved_path))

        except OSError:
            raise ShellIAError("Não foi possível buscar pelo padrão \"{}\" em {}").format(
                pattern,
                style_path(resolved_path)
            )

        found_matches = False
        regex = re.compile(pattern)

        buffer = OutputBuffer()

        for file in files:
            results = []

            try:
                content = file.read_text(encoding="utf-8", errors="ignore")
            except Exception:
                continue
                
            for line_number, line in enumerate(content.splitlines()):
                line = self.clean_line(line)
                match = regex.search(line)

                if match:
                    result = "{}. {}".format(
                        style_text(str(line_number + 1), "bold white"),
                        self.highlight_match(line, match)
                    )

                    results.append(result)
                
            if len(results) != 0:
                found_matches = True

                buffer.insert(format_response(
                    title="{} {}".format(
                        style_text("Correspondências em", "bold white"),
                        style_path(file)
                    ),
                    message=results
                ))

        if not found_matches:
            buffer.insert(format_response(
                message="O padrão \"{}\" não foi encontrado em {}".format(
                    style_text(pattern, "bold purple"),
                    style_path(resolved_path)
                )
            ))

        buffer.print(state, console)
    
    def clean_line(self, line: str) -> str:
        """Limpa a a linha de qualquer caractere de controle e possíveis
        quebras de linha invisíveis.

        Args:
            line (str): Linha que será limpa.

        Returns:
            str: Linha limpa.
        """
        line = unicodedata.normalize("NFC", line)
        line = "".join(c for c in line if c.isprintable() or c in "\n\t")
        line = re.sub(r"[\x00-\x08\x0B-\x0C\x0E-\x1F\x7F]", "", line)
        line = line.replace(r"\r", "")

        return line

    def get_files(self, path: Path, recursive: bool) -> List[Path]:
        """Gera uma lista com os arquivos em um caminho dado.

        Args:
            path (Path): Caminho onde os arquivos serão buscados.
            recursive (bool): Se True, faz a busca recursiva. Caso contrário,
            faz a busca no caminho.

        Returns:
            List[Path]: Lista com os arquivos do caminho.
        """
        files = []

        if path.is_file():
            files = [path]
        elif path.is_dir():
            if recursive:
                files = list(path.rglob("*"))
            else:
                files = list(path.iterdir())
        
        files = list(filter(lambda item: item.is_file(), files))
        
        return files
    
    def highlight_match(self, line: str, match: re.Match) -> str:
        """Destaque a primeira correspondência do padrão na linha do texto.

        Args:
            line (str): Linha do texto.
            match (re.Match): Padrão de texto.

        Returns:
            str: Retorna a linha com o destaque na primeira correspondência
            do padrão.
        """
        start, end = match.span()

        if len(line) > MAX_LENGTH:
            limit = start + MAX_LENGTH

            if end > limit:
                line = style_texts(
                    ("[...]", "white"),
                    (line[start:limit], "bold purple"),
                    ("[...]", "white"),
                )

            else:
                line = style_texts(
                    ("[...]", "white"),
                    (line[start:end], "bold purple"),
                    (line[end:limit], "bright_black"),
                    ("[...]", "white"),
                )
        else:
            line = style_texts(
                (line[:start], "bright_black"),
                (line[start:end], "bold purple"),
                (line[end:], "bright_black")
            )
        
        return line
