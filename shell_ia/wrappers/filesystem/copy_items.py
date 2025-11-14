import shutil
from rich.console import Console

from shell_ia.core import BaseCommand
from shell_ia.state import ShellState
from shell_ia.utils import (
    style_text,
    print_response,
)
from shell_ia.core import (
    PermissionDeniedError,
    PathNotFoundError,
)


class CopyItemCommand(BaseCommand):
    """Implementa o comando 'cp' para copiar um item para um destino
    """
    name = "cp"

    def execute(self, state: ShellState, console: Console, source: str, target: str):
        """Copia de 'source' para 'target'

        Args:
            state (ShellState): Estado do shell
            console (Console): Console que irá imprimir a saída do comando
            source (str): Item a ser copiado (origem)
            target (str): Item que receberá a cópia (destino)

        Raises:
            PermissionDeniedError: Lançada quando o caminho de 'target' está fora da $HOME
            PathNotFoundError: Lançada quando o caminho de 'source' não existe
            PermissionDeniedError: Lançada quando o usuário não tem permissão para manipular
            os arquivos de 'source' ou 'target'
        """
        resolved_source = state.resolve_path(source)
        resolved_target = state.resolve_path(target)
        
        if not state.check_path_scope(resolved_target):
            raise PermissionDeniedError().format(resolved_target)
        
        if not resolved_source.exists():
            raise PathNotFoundError().format(resolved_source)
        
        try:
            # TODO: tratar casos de borda e buscar uma implementação mais generalista
            if resolved_source.is_dir():
                shutil.copytree(resolved_source, resolved_target, dirs_exist_ok=True)

                print_response(
                    console,
                    message="O diretório \"{}\" foi copiado para \"{}\".".format(
                        style_text(str(resolved_source), "bold green"),
                        style_text(str(resolved_target), "bold green")
                    )
                )

            else:
                shutil.copy2(resolved_source, resolved_target)

                print_response(
                    console,
                    message="O arquivo \"{}\" foi copiado para \"{}\".".format(
                        style_text(str(resolved_source), "bold green"),
                        style_text(str(resolved_target), "bold green")
                    )
                )

        except PermissionError:
            raise PermissionDeniedError("Permissão negada ao ler \"{}\" e/ou copiar para \"{}\"").format(resolved_source, resolved_target)
        
