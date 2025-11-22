from typing import Dict, Union, Any
from rich.console import Console

from shell_ia.state import ShellState
from shell_ia.utils.format import (
    style_text,
    print_response,
    print_error,
)

from .validator import CommandValidator
from .parser import CommandParser
from .llm_client import LLMClient
from shell_ia.core.exceptions import (
    ShellIAError,
    ShellExit,
    LLMToolingError,
    LLMToolingResponse,
)
from shell_ia.core.registry import COMMAND_MAP


class CommandExecutor:
    """Classe que implementa o executor do shell. Ele gerencia o fluxo de execução básico
    do shell, redirecionando a entrada do usuário ao LLM e executando os comandos correspondentes.
    Além disso, o executor realiza as validações e verificações iniciais de segurança.
    """
    def __init__(self):
        """Cria o parser inicial que irá tokenizar a entrada do usuário.
        """
        self.parser = CommandParser()
    
    def execute(self,
                state: ShellState,
                console: Console,
                validator: CommandValidator,
                llm_client: LLMClient,
                user_input: str):
        """Gerenciar o fluxo de execução do shell.

        Args:
            state (ShellState): Variável que gerencia o estado interno do shell.
            console (Console): Console que irá imprimir as saídas dos comandos do shell.
            validator (CommandValidator): Validador das entradas dos usuários.
            llm_client (LLMClient): Cliente LLM que irá interpretar a intenção do usuário
                em comandos do shell.
            user_input (str): Entrada do usuário.
        """

        if user_input.strip() == "":
            return

        result = self.check_command(user_input)
        command_calls = []
        run_llm = False

        if result:
            command_name = result.get("command_name")
            arguments = result.get("arguments")

            if command_name in COMMAND_MAP.keys():
                command_calls.append({
                    "command_name": command_name,
                    "arguments": arguments
                })

            else:
                run_llm = True
        else:
            run_llm = True
        
        if run_llm:
            try:
                command_calls = llm_client.get_command_calls(user_input)
            
            except LLMToolingResponse as e:
                console.print()
                print_response(
                    console,
                    title=style_text("Resposta", "bold white"),
                    message=e.message
                )
                state.set_output()

            except LLMToolingError as e:
                print_error(console, e.message)
                state.set_output()

        for command_call in command_calls:
            self.call_command(state, console, validator, command_call)
            
        if state.get_output():
            state.reset_output()
            console.print()
        
    def call_command(self,
                     state: ShellState,
                     console: Console,
                     validator: CommandValidator,
                     command_call: Dict[str, Any]):
        """Faz a chamada dos comandos e trata quaisquer erros lançados.

        Args:
            state (ShellState): Variável que gerencia o estado interno do shell.
            console (Console): Console que irá imprimir as saídas dos comandos.
            validator (CommandValidator): Objeto que irá validar as entradas do usuário.
            command_call (Dict[str, Any]): Variável com as informações para as chamadas
                dos comandos do shell.

        Raises:
            e: Lançada quando o usuário deseja fechar o shell.
        """
        command_name = command_call.get("command_name", "")
        arguments = command_call.get("arguments")

        command = COMMAND_MAP.get(command_name)

        if command_name and command:
            if not arguments:
                arguments = {}
            
            arguments["state"] = state
            arguments["console"] = console

            try:
                should_execute = True

                if not command.is_safe():
                    should_execute = command.validate(validator, **arguments)
                    state.set_output()

                if should_execute:
                    command.execute(**arguments)
                
            except ShellExit as e:
                raise e

            except ShellIAError as e:
                print_error(console, e.message)
                state.set_output()
            
            # TODO: descomentar quando o shell estiver pronto.
            # except Exception:
            #     pass
    
    def check_command(self, user_input: str) -> Union[Dict[str, Any], None]:
        """Verifica se a entrada do usuário corresponde à sintaxe de
        algum comando puro do pshell.

        Args:
            user_input (str): Entrada do usuário.

        Returns:
            Union[Dict[str, Any], None]: Os argumentos do comando, caso a entrada
            do usuário corresponda a tal comando. Caso contrário, retorna None.
        """
        tokens = self.parser.tokenize(user_input)

        if tokens:
            try:
                name = tokens[0]

                result = COMMAND_MAP[name].parse(tokens[1:])
            except Exception:
                return None
        else:
            return None

        return result
