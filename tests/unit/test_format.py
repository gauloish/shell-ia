"""Testes unitários para utilitários de formatação Rich em ``shell_ia.utils.format``."""

from pathlib import Path

from rich.console import Console
from rich.panel import Panel

from shell_ia.utils.format import (
    RESPONSE_DEFAULT_MESSAGE,
    RESPONSE_DEFAULT_TITLE,
    format_response,
    print_error,
    print_response,
    style_path,
    style_text,
    style_texts,
)


def test_style_text_escapes_rich_markup_and_handles_empty() -> None:
    """Garante escape de colchetes Rich e retorno vazio para entrada vazia."""
    assert style_text("", "bold red") == ""
    assert style_text("texto [literal]", "bold green") == r"[bold green]texto \[literal][/]"


def test_style_texts_combines_plain_and_styled_segments() -> None:
    """Combina strings simples e tuplas estilizadas preservando a ordem."""
    result = style_texts("Prefixo ", ("destaque", "bold cyan"), " sufixo")
    assert result == "Prefixo [bold cyan]destaque[/] sufixo"


def test_style_path_wraps_path_in_quotes() -> None:
    """Envolve caminhos ``Path`` ou ``str`` em aspas duplas com estilo aplicado."""
    styled = style_path(Path("/caminho/exemplo.txt"), style="cyan")
    assert styled == '"[cyan]/caminho/exemplo.txt[/]"'


def test_format_and_print_response_and_error(recording_console: Console) -> None:
    """Valida criação e renderização de painéis de resposta e de erro."""
    panel = format_response(message=["Linha 1", "Linha 2"])
    assert isinstance(panel, Panel)

    print_response(
        recording_console, title=RESPONSE_DEFAULT_TITLE, message=RESPONSE_DEFAULT_MESSAGE
    )
    print_error(recording_console, "Algo deu errado")

    output = recording_console.export_text()
    assert RESPONSE_DEFAULT_TITLE in output
    assert RESPONSE_DEFAULT_MESSAGE in output
    assert "ERRO" in output
    assert "Algo deu errado" in output
