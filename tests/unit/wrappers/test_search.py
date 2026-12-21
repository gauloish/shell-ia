"""Testes unitários para os comandos de busca ``find`` e ``grep``."""

import pytest
from rich.console import Console

from shell_ia.core.exceptions import (
    PathNotADirectoryError,
    PathNotFoundError,
    ShellIAError,
)
from shell_ia.state import ShellState
from shell_ia.wrappers.search.find_items import FindItemsCommand
from shell_ia.wrappers.search.find_text import FindTextCommand


def test_find_supports_recursive_metacharacters_empty_and_errors(
    sandbox_state: ShellState,
    recording_console: Console,
) -> None:
    """Valida busca simples/recursiva, metacaracteres de regex, vazio e erros de caminho."""
    cmd = FindItemsCommand()
    sub = sandbox_state.home / "sub"
    sub.mkdir()

    top_file = sandbox_state.home / "relatorio[2026]+(final).txt"
    top_file.write_text("ok", encoding="utf-8")
    nested_file = sub / "interno.txt"
    nested_file.write_text("ok", encoding="utf-8")

    # Não recursivo encontra apenas o arquivo no nível raiz.
    cmd.execute(sandbox_state, recording_console, "*.txt", str(sandbox_state.home), recursive=False)
    out_shallow = recording_console.export_text()
    assert "relatorio[2026]+(final).txt" in out_shallow
    assert "interno.txt" not in out_shallow

    # Recursivo encontra ambos.
    console_rec = Console(record=True, width=120, force_terminal=False)
    cmd.execute(sandbox_state, console_rec, "*.txt", str(sandbox_state.home), recursive=True)
    assert "interno.txt" in console_rec.export_text()

    # Sem resultados exibe mensagem amigável.
    console_empty = Console(record=True, width=120, force_terminal=False)
    cmd.execute(sandbox_state, console_empty, "*.naoexiste", str(sandbox_state.home))
    assert "Nenhum item correspondente" in console_empty.export_text()

    with pytest.raises(PathNotFoundError):
        cmd.execute(sandbox_state, recording_console, "*.txt", "nao_existe")

    with pytest.raises(PathNotADirectoryError):
        cmd.execute(sandbox_state, recording_console, "*.txt", str(top_file))


def test_grep_searches_recursively_single_file_long_lines_and_skips_binary_or_large(
    sandbox_state: ShellState,
    recording_console: Console,
) -> None:
    """Valida regex inválida, busca recursiva/arquivo único, linhas longas, binários e limite."""
    cmd = FindTextCommand()
    sub = sandbox_state.home / "pkg"
    sub.mkdir()

    text_file = sandbox_state.home / "codigo.py"
    long_line = ("x" * 50) + "ALVO_IMPORTANTE" + ("y" * 60)
    text_file.write_text(f"def hello():\r\n    return 'mundo'\n{long_line}\n", encoding="utf-8")

    nested_file = sub / "modulo.py"
    nested_file.write_text("# hello recursivo\n", encoding="utf-8")

    binary_file = sandbox_state.home / "blob.bin"
    binary_file.write_bytes(b"hello\x00binario")

    large_file = sandbox_state.home / "gigante.txt"
    large_file.write_bytes(b"hello " + b"z" * (1024 * 1024 + 10))

    with pytest.raises(ShellIAError, match="Expressão regular inválida"):
        cmd.execute(sandbox_state, recording_console, "[invalido", str(sandbox_state.home))

    with pytest.raises(PathNotFoundError):
        cmd.execute(sandbox_state, recording_console, "hello", "inexistente")

    # Busca recursiva encontra codigo.py e modulo.py, ignorando blob.bin e gigante.txt.
    cmd.execute(sandbox_state, recording_console, "hello", str(sandbox_state.home), recursive=True)
    out = recording_console.export_text()
    assert "codigo.py" in out
    assert "modulo.py" in out
    assert "blob.bin" not in out
    assert "gigante.txt" not in out

    # Busca em arquivo único com linha longa aplica truncamento com [...].
    console_long = Console(record=True, width=120, force_terminal=False)
    cmd.execute(sandbox_state, console_long, "ALVO_IMPORTANTE", str(text_file))
    long_out = console_long.export_text()
    assert "ALVO_IMPORTANTE" in long_out
    assert "[...]" in long_out

    # Padrão ausente exibe mensagem informativa.
    console_none = Console(record=True, width=120, force_terminal=False)
    cmd.execute(sandbox_state, console_none, "PADRAO_INEXISTENTE", str(text_file))
    assert "não foi encontrado" in console_none.export_text()

    # Limpeza de caracteres de controle.
    assert cmd.clean_line("abc\x00\x07\rdef") == "abcdef"
