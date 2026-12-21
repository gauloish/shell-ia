"""Wrapper do comando ``write`` para escrita ou anexação de texto em arquivos."""

from typing import Any

from rich.console import Console
from rich.panel import Panel
from rich.syntax import Syntax
from rich.table import Table

from shell_ia.core.command import NotSafeCommand
from shell_ia.core.exceptions import (
    PathNotAFileError,
    PathNotFoundError,
    PermissionDeniedError,
    ShellIAError,
)
from shell_ia.state import ShellState
from shell_ia.tools.buffer import OutputBuffer
from shell_ia.tools.parser import CommandParser
from shell_ia.tools.validator import CommandValidator
from shell_ia.utils.format import format_response, style_path, style_text


class WriteFileCommand(NotSafeCommand):
    """Implementa o comando ``write`` para sobrescrever ou anexar texto em arquivos."""

    name = "write"
    category = "Operações"

    def __init__(self) -> None:
        """Configura o parser de argumentos para o comando ``write``."""
        super().__init__()
        self.parser = CommandParser(prog=self.name)
        self.parser.add_argument("path", type=str)
        self.parser.add_argument("content", type=str)
        self.parser.add_argument("-a", action="store_true", dest="append")

    def execute(
        self,
        state: ShellState,
        console: Console,
        path: str,
        content: str,
        append: bool = False,
    ) -> None:
        """Escreve ou anexa ``content`` ao arquivo especificado por ``path``.

        Args:
            state (ShellState): Estado atual do shell.
            console (Console): Console Rich para impressão do resultado.
            path (str): Caminho do arquivo de destino (dentro de ``$HOME``).
            content (str): Conteúdo textual a gravar no arquivo.
            append (bool, optional): Se ``True``, anexa ao final do arquivo em vez de sobrescrever.
                Padrão é ``False``.

        Raises:
            PermissionDeniedError: Se ``path`` estiver fora de ``$HOME`` ou faltar permissão.
            PathNotAFileError: Se ``path`` existir e não for um arquivo regular.
            PathNotFoundError: Se o diretório pai de ``path`` não existir.
            ShellIAError: Se ocorrer outro erro de E/S ao gravar o arquivo.
        """
        resolved_path = state.resolve_path(path)

        if not state.check_path_scope(resolved_path):
            raise PermissionDeniedError().format(style_path(resolved_path))

        if resolved_path.exists() and not resolved_path.is_file():
            raise PathNotAFileError().format(style_path(resolved_path))

        mode = "a" if append else "w"

        try:
            has_existing_content = (
                append and resolved_path.exists() and resolved_path.stat().st_size > 0
            )
            with resolved_path.open(mode, encoding="utf-8") as file:
                if has_existing_content:
                    file.write("\n")
                file.write(content)

            operation = "anexado" if append else "escrito"
            buffer = OutputBuffer()
            buffer.insert(
                format_response(
                    message=(
                        f"{style_text(f'Conteúdo {operation} no arquivo', 'white')} "
                        f"{style_path(resolved_path)}"
                    )
                )
            )
            buffer.print(state, console)
        except FileNotFoundError as exc:
            raise PathNotFoundError().format(style_path(resolved_path.parent)) from exc
        except PermissionError as exc:
            raise PermissionDeniedError("Permissão negada ao escrever no arquivo {}").format(
                style_path(resolved_path)
            ) from exc
        except OSError as exc:
            raise ShellIAError(
                f"Falha ao escrever no arquivo {style_path(resolved_path)}: {exc}"
            ) from exc

    def validate(self, validator: CommandValidator, *args: Any, **kwargs: Any) -> bool:
        """Exibe prévia do conteúdo com destaque de sintaxe e solicita confirmação ao usuário.

        Args:
            validator (CommandValidator): Validador interativo do REPL.
            *args (Any): Argumentos posicionais ignorados.
            **kwargs (Any): Deve conter ``state``, ``console``, ``path``, ``content``
                e opcionalmente ``append``.

        Returns:
            bool: ``True`` se confirmado pelo usuário; ``False`` caso contrário.
        """
        state: ShellState = kwargs["state"]
        console: Console = kwargs["console"]
        path: str = kwargs["path"]
        content: str = kwargs["content"]
        append: bool = bool(kwargs.get("append", False))

        try:
            resolved_path: object = state.resolve_path(path)
        except ShellIAError:
            resolved_path = path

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

        past_participle = "anexado" if append else "sobrescrito"
        title = (
            f"{style_text(f'Conteúdo que será {past_participle} em', 'white')} "
            f"{style_path(str(resolved_path))}"
        )
        panel = Panel(
            grid,
            title=title,
            title_align="left",
            border_style="bright_black",
            expand=False,
        )

        infinitive = "anexar" if append else "sobrescrever"
        question = (
            f"Você tem certeza de que deseja {infinitive} conteúdo em "
            f"{style_path(str(resolved_path))}?"
        )
        return validator.validate(console, question, panel)
