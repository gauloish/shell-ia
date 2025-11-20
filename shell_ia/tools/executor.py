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

        tokens = self.parser.tokenize(user_input)
        not_command = False

        if tokens:
            name = tokens[0]

            try:
                result = COMMAND_MAP[name].parse(tokens[1:])
            except Exception:
                not_command = True
        else:
            not_command = True
        
        if not_command:
            # TODO: implementar a integração com o LLM
            result = dict()

            # FIXME: Mock para o result
            pass

        name = result.get("name")
        args = result.get("args")

        cmd = COMMAND_MAP.get(name)

        if name and cmd and args:
            try:
                should_execute = True

                if not cmd.is_safe():
                    # TODO: fazer a validação com o usuário
                    # should_execute = cmd.validate(validator)
                    pass

                if should_execute:
                    cmd.execute(state, console, **args)

            except ShellIAError as e:
                print_error(console, e.message)
        else:
            # TODO: corrigir esse fluxo de execução
            pass
