"""Wrapper do comando ``read`` para leitura e exibição de arquivos com destaque de sintaxe."""

from rich.console import Console
from rich.panel import Panel
from rich.syntax import Syntax
from rich.table import Table

from shell_ia.core.command import SafeCommand
from shell_ia.core.exceptions import (
    PathNotAFileError,
    PathNotFoundError,
    PermissionDeniedError,
    ShellIAError,
)
from shell_ia.state import ShellState
from shell_ia.tools.buffer import OutputBuffer
from shell_ia.tools.parser import CommandParser
from shell_ia.utils.format import style_path, style_text

DEFAULT_MAX_FILE_SIZE_BYTES = 5 * 1024 * 1024
BINARY_SNIFF_BYTES = 8192


class ReadFileCommand(SafeCommand):
    """Implementa o comando ``read`` (equivalente a ``cat``) com syntax highlighting."""

    name = "read"
    category = "Operações"

    def __init__(self) -> None:
        """Configura o parser de argumentos para o comando ``read``."""
        super().__init__()
        self.parser = CommandParser(prog=self.name)
        self.parser.add_argument("path", type=str)

    def execute(self, state: ShellState, console: Console, path: str) -> None:
        """Lê e exibe o conteúdo textual de um arquivo com destaque de sintaxe.

        Bloqueia arquivos binários e arquivos que excedam o limite configurado em
        ``SHELL_IA_MAX_FILE_SIZE_MB`` para proteger a responsividade do terminal.

        Args:
            state (ShellState): Estado atual do shell.
            console (Console): Console Rich para impressão do arquivo.
            path (str): Caminho do arquivo a ser lido.

        Raises:
            PathNotFoundError: Se o arquivo não existir.
            PathNotAFileError: Se o caminho apontar para um diretório.
            PermissionDeniedError: Se faltar permissão de leitura no arquivo.
            ShellIAError: Se o arquivo for binário, exceder o tamanho limite ou falhar na leitura.
        """
        resolved_path = state.resolve_path(path)

        if not resolved_path.exists():
            raise PathNotFoundError().format(style_path(resolved_path))

        if resolved_path.is_dir():
            raise PathNotAFileError().format(style_path(resolved_path))

        max_bytes = (
            state.settings.max_file_size_bytes
            if state.settings is not None
            else DEFAULT_MAX_FILE_SIZE_BYTES
        )

        try:
            file_size = resolved_path.stat().st_size
            if file_size > max_bytes:
                max_mb = max_bytes // (1024 * 1024)
                raise ShellIAError(
                    f"O arquivo {style_path(resolved_path)} excede o limite de "
                    f"{max_mb} MB para leitura"
                )

            with resolved_path.open("rb") as raw_file:
                sample = raw_file.read(BINARY_SNIFF_BYTES)
            if b"\x00" in sample:
                raise ShellIAError(
                    f"O arquivo {style_path(resolved_path)} parece ser binário e não pode "
                    "ser exibido como texto"
                )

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

            title = f"{style_text('Conteúdo de', 'white')} {style_path(resolved_path)}"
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
        except ShellIAError:
            raise
        except PermissionError as exc:
            raise PermissionDeniedError("Permissão negada ao ler o arquivo {}").format(
                style_path(resolved_path)
            ) from exc
        except OSError as exc:
            raise ShellIAError("Erro ao ler o arquivo {}").format(
                style_path(resolved_path)
            ) from exc
