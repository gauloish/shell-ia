from typing import Any
from collections import deque

from rich.console import Console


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
    
    def print(self, console: Console):
        """Imprime e consome o buffer de saídas.

        Args:
            console (Console): Console que irá imprimir as saídas.
        """
        while self.buffer:
            output = self.buffer.pop()
            console.print(output)
