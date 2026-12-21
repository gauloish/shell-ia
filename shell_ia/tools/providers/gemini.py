"""Adaptador de provedor LLM para a API Google Gemini (``google-genai``)."""

from typing import Any

from shell_ia.core.exceptions import LLMToolingError

from .base import CommandCall, ConversationMessage, LLMProvider, ProviderResult


class GeminiProvider(LLMProvider):
    """Implementa ``LLMProvider`` utilizando o SDK oficial ``google-genai``.

    O SDK é importado sob demanda (lazy import) para evitar overhead na
    inicialização quando outro provedor está ativo.

    Attributes:
        provider_name (str): Sempre ``"gemini"``.
        model (str): Identificador do modelo Gemini utilizado.
        timeout (float): Tempo limite HTTP em segundos.
        client (Any): Instância autenticada de ``google.genai.Client``.
    """

    provider_name: str = "gemini"

    def __init__(
        self,
        api_key: str,
        model: str,
        timeout: float = 30.0,
        client: Any | None = None,
    ) -> None:
        """Inicializa o adaptador Gemini com autenticação explícita.

        Args:
            api_key (str): Chave da API Google Gemini.
            model (str): Nome do modelo (por exemplo, ``"gemini-2.5-flash"``).
            timeout (float, optional): Tempo limite HTTP em segundos. Padrão é ``30.0``.
            client (Any | None, optional): Cliente pré-instanciado (útil para testes).
                Padrão é ``None``.

        Raises:
            LLMToolingError: Se a criação do cliente SDK falhar.
        """
        from google import genai
        from google.genai import types

        self.model = model
        self.timeout = timeout
        self._types = types

        if client is not None:
            self.client = client
            return

        try:
            http_options = types.HttpOptions(timeout=int(timeout * 1000))
            self.client = genai.Client(api_key=api_key, http_options=http_options)
        except Exception as exc:
            raise LLMToolingError(f"Falha ao inicializar cliente Gemini: {exc}") from exc

    def _build_declarations(self, tool_schemas: list[dict[str, Any]]) -> list[Any]:
        """Converte schemas genéricos em ``google.genai.types.FunctionDeclaration``.

        Args:
            tool_schemas (list[dict[str, Any]]): Lista de schemas produzidos por ``BaseCommand``.

        Returns:
            list[Any]: Lista de declarações compatíveis com ``google.genai.types.Tool``.
        """
        declarations: list[Any] = []

        for schema in tool_schemas:
            parameters = schema.get("parameters") or {}
            properties = parameters.get("properties") or {}

            # Evita enviar parameters_json_schema vazio para funções sem parâmetros.
            if properties:
                declaration = self._types.FunctionDeclaration(
                    name=schema["name"],
                    description=schema.get("description", ""),
                    parameters_json_schema=parameters,
                )
            else:
                declaration = self._types.FunctionDeclaration(
                    name=schema["name"],
                    description=schema.get("description", ""),
                )

            declarations.append(declaration)

        return declarations

    def _build_contents(
        self,
        user_input: str,
        history: list[ConversationMessage] | None,
    ) -> Any:
        """Monta o payload ``contents`` multi-turno para a API Gemini.

        Args:
            user_input (str): Entrada atual do usuário.
            history (list[ConversationMessage] | None): Mensagens históricas recentes.

        Returns:
            Any: String simples quando não há histórico ou lista de ``types.Content``.
        """
        if not history:
            return user_input

        contents: list[Any] = []
        for msg in history:
            role = "model" if msg.role == "assistant" else "user"
            contents.append(
                self._types.Content(
                    role=role,
                    parts=[self._types.Part(text=msg.content)],
                )
            )

        contents.append(
            self._types.Content(
                role="user",
                parts=[self._types.Part(text=user_input)],
            )
        )
        return contents

    def generate(
        self,
        user_input: str,
        system_instruction: str,
        tool_schemas: list[dict[str, Any]],
        history: list[ConversationMessage] | None = None,
    ) -> ProviderResult:
        """Envia a solicitação ao modelo Gemini com AFC explicitamente desabilitado.

        Args:
            user_input (str): Texto livre digitado pelo usuário.
            system_instruction (str): Instrução de sistema com regras e contexto.
            tool_schemas (list[dict[str, Any]]): Schemas JSON das ferramentas disponíveis.
            history (list[ConversationMessage] | None, optional): Histórico recente da sessão.
                Padrão é ``None``.

        Returns:
            ProviderResult: Chamadas estruturadas ou texto retornado pelo modelo.

        Raises:
            LLMToolingError: Em caso de erro da API Gemini ou falha de conexão.
        """
        from google.genai.errors import APIError

        declarations = self._build_declarations(tool_schemas)
        config = self._types.GenerateContentConfig(
            system_instruction=system_instruction,
            tools=[self._types.Tool(function_declarations=declarations)],
            automatic_function_calling=self._types.AutomaticFunctionCallingConfig(disable=True),
        )
        contents = self._build_contents(user_input, history)

        try:
            response = self.client.models.generate_content(
                model=self.model,
                contents=contents,
                config=config,
            )
        except APIError as exc:
            raise LLMToolingError(f"Erro na API Gemini: {exc}") from exc
        except Exception as exc:
            raise LLMToolingError(
                f"Erro de rede/conexão durante a requisição Gemini: {exc}"
            ) from exc

        command_calls: list[CommandCall] = []
        if response.function_calls:
            for call in response.function_calls:
                if not call.name:
                    continue
                command_calls.append(
                    CommandCall(
                        command_name=call.name,
                        arguments=dict(call.args or {}),
                    )
                )

        if command_calls:
            return ProviderResult(command_calls=command_calls)

        text = response.text.strip() if isinstance(response.text, str) else None
        return ProviderResult(text=text or None)

    def summarize(self, prompt: str, system_instruction: str) -> str:
        """Gera um resumo textual puro sem declarar ferramentas ao Gemini.

        Args:
            prompt (str): Texto contendo resumo anterior e turnos a compactar.
            system_instruction (str): Diretriz de formato do resumo.

        Returns:
            str: Resumo textual produzido pelo modelo.

        Raises:
            LLMToolingError: Em caso de erro da API, rede ou resposta vazia.
        """
        from google.genai.errors import APIError

        config = self._types.GenerateContentConfig(system_instruction=system_instruction)

        try:
            response = self.client.models.generate_content(
                model=self.model,
                contents=prompt,
                config=config,
            )
        except APIError as exc:
            raise LLMToolingError(f"Erro na API Gemini ao compactar memória: {exc}") from exc
        except Exception as exc:
            raise LLMToolingError(
                f"Erro de rede/conexão durante a compactação Gemini: {exc}"
            ) from exc

        text = response.text.strip() if isinstance(response.text, str) else ""
        if not text:
            raise LLMToolingError("Resposta vazia do Gemini durante compactação de memória.")
        return text
