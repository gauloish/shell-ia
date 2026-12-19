"""Testes unitários para parser, buffer, schemas de comandos, LLMClient e executor."""

from types import SimpleNamespace
from typing import Any

import pytest
from google.genai import types
from rich.console import Console

from shell_ia.config import Settings
from shell_ia.core.command import SafeCommand
from shell_ia.core.exceptions import LLMToolingError, LLMToolingResponse, ShellCLIError
from shell_ia.core.registry import COMMAND_MAP
from shell_ia.state import ShellState
from shell_ia.tools.buffer import OutputBuffer
from shell_ia.tools.executor import CommandExecutor
from shell_ia.tools.llm_client import LLMClient
from shell_ia.tools.parser import CommandParser
from shell_ia.tools.validator import CommandValidator


def test_command_parser_raises_shell_cli_error_instead_of_system_exit() -> None:
    """Regressão: argumentos não reconhecidos não podem encerrar o processo com ``SystemExit``."""
    parser = CommandParser(prog="ls")
    parser.add_argument("path", nargs="?", default=".", type=str)

    with pytest.raises(ShellCLIError):
        parser.parse_args(["todos", "os", "arquivos", "grandes"])


def test_output_buffer_prints_in_fifo_order(
    sandbox_state: ShellState,
    recording_console: Console,
) -> None:
    """Regressão: ``OutputBuffer`` deve imprimir saídas na mesma ordem em que foram inseridas."""
    buffer = OutputBuffer()
    buffer.insert("PRIMEIRO")
    buffer.insert("SEGUNDO")
    buffer.insert("TERCEIRO")

    buffer.print(sandbox_state, recording_console)
    output = recording_console.export_text()

    assert output.index("PRIMEIRO") < output.index("SEGUNDO") < output.index("TERCEIRO")


def test_tool_schema_handles_optional_and_unannotated_parameters() -> None:
    """Garante que ``get_tool_schema`` não falha com ``Optional`` ou parâmetros sem anotação."""

    class SampleCommand(SafeCommand):
        name = "sample"

        def execute(
            self,
            state: ShellState,
            console: Console,
            required_int: int,
            optional_flag: bool | None = None,
            untyped=None,
        ) -> None:
            """Comando de exemplo para testar geração de schema.

            Args:
                state (ShellState): Estado.
                console (Console): Console.
                required_int (int): Número obrigatório.
                optional_flag (bool | None, optional): Flag opcional.
                untyped: Parâmetro sem anotação.
            """

    schema = SampleCommand().get_tool_schema()
    props = schema["parameters"]["properties"]

    assert schema["name"] == "sample"
    assert props["required_int"]["type"] == "integer"
    assert props["optional_flag"]["type"] == "boolean"
    assert props["untyped"]["type"] == "string"
    assert schema["parameters"]["required"] == ["required_int"]


def test_llm_client_builds_valid_google_genai_declarations_for_all_commands(
    test_settings: Settings,
) -> None:
    """Verifica compatibilidade de todos os comandos registrados (incluindo ``kill``) com o SDK."""
    assert "kill" in COMMAND_MAP

    client = LLMClient(settings=test_settings)
    declared_names = {decl.name for decl in client.tool_declarations}

    assert declared_names == set(COMMAND_MAP.keys())

    # Valida que o objeto GenerateContentConfig aceita integralmente todas as tools no Pydantic.
    config = types.GenerateContentConfig(
        system_instruction="teste",
        tools=[types.Tool(function_declarations=client.tool_declarations)],
        automatic_function_calling=types.AutomaticFunctionCallingConfig(disable=True),
    )
    assert config.tools is not None
    assert len(config.tools) == 1


def test_llm_client_returns_function_calls_and_handles_none_args(
    test_settings: Settings,
    sandbox_state: ShellState,
) -> None:
    """Testa tradução de resposta do SDK com ``function_calls`` e ``args=None``."""
    client = LLMClient(settings=test_settings)

    fake_response = SimpleNamespace(
        function_calls=[
            SimpleNamespace(name="pwd", args=None),
            SimpleNamespace(name="ls", args={"path": ".", "detailed": True}),
        ],
        text=None,
    )

    captured_kwargs: dict[str, Any] = {}

    def fake_generate_content(**kwargs: Any) -> Any:
        captured_kwargs.update(kwargs)
        return fake_response

    client.client = SimpleNamespace(models=SimpleNamespace(generate_content=fake_generate_content))  # type: ignore[assignment]

    calls = client.get_command_calls("liste tudo aqui", state=sandbox_state)

    assert calls == [
        {"command_name": "pwd", "arguments": {}},
        {"command_name": "ls", "arguments": {"path": ".", "detailed": True}},
    ]
    assert captured_kwargs["model"] == test_settings.gemini_model
    assert str(sandbox_state.cwd) in captured_kwargs["config"].system_instruction


def test_llm_client_raises_error_when_uninitialized(test_settings: Settings) -> None:
    """Garante que ``get_command_calls`` não retorna lista vazia silenciosamente sem cliente."""
    client = LLMClient(settings=test_settings)
    client.client = None

    with pytest.raises(LLMToolingError):
        client.get_command_calls("oi")


def test_executor_routes_natural_language_starting_with_command_name_to_llm(
    sandbox_state: ShellState,
    recording_console: Console,
) -> None:
    """Frases iniciando com um comando conhecido mas com sintaxe livre devem ir ao LLM."""
    executor = CommandExecutor()
    validator = CommandValidator()
    received_prompts: list[str] = []

    class FakeLLMClient:
        def get_command_calls(
            self, user_input: str, state: ShellState | None = None
        ) -> list[dict[str, Any]]:
            received_prompts.append(user_input)
            return [{"command_name": "pwd", "arguments": {}}]

    executor.execute(
        sandbox_state,
        recording_console,
        validator,
        FakeLLMClient(),  # type: ignore[arg-type]
        "ls todos os arquivos maiores que 10mb",
    )

    assert received_prompts == ["ls todos os arquivos maiores que 10mb"]
    assert str(sandbox_state.home) in recording_console.export_text()


def test_executor_handles_hallucinated_args_unknown_command_and_markup_response(
    sandbox_state: ShellState,
    recording_console: Console,
) -> None:
    """Garante robustez contra argumentos inválidos, comandos fora da allow-list e colchetes."""
    executor = CommandExecutor()
    validator = CommandValidator()

    # 1. Argumento inexistente gerado pelo LLM não deve derrubar o shell.
    executor.call_command(
        sandbox_state,
        recording_console,
        validator,
        {"command_name": "pwd", "arguments": {"parametro_inexistente": 123}},
    )
    assert "Argumentos inválidos" in recording_console.export_text()

    # 2. Comando fora da allow-list gera mensagem de erro clara.
    executor.call_command(
        sandbox_state,
        recording_console,
        validator,
        {"command_name": "bash", "arguments": {}},
    )
    assert "não está disponível" in recording_console.export_text()

    # 3. Resposta textual com colchetes não deve gerar MarkupError do Rich.
    class MarkupLLMClient:
        def get_command_calls(
            self, user_input: str, state: ShellState | None = None
        ) -> list[dict[str, Any]]:
            raise LLMToolingResponse("Use [comando] ou [/tag_invalida] com cuidado.")

    executor.execute(
        sandbox_state,
        recording_console,
        validator,
        MarkupLLMClient(),  # type: ignore[arg-type]
        "como funciona isso?",
    )
    assert "[comando]" in recording_console.export_text()


def test_validator_cancels_cleanly_on_keyboard_interrupt(
    recording_console: Console,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """``Ctrl+C`` durante confirmação deve retornar ``False`` em vez de fechar o shell."""
    validator = CommandValidator()

    def raise_interrupt(*args: Any, **kwargs: Any) -> str:
        raise KeyboardInterrupt

    monkeypatch.setattr(validator.session, "prompt", raise_interrupt)

    assert validator.validate(recording_console, "Confirmar?") is False
