"""Utilitários de estilização e formatação de saída no console Rich."""

from pathlib import Path

from rich.console import Console, RenderableType
from rich.markup import escape
from rich.panel import Panel
from rich.table import Table

RESPONSE_DEFAULT_TITLE = "Resultado"
RESPONSE_DEFAULT_MESSAGE = "A operação foi executada com sucesso"


def style_text(text: str, tags: str) -> str:
    """Envolve um texto com tags de estilização Rich escapando caracteres especiais.

    Args:
        text (str): Texto a ser estilizado.
        tags (str): Tags de estilo do Rich (por exemplo, ``"bold green"``).

    Returns:
        str: Texto formatado com marcação Rich ou string vazia se ``text`` for vazio.
    """
    if not text:
        return ""

    return f"[{tags}]{escape(text)}[/]"


def style_texts(*texts: tuple[str, str] | str) -> str:
    """Concatena segmentos de texto, aplicando estilos aos itens fornecidos como tupla.

    Args:
        *texts (tuple[str, str] | str): Sequência de strings simples ou tuplas
            ``(texto, tags_rich)``.

    Returns:
        str: String resultante concatenada.
    """
    parts: list[str] = []

    for segment in texts:
        if isinstance(segment, tuple):
            parts.append(style_text(segment[0], segment[1]))
        else:
            parts.append(segment)

    return "".join(parts)


def style_path(path: Path | str, style: str = "bold green") -> str:
    """Formata um caminho entre aspas duplas com destaque de cor para mensagens de saída.

    Args:
        path (Path | str): Caminho de arquivo ou diretório a ser estilizado.
        style (str, optional): Estilo Rich aplicado ao caminho. Padrão é ``"bold green"``.

    Returns:
        str: Caminho formatado entre aspas com tags Rich.
    """
    return f'"{style_text(str(path), style)}"'


def print_error(console: Console, message: str) -> None:
    """Imprime um painel formatado de erro no console.

    Args:
        console (Console): Console Rich onde o erro será exibido.
        message (str): Mensagem de erro a ser apresentada ao usuário.
    """
    grid = Table.grid(expand=False)
    grid.add_column(overflow="fold")
    grid.add_row(message)

    panel = Panel(
        grid,
        title=style_text("ERRO", "bold red"),
        title_align="left",
        border_style="bright_black",
        expand=False,
    )

    console.print()
    console.print(panel)


def format_response(
    title: str = RESPONSE_DEFAULT_TITLE,
    message: RenderableType | list[RenderableType] = RESPONSE_DEFAULT_MESSAGE,
) -> Panel:
    """Constrói um painel padronizado para exibir resultados de comandos.

    Args:
        title (str, optional): Título do painel. Padrão é ``RESPONSE_DEFAULT_TITLE``.
        message (RenderableType | list[RenderableType], optional): Conteúdo único ou lista
            de linhas/objetos renderizáveis pelo Rich. Padrão é ``RESPONSE_DEFAULT_MESSAGE``.

    Returns:
        Panel: Painel Rich pronto para impressão.
    """
    grid = Table.grid(expand=False)
    grid.add_column(overflow="fold")

    rows = message if isinstance(message, list) else [message]
    for row in rows:
        grid.add_row(row)

    formatted_title = style_text(title, "bold white") if title == RESPONSE_DEFAULT_TITLE else title

    return Panel(
        grid,
        title=formatted_title,
        title_align="left",
        border_style="bright_black",
        expand=False,
    )


def print_response(
    console: Console,
    title: str = RESPONSE_DEFAULT_TITLE,
    message: RenderableType | list[RenderableType] = RESPONSE_DEFAULT_MESSAGE,
) -> None:
    """Imprime um painel padronizado de resposta diretamente no console.

    Args:
        console (Console): Console Rich onde o painel será exibido.
        title (str, optional): Título do painel. Padrão é ``RESPONSE_DEFAULT_TITLE``.
        message (RenderableType | list[RenderableType], optional): Conteúdo ou lista de
            linhas renderizáveis a exibir no painel. Padrão é ``RESPONSE_DEFAULT_MESSAGE``.
    """
    console.print(format_response(title=title, message=message))
