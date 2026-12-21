"""Wrapper do comando ``rm`` para exclusão segura de arquivos, links e diretórios."""

import shutil
from typing import Any

from rich.console import Console

from shell_ia.core.command import NotSafeCommand
from shell_ia.core.exceptions import (
    PathNotFoundError,
    PermissionDeniedError,
    ShellIAError,
)
from shell_ia.state import ShellState
from shell_ia.tools.buffer import OutputBuffer
from shell_ia.tools.parser import CommandParser
from shell_ia.tools.validator import CommandValidator
from shell_ia.utils.format import format_response, style_path


class RemoveItemCommand(NotSafeCommand):
    """Implementa o comando ``rm`` para remover arquivos, links simbólicos e diretórios."""

    name = "rm"
    category = "Arquivos"

    def __init__(self) -> None:
        """Configura o parser de argumentos para o comando ``rm``."""
        super().__init__()
        self.parser = CommandParser(prog=self.name)
        self.parser.add_argument("path", type=str)

    def execute(self, state: ShellState, console: Console, path: str) -> None:
        """Remove o item especificado por ``path`` dentro da sandbox ``$HOME``.

        Links simbólicos são removidos diretamente com ``unlink()`` sem percorrer
        o destino apontado, e a remoção da própria raiz ``$HOME`` é bloqueada.

        Args:
            state (ShellState): Estado atual do shell.
            console (Console): Console Rich que imprime o resultado da remoção.
            path (str): Caminho do arquivo, link simbólico ou diretório a ser excluído.

        Raises:
            PermissionDeniedError: Se ``path`` estiver fora de ``$HOME``, for a própria
                ``$HOME`` ou faltarem permissões do SO.
            PathNotFoundError: Se o caminho não existir (incluindo symlinks inexistentes).
            ShellIAError: Se ocorrer falha inesperada do sistema operacional.
        """
        resolved_path = state.resolve_path(path, follow_symlinks=False)

        if not state.check_path_scope(
            resolved_path,
            allow_home_root=False,
            follow_symlinks=False,
        ):
            raise PermissionDeniedError().format(style_path(resolved_path))

        if not resolved_path.exists() and not resolved_path.is_symlink():
            raise PathNotFoundError().format(style_path(resolved_path))

        try:
            buffer = OutputBuffer()

            if resolved_path.is_symlink():
                resolved_path.unlink()
                message = f"O link simbólico {style_path(resolved_path)} foi removido."
            elif resolved_path.is_dir():
                shutil.rmtree(resolved_path)
                message = f"O diretório {style_path(resolved_path)} foi removido."
            else:
                resolved_path.unlink()
                message = f"O arquivo {style_path(resolved_path)} foi removido."

            if not state.get_cwd().exists():
                state.reset_cwd()

            buffer.insert(format_response(message=message))
            buffer.print(state, console)
        except PermissionError as exc:
            raise PermissionDeniedError().format(style_path(resolved_path)) from exc
        except OSError as exc:
            raise ShellIAError(f"Falha ao remover {style_path(resolved_path)}: {exc}") from exc

    def validate(self, validator: CommandValidator, *args: Any, **kwargs: Any) -> bool:
        """Solicita confirmação explícita do usuário antes de excluir o item.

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
            resolved_path: object = state.resolve_path(path, follow_symlinks=False)
        except ShellIAError:
            resolved_path = path

        question = f"Você tem certeza que deseja remover {style_path(str(resolved_path))}?"
        return validator.validate(console, question)
