import inspect
from docstring_parser import parse
from typing import List, Dict, Any

from shell_ia.tools.validator import CommandValidator
from shell_ia.tools.parser import CommandParser
from shell_ia.core.exceptions import ShellCLIError


class BaseCommand:
    """Classe base para todos os comandos do Shell-IA.
    """

    name = "default_command_name"

    def __init__(self):
        """Este método deve ser sobrescrito por cada comando filho
        para criar seus próprios parsers.
        """
        self.parser = CommandParser()

    def execute(self, *args, **kwargs):
        """Este método  deve ser sobrescrito por cada comando filho.
        """
        raise NotImplementedError

    def get_tool_schema(self) -> Dict[str, Any]:
        """Gera automaticamente o JSON Schema para o LLM lendo a assinatura do
        método e a docstring do método 'execute()'.

        Returns:
            dict: JSON Schema para o LLM.
        """

        sig = inspect.signature(self.execute)
        docstring = inspect.getdoc(self.execute)
        parsed_docstring = parse(docstring or "")

        parameters_schema = {}
        required_params = []

        type_mapping = {
            "str": "string",
            "int": "integer",
            "bool": "boolean",
            "float": "number",
        }

        params_name_mapping = {
            param.arg_name: param for param in parsed_docstring.params
        }

        for param in sig.parameters.values():
            if param.name in ["state", "console"]:
                continue

            name = param.name
            param_doc = params_name_mapping.get(name, None)
            param_type = type_mapping.get(param.annotation.__name__, "string")

            parameters_schema[name] = {
                "type": param_type,
                "description": param_doc.description if param_doc else ""
            }

            if param.default is inspect.Parameter.empty:
                required_params.append(name)

        tool_schema = {
            "type": "function",
            "function": {
                "name": self.name,
                "description": parsed_docstring.description,
                "parameters": {
                    "type": "object",
                    "properties": parameters_schema,
                    "required": required_params
                }
            }
        }

        return tool_schema
    
    def parse(self, tokens: List[str]) -> Dict[str, Any]:
        """Faz o parsing dos tokens de entrada do usuário com a sintaxe do
        comando e retorna os argumentos corretamente separados.

        Args:
            tokens (List[str]): tokens de entrada do usuário.

        Raises:
            ShellCLIError: Lançada caso não seja possível fazer
            o parsing da entrada do usuário para o comando.

        Returns:
            Dict[str, Any]: Argumentos para a execução do comando.
        """
        try:
            result = {
                "command_name": self.name,
                "arguments": vars(self.parser.parse_args(tokens)),
            }

        except Exception:
            raise ShellCLIError()

        return result

    def is_safe(self) -> bool:
        """Esse método deve ser sobrescrito pelas classes abaixo.
        """
        raise NotImplementedError

    def validate(self, validator: CommandValidator, *args, **kwargs) -> bool:
        return True


class SafeCommand(BaseCommand):
    """Classe base para todos os comandos seguros do Shell-IA, ou seja, todos
    os comandos que fazem apenas leituras de dados do sistema operacional.
    """

    def __init__(self):
        super().__init__()
    
    def is_safe(self) -> bool:
        """Indica que o comando implementado é seguro contra escritas ao
        sistema operacional.

        Returns:
            bool: Retorna True, pois a classe é para comandos seguros.
        """
        return True


class NotSafeCommand(BaseCommand):
    """Classe base para todos os comandos não seguros do Shell-IA, ou seja, todos
    os comandos que fazem escritas e deleções de dados/processos do sistema operacional.
    """

    def __init__(self):
        super().__init__()
    
    def is_safe(self) -> bool:
        """Indica que o comando implementado não é seguro, pois executa
        escritas e deleções de dados/processos do sistema operacional.

        Returns:
            bool: Retorna False, pois a classe é para comandos não seguros.
        """
        return False

    def validate(self, validator: CommandValidator, *args, **kwargs) -> bool:
        """Esse método deve ser implementado por cada comando filho.
        """
        raise NotImplementedError
