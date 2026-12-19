"""Despachante central responsável por rotear, validar e executar comandos do Shell-IA."""

import inspect
from typing import Any

from rich.console import Console
from rich.markdown import Markdown

from shell_ia.core.exceptions import (
    LLMToolingError,
    LLMToolingResponse,
    ShellExit,
    ShellIAError,
)
from shell_ia.core.registry import COMMAND_MAP
from shell_ia.state import ShellState
from shell_ia.utils.format import print_error, print_response, style_text

from .llm_client import LLMClient
from .parser import CommandParser
from .validator import CommandValidator


class CommandExecutor:
    """Orquestra o fluxo de interpretação (direto vs. LLM), validação e execução de comandos.

    Attributes:
        parser (CommandParser): Parser auxiliar usado na tokenização da entrada do usuário.
    """

    def __init__(self) -> None:
        """Inicializa o parser de tokenização do executor."""
        self.parser = CommandParser()

    def execute(
        self,
        state: ShellState,
        console: Console,
        validator: CommandValidator,
        llm_client: LLMClient,
        user_input: str,
    ) -> None:
        """Processa uma linha de entrada do usuário, executando comandos diretos ou via LLM.

        Args:
            state (ShellState): Estado interno do shell.
            console (Console): Console Rich para exibição de saídas e erros.
            validator (CommandValidator): Validador interativo para comandos críticos.
            llm_client (LLMClient): Cliente de tradução de linguagem natural.
            user_input (str): Texto digitado pelo usuário no REPL.
        """
        if not user_input.strip():
            return

        result = self.check_command(user_input)
        command_calls: list[dict[str, Any]] = []
        run_llm = False

        if result is not None:
            command_name = result.get("command_name")
            arguments = result.get("arguments")

            if command_name in COMMAND_MAP:
                command_calls.append(
                    {
                        "command_name": command_name,
                        "arguments": arguments,
                    }
                )
            else:
                run_llm = True
        else:
            run_llm = True

        if run_llm:
            try:
                command_calls = llm_client.get_command_calls(user_input, state=state)
            except LLMToolingResponse as exc:
                console.print()
                print_response(
                    console,
                    title=style_text("Resposta", "bold white"),
                    message=Markdown(exc.message),
                )
                state.set_output()
            except LLMToolingError as exc:
                print_error(console, exc.message)
                state.set_output()

        for command_call in command_calls:
            self.call_command(state, console, validator, command_call)

        if state.get_output():
            state.reset_output()
            console.print()

    def call_command(
        self,
        state: ShellState,
        console: Console,
        validator: CommandValidator,
        command_call: dict[str, Any],
    ) -> None:
        """Valida permissões/argumentos e executa uma chamada individual da allow-list.

        Args:
            state (ShellState): Estado interno do shell.
            console (Console): Console Rich para impressão de resultados e erros.
            validator (CommandValidator): Validador interativo para comandos críticos.
            command_call (dict[str, Any]): Dicionário contendo ``command_name`` e ``arguments``.

        Raises:
            ShellExit: Propagada quando o usuário confirma o encerramento da sessão.
        """
        command_name = str(command_call.get("command_name", "")).strip()
        raw_arguments = command_call.get("arguments")

        command = COMMAND_MAP.get(command_name)
        if not command_name or command is None:
            print_error(
                console,
                f'O comando "{command_name or "<vazio>"}" não está disponível '
                "na lista de comandos permitidos.",
            )
            state.set_output()
            return

        arguments: dict[str, Any] = dict(raw_arguments) if isinstance(raw_arguments, dict) else {}
        arguments["state"] = state
        arguments["console"] = console

        # Valida previamente a compatibilidade dos argumentos gerados com a assinatura do comando.
        try:
            inspect.signature(command.execute).bind(**arguments)
        except TypeError as exc:
            print_error(
                console,
                f'Argumentos inválidos para o comando "{command_name}": {exc}',
            )
            state.set_output()
            return

        try:
            should_execute = True

            if not command.is_safe():
                should_execute = command.validate(validator, **arguments)
                state.set_output()

            if should_execute:
                command.execute(**arguments)
        except ShellExit:
            raise
        except ShellIAError as exc:
            print_error(console, exc.message)
            state.set_output()
        except Exception as exc:  # noqa: BLE001
            print_error(console, f'Falha inesperada ao executar "{command_name}": {exc}')
            state.set_output()

    def check_command(self, user_input: str) -> dict[str, Any] | None:
        """Verifica se a entrada corresponde integralmente à sintaxe de um comando direto.

        Args:
            user_input (str): Entrada digitada pelo usuário.

        Returns:
            dict[str, Any] | None: Dicionário com ``command_name`` e ``arguments`` caso
            o parsing seja bem-sucedido; ``None`` caso contrário.
        """
        tokens = self.parser.tokenize(user_input)
        if not tokens:
            return None

        name = tokens[0]
        command = COMMAND_MAP.get(name)
        if command is None:
            return None

        try:
            return command.parse(tokens[1:])
        except ShellIAError:
            return None
