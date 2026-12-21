"""Buffer FIFO para agrupamento e impressão ordenada de saídas de comandos."""

from collections import deque

from rich.console import Console, RenderableType

from shell_ia.state import ShellState


class OutputBuffer:
    """Acumula objetos renderizáveis e os imprime em ordem FIFO no console Rich.

    Attributes:
        buffer (deque[RenderableType]): Fila interna contendo os itens pendentes de impressão.
    """

    def __init__(self) -> None:
        """Inicializa a fila vazia de saídas."""
        self.buffer: deque[RenderableType] = deque()

    def insert(self, output: RenderableType) -> None:
        """Adiciona um item renderizável ao final da fila de impressão.

        Args:
            output (RenderableType): Painel, tabela ou texto compatível com Rich.
        """
        self.buffer.append(output)

    def print(self, state: ShellState, console: Console) -> None:
        """Consome todos os itens da fila em ordem FIFO e os imprime no console.

        Args:
            state (ShellState): Estado do shell atualizado para sinalizar saída impressa.
            console (Console): Console Rich utilizado na renderização.
        """
        if not self.buffer:
            return

        state.set_output()

        while self.buffer:
            output = self.buffer.popleft()
            state.record_output_renderable(output)
            console.print()
            console.print(output)
