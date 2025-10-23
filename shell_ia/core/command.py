import inspect
from docstring_parser import parse


class BaseCommand:
    """Classe base para todos os comandos do shell-ia.
    """

    name = "default_command_name"

    def execute(self, *args, **kwargs):
        """Este método  deve ser sobrescrito por cada comando filho.
        """
        raise NotImplementedError

    def get_tool_schema(self) -> dict:
        """Gera automaticamente o JSON Schema para o LLM lendo a assinatura do
        método e a docstring do método 'execute()'.

        Returns:
            dict: JSON Schema para o LLM
        """

        sig = inspect.signature(self.execute)
        docstring = inspect.getdoc(self.execute)
        parsed_docstring = parse(docstring)

        parameters_schema = {}
        required_params = []

        type_mapping = {
            "str": "string",
            "int": "integer",
            "bool": "boolean",
            "float": "number"
        }

        params_name_mapping = {
            param.arg_name: param for param in parsed_docstring.params
        }

        for param in sig.parameters.values():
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
