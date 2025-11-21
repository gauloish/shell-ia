from pathlib import Path
from typing import List, Tuple, Union

from rich.markup import escape
from rich.console import Console
from rich.panel import Panel
from rich.table import Table

RESPONSE_DEFAULT_TITLE = "Resultado"
RESPONSE_DEFAULT_MESSAGE = "A operação foi executada com sucesso"


def style_text(text: str, tags: str) -> str:
    """Adiciona formatação estilizada para o texto.

    Args:
        text (str): Texto a ser formatado.
        tags (str): Tags de estilização.

    Returns:
        str: Retorna string com o texto formatado.
    """
    if not text:
        return ""

    return f"[{tags}]{escape(text)}[/]"


def style_texts(*texts: Union[Tuple[str, str], str]) -> str:
    """Estiliza e concatena vários textos com estilos diferentes.

    Returns:
        str: Texto resultante.
    """
    result = ""

    for text in texts:
        if isinstance(text, tuple):
            result += style_text(text[0], text[1])
        elif isinstance(text, str):
            result += text
    
    return result


def style_path(path: Union[Path, str], style: str = "bold green") -> str:
    """Estiliza os caminhos nas mensagens de saída dos comando.

    Args:
        path (Union[Path, str]): Caminho que será estilizado.
        style (str, optional): Estilo do caminho. Defaults to "bold green".

    Returns:
        str: O texto com o caminho estilizado.
    """
    path = str(path)

    return "\"{}\"".format(style_text(path, style))


def print_error(console: Console, message: str):
    """Imprime a mensagem de um erro de maneira formatada.

    Args:
        console (Console): Console que irá imprimir a mensagem.
        message (str): A mensagem que será impressa.
    """
    grid = Table.grid(expand=False)
    grid.add_column()
    grid.add_row(f"{message}!!!")

    panel = Panel(
        grid,
        title=style_text("ERRO", "bold red"),
        title_align="left",
        border_style="bright_black",
        expand=False,
    )

    console.print()
    console.print(panel)


def print_response(console: Console, title: str = RESPONSE_DEFAULT_TITLE, message: Union[str, List[str]] = RESPONSE_DEFAULT_MESSAGE):
    """Imprime a mensagem formatada do resultado de um comando.

    Args:
        console (Console): Console que irá imprimir a mensagem.
        title (str, optional): O título da mensagem. Defaults to RESPONSE_DEFAULT_TITLE.
        message (str, optional): A mensagem que será impressa. Defaults to RESPONSE_DEFAULT_MESSAGE.
    """
    grid = Table.grid(expand=False)
    grid.add_column()

    if isinstance(message, str):
        message = [message]
    
    for i in range(len(message)):
        grid.add_row(message[i])
    
    if title == RESPONSE_DEFAULT_TITLE:
        title = style_text(title, "bold white")

    panel = Panel(
        grid,
        title=title,
        title_align="left",
        border_style="bright_black",
        expand=False,
    )

    console.print(panel)


def format_response(title: str = RESPONSE_DEFAULT_TITLE, message: Union[str, List[str]] = RESPONSE_DEFAULT_MESSAGE) -> Panel:
    """Formata a mensagem de saída de um comando.

    Args:
        title (str, optional): O título da mensagem. Defaults to RESPONSE_DEFAULT_TITLE.
        message (str, optional): A mensagem que será formatada. Defaults to RESPONSE_DEFAULT_MESSAGE.
    """
    grid = Table.grid(expand=False)
    grid.add_column()

    if isinstance(message, str):
        message = [message]
    
    for i in range(len(message)):
        grid.add_row(message[i])
    
    if title == RESPONSE_DEFAULT_TITLE:
        title = style_text(title, "bold white")

    panel = Panel(
        grid,
        title=title,
        title_align="left",
        border_style="bright_black",
        expand=False,
    )

    return panel
