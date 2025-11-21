from typing import Any
from collections import deque

from rich.console import Console
from shell_ia.state import ShellState


class OutputBuffer:
    """Classe para gerenciar a impressão de múltiplas saídas dos comandos.
    """
    def __init__(self):
        """Cria o buffer de saídas do comando.
        """
        self.buffer: deque[Any] = deque()
    
    def insert(self, output: Any):
        """Insere uma nova saída ao buffer.

        Args:
            output (Any): Saída inserida ao buffer.
        """
        self.buffer.append(output)
    
    def print(self, state: ShellState, console: Console):
        """Imprime e consome o buffer de saídas.

        Args:
            state (ShellState): Variável que gerencia o estado interno do shell.
            console (Console): Console que irá imprimir as saídas.
        """
        if self.buffer:
            state.set_output()

            while self.buffer:
                output = self.buffer.pop()
                
                console.print()
                console.print(output)
