"""Wrapper do comando ``exit`` para encerramento controlado da sessão do REPL."""

from typing import Any

from rich.console import Console

from shell_ia.core.command import NotSafeCommand
from shell_ia.core.exceptions import ShellExit
from shell_ia.state import ShellState
from shell_ia.tools.parser import CommandParser
from shell_ia.tools.validator import CommandValidator


class ExitTerminalCommand(NotSafeCommand):
    """Implementa o comando ``exit`` para encerrar a sessão interativa do Shell-IA."""

    name = "exit"
    category = "Terminal"

    def __init__(self) -> None:
        """Configura o parser de argumentos para o comando ``exit``."""
        super().__init__()
        self.parser = CommandParser(prog=self.name)

    def execute(self, state: ShellState, console: Console) -> None:
        """Sinaliza o encerramento limpo do loop REPL.

        Args:
            state (ShellState): Estado atual do shell.
            console (Console): Console Rich da sessão atual.

        Raises:
            ShellExit: Sempre lançada para encerrar o loop principal do REPL.
        """
        raise ShellExit()

    def validate(self, validator: CommandValidator, *args: Any, **kwargs: Any) -> bool:
        """Solicita confirmação ao usuário antes de encerrar a sessão do shell.

        Args:
            validator (CommandValidator): Validador interativo do REPL.
            *args (Any): Argumentos posicionais ignorados.
            **kwargs (Any): Deve conter ``console``.

        Returns:
            bool: ``True`` se confirmado pelo usuário; ``False`` caso contrário.
        """
        console: Console = kwargs["console"]
        question = "Você tem certeza de que deseja encerrar essa sessão do shell?"
        return validator.validate(console, question)
