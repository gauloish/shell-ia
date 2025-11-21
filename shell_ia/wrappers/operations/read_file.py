from rich.console import Console
from rich.syntax import Syntax
from rich.table import Table
from rich.panel import Panel

from shell_ia.state import ShellState
from shell_ia.core.command import SafeCommand
from shell_ia.tools.parser import CommandParser
from shell_ia.tools.buffer import OutputBuffer
from shell_ia.core.exceptions import (
    ShellIAError,
    PathNotFoundError,
    PathNotAFileError,
    PermissionDeniedError,
)
from shell_ia.utils.format import (
    style_text,
    style_path,
)


class ReadFileCommand(SafeCommand):
    """Implementa o comando 'cat', que lê o conteúdo de um arquivo e imprime ele.
    """
    name = "read"

    def __init__(self):
        """Cria o parser para o comando 'read'.
        """
        self.parser = CommandParser(prog=self.name)

        self.parser.add_argument("path", type=str)

    def execute(self, state: ShellState, console: Console, path: str):
        """Lê o conteúdo de um arquivo e imprime ele.

        Args:
            state (ShellState): Variável que gerencia o estado interno do shell.
            console (Console): Console que irá imprimir a saída do comando.
            path (str): Caminho do arquivo que será lido.

        Raises:
            PathNotFoundError: Lançada caso o arquivo não exista.
            PathNotAFileError: Lançada caso o caminho não corresponda a de um arquivo.
            PermissionDeniedError: Lançada quando o usuário não tem permissão para acessar o conteúdo do arquivo.
            ShellIAError: Lançada caso não seja possível ler o conteúdo do arquivo.
        """
        resolved_path = state.resolve_path(path)
        
        if not resolved_path.exists():
            raise PathNotFoundError().format(resolved_path)
        
        if resolved_path.is_dir():
            raise PathNotAFileError().format(resolved_path)

        try:
            content = resolved_path.read_text(encoding="utf-8", errors="ignore")
            lexer = Syntax.guess_lexer(str(resolved_path), code=content)
            
            syntax = Syntax(
                code=content,
                lexer=lexer,
                line_numbers=True,
                word_wrap=True,
                indent_guides=True,
                theme="ansi_dark",
            )

            grid = Table.grid(expand=False)

            grid.add_column()
            grid.add_row(syntax)

            title = "{} {}".format(
                style_text("Conteúdo de", "white"),
                style_path(resolved_path)
            )
            
            panel = Panel(
                grid,
                title=title,
                title_align="left",
                border_style="bright_black",
                expand=False,
            )

            buffer = OutputBuffer()

            buffer.insert(panel)
            buffer.print(state, console)

        except PermissionError:
            raise PermissionDeniedError("Permissão negada ao ler o arquivo {}").format(resolved_path)

        except OSError:
            raise ShellIAError("Erro ao ler o arquivo {}").format(resolved_path)
