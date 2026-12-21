"""Wrappers dos comandos ``touch`` e ``mkdir`` para criação de arquivos e diretórios."""

from typing import Any

from rich.console import Console

from shell_ia.core.command import NotSafeCommand
from shell_ia.core.exceptions import (
    DirectoryExistsError,
    PathNotFoundError,
    PermissionDeniedError,
    ShellIAError,
)
from shell_ia.state import ShellState
from shell_ia.tools.buffer import OutputBuffer
from shell_ia.tools.parser import CommandParser
from shell_ia.tools.validator import CommandValidator
from shell_ia.utils.format import format_response, style_path


class CreateFileCommand(NotSafeCommand):
    """Implementa o comando ``touch`` para criar ou atualizar o timestamp de um arquivo."""

    name = "touch"
    category = "Arquivos"

    def __init__(self) -> None:
        """Configura o parser de argumentos para o comando ``touch``."""
        super().__init__()
        self.parser = CommandParser(prog=self.name)
        self.parser.add_argument("path", type=str)

    def execute(self, state: ShellState, console: Console, path: str) -> None:
        """Cria um novo arquivo ou atualiza o timestamp de um arquivo existente em ``path``.

        Args:
            state (ShellState): Estado atual do shell.
            console (Console): Console Rich para impressão da resposta.
            path (str): Caminho do arquivo a ser criado ou atualizado (dentro de ``$HOME``).

        Raises:
            PermissionDeniedError: Se o caminho estiver fora de ``$HOME`` ou faltar permissão.
            PathNotFoundError: Se o diretório pai de ``path`` não existir.
            ShellIAError: Se ocorrer outro erro do sistema operacional.
        """
        resolved_path = state.resolve_path(path)

        if not state.check_path_scope(resolved_path):
            raise PermissionDeniedError().format(style_path(resolved_path))

        try:
            existed = resolved_path.exists()
            resolved_path.touch(exist_ok=True)

            buffer = OutputBuffer()
            if existed:
                message = f"O arquivo {style_path(resolved_path)} já existe e foi atualizado."
            else:
                message = f"O arquivo {style_path(resolved_path)} foi criado."

            buffer.insert(format_response(message=message))
            buffer.print(state, console)
        except FileNotFoundError as exc:
            raise PathNotFoundError().format(style_path(resolved_path.parent)) from exc
        except PermissionError as exc:
            raise PermissionDeniedError("Permissão negada ao criar o arquivo {}").format(
                style_path(resolved_path)
            ) from exc
        except OSError as exc:
            raise ShellIAError(
                f"Falha ao criar o arquivo {style_path(resolved_path)}: {exc}"
            ) from exc

    def validate(self, validator: CommandValidator, *args: Any, **kwargs: Any) -> bool:
        """Solicita confirmação do usuário antes de criar ou atualizar o arquivo.

        Args:
            validator (CommandValidator): Validador interativo do REPL.
            *args (Any): Argumentos posicionais ignorados.
            **kwargs (Any): Deve conter ``state``, ``console`` e ``path``.

        Returns:
            bool: ``True`` se confirmado pelo usuário; ``False`` caso contrário.
        """
        state: ShellState = kwargs["state"]
        console: Console = kwargs["console"]
        path: str = kwargs["path"]

        try:
            resolved_path: object = state.resolve_path(path)
        except ShellIAError:
            resolved_path = path

        question = f"Você tem certeza que deseja criar o arquivo {style_path(str(resolved_path))}?"
        return validator.validate(console, question)


class CreateDirectoryCommand(NotSafeCommand):
    """Implementa o comando ``mkdir`` para criar diretórios (incluindo diretórios pais)."""

    name = "mkdir"
    category = "Arquivos"

    def __init__(self) -> None:
        """Configura o parser de argumentos para o comando ``mkdir``."""
        super().__init__()
        self.parser = CommandParser(prog=self.name)
        self.parser.add_argument("path", type=str)

    def execute(self, state: ShellState, console: Console, path: str) -> None:
        """Cria um novo diretório no caminho ``path``.

        Args:
            state (ShellState): Estado atual do shell.
            console (Console): Console Rich para impressão da resposta.
            path (str): Caminho do diretório a ser criado (dentro de ``$HOME``).

        Raises:
            PermissionDeniedError: Se o caminho estiver fora de ``$HOME`` ou faltar permissão.
            DirectoryExistsError: Se o diretório já existir.
            ShellIAError: Se ocorrer outro erro do sistema operacional.
        """
        resolved_path = state.resolve_path(path)

        if not state.check_path_scope(resolved_path):
            raise PermissionDeniedError().format(style_path(resolved_path))

        try:
            resolved_path.mkdir(parents=True, exist_ok=False)

            buffer = OutputBuffer()
            buffer.insert(
                format_response(message=f"O diretório {style_path(resolved_path)} foi criado.")
            )
            buffer.print(state, console)
        except FileExistsError as exc:
            raise DirectoryExistsError().format(style_path(resolved_path)) from exc
        except PermissionError as exc:
            raise PermissionDeniedError("Permissão negada ao criar o diretório {}").format(
                style_path(resolved_path)
            ) from exc
        except OSError as exc:
            raise ShellIAError(
                f"Falha ao criar o diretório {style_path(resolved_path)}: {exc}"
            ) from exc

    def validate(self, validator: CommandValidator, *args: Any, **kwargs: Any) -> bool:
        """Solicita confirmação do usuário antes de criar o diretório.

        Args:
            validator (CommandValidator): Validador interativo do REPL.
            *args (Any): Argumentos posicionais ignorados.
            **kwargs (Any): Deve conter ``state``, ``console`` e ``path``.

        Returns:
            bool: ``True`` se confirmado pelo usuário; ``False`` caso contrário.
        """
        state: ShellState = kwargs["state"]
        console: Console = kwargs["console"]
        path: str = kwargs["path"]

        try:
            resolved_path: object = state.resolve_path(path)
        except ShellIAError:
            resolved_path = path

        question = (
            f"Você tem certeza que deseja criar o diretório {style_path(str(resolved_path))}?"
        )
        return validator.validate(console, question)
