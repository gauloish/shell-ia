"""Wrapper do comando ``cp`` para cópia de arquivos e diretórios dentro da sandbox."""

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


class CopyItemCommand(NotSafeCommand):
    """Implementa o comando ``cp`` para copiar arquivos ou diretórios para um destino."""

    name = "cp"
    category = "Arquivos"

    def __init__(self) -> None:
        """Configura o parser de argumentos para o comando ``cp``."""
        super().__init__()
        self.parser = CommandParser(prog=self.name)
        self.parser.add_argument("source", type=str)
        self.parser.add_argument("target", type=str)

    def execute(self, state: ShellState, console: Console, source: str, target: str) -> None:
        """Copia o conteúdo de ``source`` para ``target``.

        Args:
            state (ShellState): Estado atual do shell.
            console (Console): Console Rich que imprime a saída do comando.
            source (str): Caminho do arquivo ou diretório de origem.
            target (str): Caminho de destino da cópia (deve estar dentro de ``$HOME``).

        Raises:
            PermissionDeniedError: Se ``target`` estiver fora de ``$HOME`` ou faltar permissão.
            PathNotFoundError: Se ``source`` ou o diretório pai de ``target`` não existir.
            PathNotADirectoryError: Se tentar copiar diretório sobre um arquivo existente.
            ShellIAError: Se ocorrer outra falha de cópia (como origem e destino idênticos).
        """
        resolved_source = state.resolve_path(source)
        resolved_target = state.resolve_path(target)

        if not state.check_path_scope(resolved_target):
            raise PermissionDeniedError().format(style_path(resolved_target))

        if not resolved_source.exists():
            raise PathNotFoundError().format(style_path(resolved_source))

        try:
            buffer = OutputBuffer()

            if resolved_source.is_dir():
                shutil.copytree(resolved_source, resolved_target, dirs_exist_ok=True)
                buffer.insert(
                    format_response(
                        message=(
                            f"O diretório {style_path(resolved_source)} foi copiado "
                            f"para {style_path(resolved_target)}."
                        )
                    )
                )
            else:
                shutil.copy2(resolved_source, resolved_target)
                buffer.insert(
                    format_response(
                        message=(
                            f"O arquivo {style_path(resolved_source)} foi copiado "
                            f"para {style_path(resolved_target)}."
                        )
                    )
                )

            buffer.print(state, console)
        except shutil.SameFileError as exc:
            raise ShellIAError(
                f"A origem {style_path(resolved_source)} e o destino "
                f"{style_path(resolved_target)} representam o mesmo arquivo"
            ) from exc
        except PermissionError as exc:
            raise PermissionDeniedError("Permissão negada ao ler {} e/ou copiar para {}").format(
                style_path(resolved_source),
                style_path(resolved_target),
            ) from exc
        except FileExistsError as exc:
            raise PathNotADirectoryError(
                "Não é possível copiar o diretório {} para o arquivo {}"
            ).format(
                style_path(resolved_source),
                style_path(resolved_target),
            ) from exc
        except FileNotFoundError as exc:
            raise PathNotFoundError().format(style_path(resolved_target.parent)) from exc
        except (shutil.Error, OSError) as exc:
            raise ShellIAError(
                f"Falha ao copiar {style_path(resolved_source)} para "
                f"{style_path(resolved_target)}: {exc}"
            ) from exc

    def validate(self, validator: CommandValidator, *args: Any, **kwargs: Any) -> bool:
        """Solicita confirmação do usuário antes de executar a cópia.

        Args:
            validator (CommandValidator): Validador interativo do REPL.
            *args (Any): Argumentos posicionais ignorados.
            **kwargs (Any): Deve conter ``state``, ``console``, ``source`` e ``target``.

        Returns:
            bool: ``True`` se o usuário confirmar a cópia; ``False`` caso contrário.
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
            f"Você tem certeza que deseja copiar de {style_path(str(resolved_source))} "
            f"para {style_path(str(resolved_target))}?"
        )
        return validator.validate(console, question)
