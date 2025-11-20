from typing import Dict, Union, Any
from rich.console import Console

from shell_ia.state import ShellState
from shell_ia.utils.format import print_error

from .validator import CommandValidator
from .parser import CommandParser
from shell_ia.core.exceptions import ShellIAError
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
    
    # TODO: documentar esse método
    def execute(self,
                state: ShellState,
                console: Console,
                validator: CommandValidator,
                user_input: str):

        result = self.check_command(user_input)

        if result:
            name = result.get("name")
            args = result.get("args")

            cmd = COMMAND_MAP.get(name)

            if name and cmd:
                try:
                    should_execute = True

                    if not cmd.is_safe():
                        # TODO: fazer a validação com o usuário
                        # should_execute = cmd.validate(validator)
                        pass

                    if should_execute:
                        if args:
                            cmd.execute(state, console, **args)
                        else:
                            cmd.execute(state, console)

                except ShellIAError as e:
                    print_error(console, e.message)
            else:
                # TODO: corrigir esse fluxo de execução
                pass
    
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
