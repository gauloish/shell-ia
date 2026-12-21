"""Testes unitários para ``CommandParser`` e parsing de comandos diretos."""

import pytest

from shell_ia.core.exceptions import ShellCLIError
from shell_ia.core.registry import COMMAND_MAP
from shell_ia.tools.parser import CommandParser


def test_command_parser_raises_shell_cli_error_instead_of_system_exit() -> None:
    """Regressão: erros de argumentos não podem encerrar o processo com ``SystemExit``."""
    parser = CommandParser(prog="ls")
    parser.add_argument("path", nargs="?", default=".", type=str)

    with pytest.raises(ShellCLIError):
        parser.parse_args(["todos", "os", "arquivos", "grandes"])

    with pytest.raises(ShellCLIError, match="erro customizado"):
        parser.error("erro customizado")

    with pytest.raises(ShellCLIError, match="saindo"):
        parser.exit(2, "saindo")


def test_tokenize_handles_quotes_and_unbalanced_quotes() -> None:
    """Valida tokenização POSIX com aspas e retorno vazio para aspas desbalanceadas."""
    parser = CommandParser()

    assert parser.tokenize('write "meu arquivo.txt" "olá mundo" -a') == [
        "write",
        "meu arquivo.txt",
        "olá mundo",
        "-a",
    ]
    assert parser.tokenize('write "sem fechar') == []


@pytest.mark.parametrize(
    ("command_name", "tokens", "expected_args"),
    [
        ("ls", ["-a", "-l", "docs"], {"path": "docs", "show_hidden": True, "detailed": True}),
        ("cd", [], {"path": "~"}),
        ("cd", ["projetos"], {"path": "projetos"}),
        ("pwd", [], {}),
        ("cp", ["a.txt", "b.txt"], {"source": "a.txt", "target": "b.txt"}),
        ("mv", ["a.txt", "b.txt"], {"source": "a.txt", "target": "b.txt"}),
        ("rm", ["temp"], {"path": "temp"}),
        ("touch", ["novo.txt"], {"path": "novo.txt"}),
        ("mkdir", ["pasta/sub"], {"path": "pasta/sub"}),
        ("read", ["README.md"], {"path": "README.md"}),
        ("write", ["a.txt", "ola", "-a"], {"path": "a.txt", "content": "ola", "append": True}),
        ("find", ["*.py", ".", "-r"], {"pattern": "*.py", "path": ".", "recursive": True}),
        ("grep", ["TODO", "src", "-r"], {"pattern": "TODO", "path": "src", "recursive": True}),
        ("ps", ["10"], {"limit": 10}),
        ("kill", ["1234"], {"pid": 1234}),
        ("ping", ["localhost", "2"], {"host": "localhost", "count": 2}),
        ("info", [], {}),
        ("clear", [], {}),
        ("exit", [], {}),
        ("help", [], {"command_name": None}),
        ("help", ["grep"], {"command_name": "grep"}),
    ],
)
def test_direct_cli_parsing_across_all_registered_commands(
    command_name: str,
    tokens: list[str],
    expected_args: dict[str, object],
) -> None:
    """Confirma que todos os 18 comandos fazem parsing correto de suas flags e argumentos."""
    parsed = COMMAND_MAP[command_name].parse(tokens)
    assert parsed == {"command_name": command_name, "arguments": expected_args}
