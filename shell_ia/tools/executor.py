from typing import Dict, Union, Any
from rich.console import Console

from shell_ia.state import ShellState
from shell_ia.utils.format import print_error

from .validator import CommandValidator
from .parser import CommandParser
from shell_ia.core.exceptions import (
    ShellIAError,
    ShellExitError,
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
                user_input: str):
        """Gerenciar o fluxo de execução do shell.

        Args:
            state (ShellState): Variável que gerencia o estado interno do shell.
            console (Console): Console que irá imprimir as saídas dos comandos do shell.
            validator (CommandValidator): Validador das entradas dos usuários.
            user_input (str): Entrada do usuário.
        """

        result = self.check_command(user_input)
        run_llm = False

        if result:
            name = result.get("name")
            args = result.get("args")

            cmd = COMMAND_MAP.get(name)

            if name and cmd:
                if not args:
                    args = {}
                
                args["state"] = state
                args["console"] = console

                try:
                    should_execute = True

                    if not cmd.is_safe():
                        should_execute = cmd.validate(validator, **args)
                        state.set_output()

                    if should_execute:
                        cmd.execute(**args)
                    
                except ShellExitError as e:
                    raise e

                except ShellIAError as e:
                    print_error(console, e.message)
                    state.set_output()
                
                # except Exception:
                #     pass
            else:
                run_llm = True
        else:
            run_llm = True
        
        # TODO: implementar o fluxo de execução do LLM
        if run_llm:
            # NOTE: Tratar a exceção ShellExitError separadamente e lançar ela novamente para sair do shell.
            pass
            
        if state.get_output():
            state.reset_output()
            console.print()
    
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
            name = tokens[0]

            try:
                result = COMMAND_MAP[name].parse(tokens[1:])
            except Exception:
                return None

        return result
