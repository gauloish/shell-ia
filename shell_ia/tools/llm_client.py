"""Cliente de integração com a API Google Gemini para Function Calling."""

from typing import Any

from google import genai
from google.genai import types
from google.genai.errors import APIError

from shell_ia.config import Settings
from shell_ia.core.exceptions import (
    LLM_TOOLING_DEFAULT_MESSAGE,
    LLMToolingError,
    LLMToolingResponse,
)
from shell_ia.core.registry import COMMAND_MAP
from shell_ia.state import ShellState

DEFAULT_MODEL = "gemini-2.5-flash"


class LLMClient:
    """Traduz intenções em linguagem natural para chamadas estruturadas de comandos do shell.

    Constrói declarações tipadas via ``google.genai.types.FunctionDeclaration`` a partir
    dos comandos registrados em ``COMMAND_MAP`` e desabilita a execução automática de
    funções (AFC) para preservar o fluxo de validação e sandbox do Shell-IA.

    Attributes:
        model (str): Identificador do modelo Gemini utilizado nas requisições.
        tool_declarations (list[types.FunctionDeclaration]): Declarações das tools disponíveis.
        client (genai.Client | None): Instância autenticada do SDK ``google-genai``.
    """

    def __init__(self, settings: Settings | None = None) -> None:
        """Inicializa as declarações de ferramentas e o cliente da API Gemini.

        Args:
            settings (Settings | None, optional): Configurações validadas da aplicação.
                Quando omitidas, tenta inicializar ``genai.Client()`` a partir do ambiente.
        """
        self.model = settings.gemini_model if settings is not None else DEFAULT_MODEL
        self.tool_declarations: list[types.FunctionDeclaration] = self._build_tool_declarations()
        self.client: genai.Client | None = None
        self._init_error: str | None = None

        try:
            if settings is not None:
                self.client = genai.Client(api_key=settings.gemini_api_key.get_secret_value())
            else:
                self.client = genai.Client()
        except Exception as exc:  # noqa: BLE001
            self._init_error = f"{LLM_TOOLING_DEFAULT_MESSAGE}: {exc}"

    def _build_tool_declarations(self) -> list[types.FunctionDeclaration]:
        """Converte os schemas de ``COMMAND_MAP`` em ``types.FunctionDeclaration``.

        Returns:
            list[types.FunctionDeclaration]: Lista de declarações compatíveis com ``google-genai``.
        """
        declarations: list[types.FunctionDeclaration] = []

        for command in COMMAND_MAP.values():
            schema = command.get_tool_schema()
            parameters = schema.get("parameters") or {}
            properties = parameters.get("properties") or {}

            # Evita enviar parameters_json_schema vazio para funções sem parâmetros.
            if properties:
                declaration = types.FunctionDeclaration(
                    name=schema["name"],
                    description=schema.get("description", ""),
                    parameters_json_schema=parameters,
                )
            else:
                declaration = types.FunctionDeclaration(
                    name=schema["name"],
                    description=schema.get("description", ""),
                )

            declarations.append(declaration)

        return declarations

    def _build_system_instruction(self, state: ShellState | None = None) -> str:
        """Monta a instrução de sistema enviada ao modelo, incluindo contexto da sessão.

        Args:
            state (ShellState | None, optional): Estado atual do shell para contextualizar
                diretório de trabalho e sistema operacional. Padrão é ``None``.

        Returns:
            str: Instrução de sistema formatada.
        """
        base_instruction = (
            "Você é um parser de comandos de terminal seguro e eficiente. Sua única tarefa "
            "é traduzir a intenção do usuário para chamadas às funções disponíveis. "
            "NUNCA gere ou execute código arbitrário fora das funções declaradas. "
            "Se a intenção não corresponder a nenhuma função disponível, retorne apenas "
            "uma resposta curta, clara e útil em português."
        )

        if state is None:
            return base_instruction

        return (
            f"{base_instruction}\n\n"
            f"Contexto atual da sessão:\n"
            f"- Sistema operacional: {state.display_system}\n"
            f"- Diretório de trabalho atual (CWD): {state.get_display_cwd(short=False)}\n"
            f"- Diretório raiz permitido (HOME): {state.home}"
        )

    def get_command_calls(
        self,
        user_input: str,
        state: ShellState | None = None,
    ) -> list[dict[str, Any]]:
        """Traduz a entrada em linguagem natural em uma sequência de chamadas de comandos.

        Args:
            user_input (str): Solicitação em texto livre digitada pelo usuário.
            state (ShellState | None, optional): Estado atual do shell usado como contexto.
                Padrão é ``None``.

        Returns:
            list[dict[str, Any]]: Lista ordenada de dicionários contendo ``command_name``
            e ``arguments`` prontos para o ``CommandExecutor``.

        Raises:
            LLMToolingError: Se o cliente não estiver inicializado, houver erro na API
                Gemini, falha de rede ou resposta vazia.
            LLMToolingResponse: Se o modelo responder em linguagem natural sem acionar tools.
        """
        if self.client is None:
            raise LLMToolingError(self._init_error or LLM_TOOLING_DEFAULT_MESSAGE)

        config = types.GenerateContentConfig(
            system_instruction=self._build_system_instruction(state),
            tools=[types.Tool(function_declarations=self.tool_declarations)],
            automatic_function_calling=types.AutomaticFunctionCallingConfig(disable=True),
        )

        try:
            response = self.client.models.generate_content(
                model=self.model,
                contents=user_input,
                config=config,
            )
        except APIError as exc:
            raise LLMToolingError(f"Erro na API Gemini: {exc}") from exc
        except Exception as exc:
            raise LLMToolingError(f"Erro de rede/conexão durante a requisição: {exc}") from exc

        if response.function_calls:
            command_calls: list[dict[str, Any]] = []

            for command_call in response.function_calls:
                if not command_call.name:
                    continue

                command_calls.append(
                    {
                        "command_name": command_call.name,
                        "arguments": dict(command_call.args or {}),
                    }
                )

            if command_calls:
                return command_calls

        if response.text:
            raise LLMToolingResponse(response.text)

        raise LLMToolingError("Desculpe, a IA não conseguiu processar sua solicitação.")
