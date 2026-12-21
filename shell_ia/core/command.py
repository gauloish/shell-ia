"""Classes base para definição, parsing e geração de schema dos comandos do Shell-IA."""

import inspect
import types
from typing import Any, Union, get_args, get_origin

from docstring_parser import parse

from shell_ia.core.exceptions import ShellCLIError
from shell_ia.tools.parser import CommandParser
from shell_ia.tools.validator import CommandValidator

_PYTHON_TO_JSON_TYPE: dict[type[Any], str] = {
    str: "string",
    int: "integer",
    bool: "boolean",
    float: "number",
    list: "array",
    dict: "object",
}


def _resolve_json_type(annotation: Any) -> str:
    """Converte uma anotação de tipo Python para o tipo JSON Schema correspondente.

    Suporta tipos primitivos, ``Optional[T]``, uniões PEP 604 (``T | None``) e
    parâmetros sem anotação (fallback para ``"string"``).

    Args:
        annotation (Any): Anotação de tipo extraída de ``inspect.Parameter.annotation``.

    Returns:
        str: Nome do tipo JSON Schema (``"string"``, ``"integer"``, ``"boolean"``,
        ``"number"``, ``"array"`` ou ``"object"``).
    """
    if annotation is inspect.Parameter.empty or annotation is None:
        return "string"

    if isinstance(annotation, type) and annotation in _PYTHON_TO_JSON_TYPE:
        return _PYTHON_TO_JSON_TYPE[annotation]

    origin = get_origin(annotation)
    if origin in (Union, types.UnionType):
        non_none_args = [arg for arg in get_args(annotation) if arg is not type(None)]
        if non_none_args:
            return _resolve_json_type(non_none_args[0])
        return "string"

    if origin in _PYTHON_TO_JSON_TYPE:
        return _PYTHON_TO_JSON_TYPE[origin]

    return "string"


class BaseCommand:
    """Classe base abstrata para todos os comandos registrados no Shell-IA.

    Attributes:
        name (str): Nome único do comando utilizado tanto no modo CLI quanto como tool do LLM.
        category (str): Categoria funcional exibida na listagem do comando ``help``.
        parser (CommandParser): Parser de argumentos para o modo de comando direto.
    """

    name: str = "default_command_name"
    category: str = "Geral"

    def __init__(self) -> None:
        """Inicializa o parser padrão do comando."""
        self.parser = CommandParser(prog=self.name)

    def execute(self, *args: Any, **kwargs: Any) -> None:
        """Executa a operação principal do comando.

        Deve ser sobrescrito por todas as subclasses concretas.

        Raises:
            NotImplementedError: Sempre lançada na classe base.
        """
        raise NotImplementedError

    def get_tool_schema(self) -> dict[str, Any]:
        """Gera automaticamente o schema de ferramenta para o LLM via introspecção de ``execute``.

        Inspeciona assinatura, tipos e docstring Google Style do método ``execute()``,
        ignorando os parâmetros de infraestrutura ``state`` e ``console``.

        Returns:
            dict[str, Any]: Dicionário contendo ``name``, ``description`` e ``parameters``
            em formato JSON Schema.
        """
        sig = inspect.signature(self.execute)
        docstring = inspect.getdoc(self.execute) or ""
        parsed_docstring = parse(docstring)

        description_parts = [
            part.strip()
            for part in (parsed_docstring.short_description, parsed_docstring.long_description)
            if part and part.strip()
        ]
        description = "\n\n".join(description_parts)

        parameters_schema: dict[str, dict[str, str]] = {}
        required_params: list[str] = []

        params_doc_map = {param.arg_name: param for param in parsed_docstring.params}

        for param in sig.parameters.values():
            if param.name in ("state", "console"):
                continue

            param_doc = params_doc_map.get(param.name)
            param_type = _resolve_json_type(param.annotation)

            parameters_schema[param.name] = {
                "type": param_type,
                "description": (param_doc.description or "").strip() if param_doc else "",
            }

            if param.default is inspect.Parameter.empty:
                required_params.append(param.name)

        return {
            "name": self.name,
            "description": description,
            "parameters": {
                "type": "object",
                "properties": parameters_schema,
                "required": required_params,
            },
        }

    def parse(self, tokens: list[str]) -> dict[str, Any]:
        """Analisa tokens da entrada direta do usuário segundo a sintaxe do comando.

        Args:
            tokens (list[str]): Lista de argumentos posteriores ao nome do comando.

        Returns:
            dict[str, Any]: Dicionário com ``command_name`` e ``arguments`` extraídos.

        Raises:
            ShellCLIError: Se os tokens não corresponderem à sintaxe válida do comando.
        """
        try:
            parsed_args = self.parser.parse_args(tokens)
        except (ShellCLIError, ValueError, TypeError, SystemExit) as exc:
            raise ShellCLIError() from exc

        return {
            "command_name": self.name,
            "arguments": vars(parsed_args),
        }

    def is_safe(self) -> bool:
        """Indica se o comando executa apenas operações seguras (somente leitura).

        Returns:
            bool: ``True`` para comandos somente leitura; ``False`` para comandos críticos.

        Raises:
            NotImplementedError: Sempre lançada na classe base.
        """
        raise NotImplementedError

    def validate(self, validator: CommandValidator, *args: Any, **kwargs: Any) -> bool:
        """Solicita confirmação ao usuário antes de executar comandos críticos.

        Args:
            validator (CommandValidator): Validador interativo do REPL.
            *args (Any): Argumentos posicionais repassados pelo executor.
            **kwargs (Any): Argumentos nomeados do comando (incluindo ``state`` e ``console``).

        Returns:
            bool: ``True`` se a execução estiver autorizada; ``False`` se cancelada.
        """
        return True


class SafeCommand(BaseCommand):
    """Classe base para comandos seguros (somente leitura ou controle de sessão sem escrita)."""

    def __init__(self) -> None:
        """Inicializa o comando seguro."""
        super().__init__()

    def is_safe(self) -> bool:
        """Retorna ``True``, indicando que o comando não exige confirmação prévia.

        Returns:
            bool: Sempre ``True``.
        """
        return True


class NotSafeCommand(BaseCommand):
    """Classe base para comandos críticos que modificam arquivos, processos ou a sessão."""

    def __init__(self) -> None:
        """Inicializa o comando crítico."""
        super().__init__()

    def is_safe(self) -> bool:
        """Retorna ``False``, exigindo validação interativa antes da execução.

        Returns:
            bool: Sempre ``False``.
        """
        return False

    def validate(self, validator: CommandValidator, *args: Any, **kwargs: Any) -> bool:
        """Valida explicitamente com o usuário os parâmetros da operação crítica.

        Deve ser implementado por todas as subclasses de ``NotSafeCommand``.

        Raises:
            NotImplementedError: Sempre lançada na classe base.
        """
        raise NotImplementedError
