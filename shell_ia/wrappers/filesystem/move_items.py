"""Wrapper do comando ``mv`` para movimentação e renomeação de arquivos e diretórios."""

import shutil
from typing import Any

from rich.console import Console

from shell_ia.core.command import NotSafeCommand
from shell_ia.core.exceptions import (
    PathNotADirectoryError,
    PathNotFoundError,
    PermissionDeniedError,
    ShellIAError,
)
from shell_ia.state import ShellState
from shell_ia.tools.buffer import OutputBuffer
from shell_ia.tools.parser import CommandParser
from shell_ia.tools.validator import CommandValidator
from shell_ia.utils.format import format_response, style_path


class MoveItemCommand(NotSafeCommand):
    """Implementa o comando ``mv`` para mover ou renomear arquivos e diretórios na sandbox."""

    name = "mv"
    category = "Arquivos"

    def __init__(self) -> None:
        """Configura o parser de argumentos para o comando ``mv``."""
        super().__init__()
        self.parser = CommandParser(prog=self.name)
        self.parser.add_argument("source", type=str)
        self.parser.add_argument("target", type=str)

    def execute(self, state: ShellState, console: Console, source: str, target: str) -> None:
        """Move ou renomeia ``source`` para ``target`` respeitando a sandbox ``$HOME``.

        Args:
            state (ShellState): Estado atual do shell.
            console (Console): Console Rich que imprime o resultado da operação.
            source (str): Caminho de origem a ser movido (deve estar dentro de ``$HOME``
                e não pode ser a própria raiz ``$HOME``).
            target (str): Caminho de destino (deve estar dentro de ``$HOME``).

        Raises:
            PermissionDeniedError: Se ``source`` ou ``target`` violarem a sandbox ``$HOME``
                ou faltarem permissões do SO.
            PathNotFoundError: Se ``source`` ou o diretório pai de ``target`` não existir.
            PathNotADirectoryError: Se tentar mover diretório sobre um arquivo existente.
            ShellIAError: Se ocorrer outra falha durante a movimentação.
        """
        resolved_source = state.resolve_path(source, follow_symlinks=False)
        resolved_target = state.resolve_path(target)

        if not state.check_path_scope(
            resolved_source,
            allow_home_root=False,
            follow_symlinks=False,
        ):
            raise PermissionDeniedError().format(style_path(resolved_source))

        if not state.check_path_scope(resolved_target):
            raise PermissionDeniedError().format(style_path(resolved_target))

        if not resolved_source.exists() and not resolved_source.is_symlink():
            raise PathNotFoundError().format(style_path(resolved_source))

        # Captura o tipo antes da movimentação, pois a origem deixa de existir após shutil.move.
        is_dir = resolved_source.is_dir() and not resolved_source.is_symlink()

        try:
            shutil.move(resolved_source, resolved_target)

            item_label = "diretório" if is_dir else "arquivo"
            buffer = OutputBuffer()
            buffer.insert(
                format_response(
                    message=(
                        f"O {item_label} {style_path(resolved_source)} foi movido "
                        f"para {style_path(resolved_target)}."
                    )
                )
            )
            buffer.print(state, console)
        except PermissionError as exc:
            raise PermissionDeniedError("Permissão negada ao mover {} para {}").format(
                style_path(resolved_source),
                style_path(resolved_target),
            ) from exc
        except FileExistsError as exc:
            raise PathNotADirectoryError(
                "Não é possível mover o diretório {} para o arquivo {}"
            ).format(
                style_path(resolved_source),
                style_path(resolved_target),
            ) from exc
        except FileNotFoundError as exc:
            raise PathNotFoundError().format(style_path(resolved_target.parent)) from exc
        except (shutil.Error, OSError) as exc:
            raise ShellIAError(
                f"Falha ao mover {style_path(resolved_source)} para "
                f"{style_path(resolved_target)}: {exc}"
            ) from exc

    def validate(self, validator: CommandValidator, *args: Any, **kwargs: Any) -> bool:
        """Solicita confirmação do usuário antes de mover o item.

        Args:
            validator (CommandValidator): Validador interativo do REPL.
            *args (Any): Argumentos posicionais ignorados.
            **kwargs (Any): Deve conter ``state``, ``console``, ``source`` e ``target``.

        Returns:
            bool: ``True`` se confirmado pelo usuário; ``False`` caso contrário.
        """
        state: ShellState = kwargs["state"]
        console: Console = kwargs["console"]
        source: str = kwargs["source"]
        target: str = kwargs["target"]

        try:
            resolved_source: object = state.resolve_path(source)
        except ShellIAError:
            resolved_source = source

        try:
            resolved_target: object = state.resolve_path(target)
        except ShellIAError:
            resolved_target = target

        question = (
            f"Você tem certeza que deseja mover o conteúdo de "
            f"{style_path(str(resolved_source))} para {style_path(str(resolved_target))}?"
        )
        return validator.validate(console, question)
