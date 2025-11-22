from rich.console import Console
from rich.syntax import Syntax
from rich.table import Table
from rich.panel import Panel

from shell_ia.state import ShellState
from shell_ia.core.command import NotSafeCommand
from shell_ia.tools.parser import CommandParser
from shell_ia.tools.buffer import OutputBuffer
from shell_ia.core.exceptions import (
    PathNotAFileError,
    PermissionDeniedError,
)
from shell_ia.tools.validator import CommandValidator
from shell_ia.utils.format import (
    style_text,
    style_path,
    format_response,
)


class WriteFileCommand(NotSafeCommand):
    """Implementa o comando de escrita em arquivos (como o 'echo' e o operador de redirecionamento '>').
    """
    name = "write"

    def __init__(self):
        """Cria o parser para o comando 'write'.
        """
        self.parser = CommandParser(prog=self.name)

        self.parser.add_argument("path", type=str)
        self.parser.add_argument("content", type=str)
        self.parser.add_argument("-a", action="store_true", dest="append")

    def execute(self,
                state: ShellState,
                console: Console,
                path: str,
                content: str,
                append: bool = False):
        """Abre um arquivo e sobrescreve/anexa o conteúdo dado.

        Args:
            state (ShellState): Variável que gerencia o estado interno do shell.
            console (Console): Console que irá imprimir a saída do comando.
            path (str): Caminho do arquivo que será escrito.
            content (str): Conteúdo que será escrito no arquivo.
            append (bool, optional): Se True, o conteúdo é anexado ao arquivo.
                Se False, o conteúdo é sobrescrito no arquivo. Defaults to False.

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
        
        mode = "a" if append else "w"
        
        try:
            with open(resolved_path, mode, encoding="utf-8") as file:
                if append and resolved_path.exists() and resolved_path.stat().st_size > 0:
                    file.write("\n")
                     
                file.write(content)

            op = "anexado" if append else "escrito"
            
            buffer = OutputBuffer()

            buffer.insert(format_response(
                message="{} {}".format(
                    style_text(f"Conteúdo {op} no arquivo", "white"),
                    style_path(resolved_path)
                )
            ))

            buffer.print(state, console)

        except PermissionError:
            raise PermissionDeniedError("Permissão negada ao escrever no arquivo {}").format(resolved_path)
    
    def validate(self, validator: CommandValidator, *args, **kwargs) -> bool:
        """Valida com o usuário os argumentos do comando 'write'.

        Args:
            validator (CommandValidator): Validador do comando.

        Returns:
            bool: Se True, então o usuário confirma os argumentos do comando.
                Se False, o usuário não confirma.
        """
        state: ShellState = kwargs["state"]
        console: Console = kwargs["console"]

        path: str = kwargs["path"]
        content: str = kwargs["content"]
        append: bool = kwargs.get("append", False)
        
        try:
            resolved_path = state.resolve_path(path)
        except Exception:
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

        operation = "anexado" if append else "sobrescrito"

        title = "{} {}".format(
            style_text(f"Conteúdo que será {operation} em", "white"),
            style_path(resolved_path)
        )
        
        panel = Panel(
            grid,
            title=title,
            title_align="left",
            border_style="bright_black",
            expand=False,
        )

        operation = "anexar" if append else "sobrescrever"
        
        question = "Você tem certeza de que deseja {} conteúdo em {}?".format(
            operation,
            style_path(resolved_path)
        )

        return validator.validate(console, question, panel)
