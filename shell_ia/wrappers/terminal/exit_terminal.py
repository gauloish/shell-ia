from rich.console import Console

from shell_ia.state import ShellState
from shell_ia.core.command import NotSafeCommand
from shell_ia.tools.parser import CommandParser
from shell_ia.core.exceptions import ShellExitError
from shell_ia.tools.validator import CommandValidator


class ExitTerminalCommand(NotSafeCommand):
    """Implementa o comando 'exit' para sair do terminal.
    """
    name = "exit"

    def __init__(self):
        """Cria o parser para o comando 'write'.
        """
        self.parser = CommandParser(prog=self.name)

    def execute(self, state: ShellState, console: Console):
        """Encerra a sessão do shell e fecha o programa.

        Args:
            state (ShellState): Variável que gerencia o estado do shell.
            console (Console): Console que irá imprimir as saidas do comando.

        Raises:
            ShellExitError: Lançada para indicar o encerramento da sessão do shell.
        """
        raise ShellExitError()
    
    def validate(self, validator: CommandValidator, *args, **kwargs) -> bool:
        """Valida com o usuário os argumentos do comando 'clear'.

        Args:
            validator (CommandValidator): Validador do comando.

        Returns:
            bool: Se True, então o usuário confirma os argumentos do comando.
                Se False, o usuário não confirma.
        """
        console: Console = kwargs["console"]
        question = "Você tem certeza de que deseja encerrar essa sessão do shell?"

        return validator.validate(console, question)
