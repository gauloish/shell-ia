"""Despachante central responsável por rotear, validar, executar e registrar comandos."""

import inspect
from typing import Any, Literal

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
from .memory import ActionRecord, SessionMemory, render_plain_text
from .parser import CommandParser
from .validator import CommandValidator


class CommandExecutor:
    """Orquestra o fluxo de interpretação (direto vs. LLM), validação, execução e memória.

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
        memory: SessionMemory | None = None,
    ) -> None:
        """Processa uma linha de entrada do usuário, executando comandos diretos ou via LLM.

        Quando ``memory`` é fornecida, tanto comandos diretos quanto execuções do agente
        (incluindo saídas limpas truncadas, rejeições e erros) são registrados na sessão.

        Args:
            state (ShellState): Estado interno do shell.
            console (Console): Console Rich para exibição de saídas e erros.
            validator (CommandValidator): Validador interativo para comandos críticos.
            llm_client (LLMClient): Cliente de tradução de linguagem natural.
            user_input (str): Texto digitado pelo usuário no REPL.
            memory (SessionMemory | None, optional): Memória da sessão para leitura de
                contexto e gravação do turno executado. Padrão é ``None``.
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

        source: Literal["direct", "llm"] = "llm" if run_llm else "direct"
        assistant_text: str | None = None
        recorded_actions: list[ActionRecord] = []

        if run_llm:
            try:
                if memory is not None:
                    command_calls = llm_client.get_command_calls(
                        user_input,
                        state=state,
                        memory=memory,
                    )
                else:
                    command_calls = llm_client.get_command_calls(user_input, state=state)
            except LLMToolingResponse as exc:
                assistant_text = exc.message
                console.print()
                print_response(
                    console,
                    title=style_text("Resposta", "bold white"),
                    message=Markdown(exc.message),
                )
                state.set_output()
            except LLMToolingError as exc:
                assistant_text = f"Erro do agente: {exc.message}"
                print_error(console, exc.message)
                state.set_output()

        for command_call in command_calls:
            action = self.call_command(state, console, validator, command_call)
            recorded_actions.append(action)

        if memory is not None and (recorded_actions or assistant_text is not None):
            memory.record_turn(
                source=source,
                user_input=user_input,
                actions=recorded_actions,
                assistant_text=assistant_text,
            )

        if state.get_output():
            state.reset_output()
            console.print()

    def call_command(
        self,
        state: ShellState,
        console: Console,
        validator: CommandValidator,
        command_call: dict[str, Any],
    ) -> ActionRecord:
        """Valida permissões/argumentos, executa uma chamada da allow-list e retorna seu registro.

        Args:
            state (ShellState): Estado interno do shell.
            console (Console): Console Rich para impressão de resultados e erros.
            validator (CommandValidator): Validador interativo para comandos críticos.
            command_call (dict[str, Any]): Dicionário contendo ``command_name`` e ``arguments``.

        Returns:
            ActionRecord: Registro estruturado contendo comando, argumentos, status e saída.

        Raises:
            ShellExit: Propagada quando o usuário confirma o encerramento da sessão.
        """
        command_name = str(command_call.get("command_name", "")).strip()
        raw_arguments = command_call.get("arguments")
        public_arguments: dict[str, Any] = (
            dict(raw_arguments) if isinstance(raw_arguments, dict) else {}
        )

        command = COMMAND_MAP.get(command_name)
        if not command_name or command is None:
            error_msg = (
                f'O comando "{command_name or "<vazio>"}" não está disponível '
                "na lista de comandos permitidos."
            )
            print_error(console, error_msg)
            state.set_output()
            return ActionRecord(
                command_name=command_name or "<vazio>",
                arguments=public_arguments,
                status="error",
                error=error_msg,
            )

        arguments: dict[str, Any] = dict(public_arguments)
        arguments["state"] = state
        arguments["console"] = console

        # Valida previamente a compatibilidade dos argumentos gerados com a assinatura do comando.
        try:
            inspect.signature(command.execute).bind(**arguments)
        except TypeError as exc:
            error_msg = f'Argumentos inválidos para o comando "{command_name}": {exc}'
            print_error(console, error_msg)
            state.set_output()
            return ActionRecord(
                command_name=command_name,
                arguments=public_arguments,
                status="error",
                error=error_msg,
            )

        state.start_output_capture()
        try:
            should_execute = True

            if not command.is_safe():
                should_execute = command.validate(validator, **arguments)
                state.set_output()

            if not should_execute:
                state.consume_captured_outputs()
                return ActionRecord(
                    command_name=command_name,
                    arguments=public_arguments,
                    status="rejected",
                )

            command.execute(**arguments)
            captured = state.consume_captured_outputs()
            plain_output = "\n\n".join(
                text for item in captured if (text := render_plain_text(item))
            )
            return ActionRecord(
                command_name=command_name,
                arguments=public_arguments,
                status="executed",
                output_excerpt=plain_output,
            )
        except ShellExit:
            state.consume_captured_outputs()
            raise
        except ShellIAError as exc:
            state.consume_captured_outputs()
            print_error(console, exc.message)
            state.set_output()
            return ActionRecord(
                command_name=command_name,
                arguments=public_arguments,
                status="error",
                error=exc.message,
            )
        except Exception as exc:  # noqa: BLE001
            state.consume_captured_outputs()
            error_msg = f'Falha inesperada ao executar "{command_name}": {exc}'
            print_error(console, error_msg)
            state.set_output()
            return ActionRecord(
                command_name=command_name,
                arguments=public_arguments,
                status="error",
                error=error_msg,
            )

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
