"""Testes unitários para ``OutputBuffer``."""

from rich.console import Console

from shell_ia.state import ShellState
from shell_ia.tools.buffer import OutputBuffer


def test_output_buffer_prints_items_in_fifo_order(
    sandbox_state: ShellState,
    recording_console: Console,
) -> None:
    """Itens inseridos no buffer devem ser impressos em ordem FIFO e marcar ``state.output``."""
    buffer = OutputBuffer()
    buffer.insert("PRIMEIRO")
    buffer.insert("SEGUNDO")
    buffer.insert("TERCEIRO")

    buffer.print(sandbox_state, recording_console)
    output = recording_console.export_text()

    assert sandbox_state.get_output() is True
    assert output.index("PRIMEIRO") < output.index("SEGUNDO") < output.index("TERCEIRO")
    assert len(buffer.buffer) == 0


def test_empty_output_buffer_does_not_mark_state_output(
    sandbox_state: ShellState,
    recording_console: Console,
) -> None:
    """Imprimir um buffer vazio não deve sinalizar saída nem escrever no console."""
    buffer = OutputBuffer()
    buffer.print(sandbox_state, recording_console)

    assert sandbox_state.get_output() is False
    assert recording_console.export_text() == ""
