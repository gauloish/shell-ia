from rich.console import Console

from shell_ia.state import ShellState
from shell_ia.core import NotSafeCommand
from shell_ia.core import ArgumentParser
from shell_ia.core import (
    PathNotAFileError,
    PermissionDeniedError,
)
from shell_ia.utils import (
    style_text,
    style_path,
    print_response,
)


class WriteFileCommand(NotSafeCommand):
    """Implementa o comando de escrita em arquivos (como o 'echo' e o operador de redirecionamento '>').
    """
    name = "write"

    def __init__(self):
        """Cria o parser para o comando 'write'.
        """
        parser = ArgumentParser(prog=self.name)

        parser.add_argument("path", type=str)
        parser.add_argument("content", type=str)
        parser.add_argument("mode", default="w", choices=["w", "a"], type=str)

    def execute(self,
                state: ShellState,
                console: Console,
                path: str,
                content: str,
                mode: str = "w"):
        """Abre um arquivo e sobrescreve/anexa o conteúdo dado.

        Args:
            state (ShellState): Variável que gerencia o estado interno do shell.
            console (Console): Console que irá imprimir a saída do comando.
            path (str): Caminho do arquivo que será escrito.
            content (str): Conteúdo que será escrito no arquivo.
            mode (str, optional): Modo de escrita. Se "w", o conteúdo é sobrescrito.
            Se "a", o conteúdo é anexado. Defaults to "w".

        Raises:
            PathNotAFileError: Lançada se o caminho existe, mas não corresponde a um arquivo.
            PermissionDeniedError: Lançada caso o arquivo esteja fora da $HOME.
            PermissionDeniedError: Lançada caso o usuário não tenha permissão para escrever no arquivo.
        """
        resolved_path = state.resolve_path(path)

        if resolved_path.exists():
            if not resolved_path.is_file():
                raise PathNotAFileError().format(resolved_path)
        
        if not state.check_path_scope(resolved_path):
            raise PermissionDeniedError().format(resolved_path)
        
        if mode != "w":
            mode = "a"

        try:
            with open(resolved_path, mode, encoding="utf-8") as file:
                if mode == "a" and resolved_path.exists() and resolved_path.stat().st_size > 0:
                    file.write("\n")
                     
                file.write(content)

            if mode == "w":
                op = "escrito"
            else:
                op = "anexado"
            
            print_response(
                console,
                message="{} {}".format(
                    style_text(f"Conteúdo {op} no arquivo", "white"),
                    style_path(resolved_path)
                )
            )

        except PermissionError:
            raise PermissionDeniedError("Permissão negada ao escrever no arquivo {}").format(resolved_path)
