"""Testes unitários para ``BaseCommand``, ``SafeCommand``, ``NotSafeCommand`` e schemas."""

import inspect
from typing import Any

import pytest
from rich.console import Console

from shell_ia.core.command import (
    BaseCommand,
    NotSafeCommand,
    SafeCommand,
    _resolve_json_type,
)
from shell_ia.core.exceptions import ShellCLIError
from shell_ia.state import ShellState
from tests.conftest import StubValidator


@pytest.mark.parametrize(
    ("annotation", "expected_json_type"),
    [
        (str, "string"),
        (int, "integer"),
        (bool, "boolean"),
        (float, "number"),
        (list[str], "array"),
        (dict[str, Any], "object"),
        (int | None, "integer"),
        (bool | None, "boolean"),
        (type(None), "string"),
        (inspect.Parameter.empty, "string"),
        (None, "string"),
        (object, "string"),
    ],
)
def test_resolve_json_type_maps_python_annotations(
    annotation: Any,
    expected_json_type: str,
) -> None:
    """Verifica conversão de anotações Python simples, genéricas e uniões para JSON Schema."""
    assert _resolve_json_type(annotation) == expected_json_type


def test_base_and_not_safe_command_abstract_contracts() -> None:
    """Garante que métodos abstratos levantam ``NotImplementedError`` quando não sobrescritos."""
    base = BaseCommand()
    with pytest.raises(NotImplementedError):
        base.execute()
    with pytest.raises(NotImplementedError):
        base.is_safe()
    assert base.validate(StubValidator()) is True  # type: ignore[arg-type]

    not_safe = NotSafeCommand()
    assert not_safe.is_safe() is False
    with pytest.raises(NotImplementedError):
        not_safe.validate(StubValidator())  # type: ignore[arg-type]


def test_tool_schema_generation_and_parse_errors() -> None:
    """Valida geração automática de schema via introspecção e conversão de erros no ``parse``."""

    class SampleCommand(SafeCommand):
        name = "sample"

        def __init__(self) -> None:
            super().__init__()
            self.parser.add_argument("count", type=int)

        def execute(
            self,
            state: ShellState,
            console: Console,
            count: int,
            ratio: float = 1.5,
            optional_flag: bool | None = None,
            untyped=None,
        ) -> None:
            """Resumo curto do comando de exemplo.

            Descrição longa detalhando comportamento.

            Args:
                state (ShellState): Estado.
                console (Console): Console.
                count (int): Quantidade obrigatória.
                ratio (float, optional): Fator decimal.
                optional_flag (bool | None, optional): Flag opcional.
                untyped: Parâmetro sem anotação.
            """

    cmd = SampleCommand()
    assert cmd.is_safe() is True

    schema = cmd.get_tool_schema()
    props = schema["parameters"]["properties"]

    assert schema["name"] == "sample"
    assert "Resumo curto" in schema["description"]
    assert "Descrição longa" in schema["description"]
    assert "state" not in props
    assert "console" not in props
    assert props["count"] == {"type": "integer", "description": "Quantidade obrigatória."}
    assert props["ratio"]["type"] == "number"
    assert props["optional_flag"]["type"] == "boolean"
    assert props["untyped"]["type"] == "string"
    assert schema["parameters"]["required"] == ["count"]

    assert cmd.parse(["42"]) == {"command_name": "sample", "arguments": {"count": 42}}

    with pytest.raises(ShellCLIError):
        cmd.parse(["nao_inteiro"])
