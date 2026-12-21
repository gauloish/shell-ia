"""Adaptador de provedor LLM para a API OpenAI e endpoints compatíveis (``openai``)."""

import json
from typing import Any

from shell_ia.core.exceptions import LLMToolingError

from .base import CommandCall, ConversationMessage, LLMProvider, ProviderResult


class OpenAIProvider(LLMProvider):
    """Implementa ``LLMProvider`` utilizando o SDK oficial ``openai``.

    Suporta a API oficial da OpenAI e qualquer endpoint compatível com o contrato
    Chat Completions (como Ollama local, OpenRouter ou Groq) por meio de ``base_url``.

    Attributes:
        provider_name (str): Sempre ``"openai"``.
        model (str): Identificador do modelo OpenAI ou compatível.
        base_url (str | None): URL base customizada quando configurada.
        max_tokens (int): Limite máximo de tokens de resposta.
        timeout (float): Tempo limite HTTP em segundos.
        client (Any): Instância autenticada de ``openai.OpenAI``.
    """

    provider_name: str = "openai"

    def __init__(
        self,
        api_key: str | None,
        model: str,
        base_url: str | None = None,
        max_tokens: int = 1024,
        timeout: float = 30.0,
        client: Any | None = None,
    ) -> None:
        """Inicializa o adaptador OpenAI com importação sob demanda do SDK.

        Args:
            api_key (str | None): Chave da API OpenAI. Pode ser ``None`` quando ``base_url``
                aponta para servidor local sem autenticação.
            model (str): Nome do modelo (por exemplo, ``"gpt-4o-mini"``).
            base_url (str | None, optional): URL base customizada para endpoints compatíveis.
                Padrão é ``None``.
            max_tokens (int, optional): Limite máximo de tokens gerados. Padrão é ``1024``.
            timeout (float, optional): Tempo limite HTTP em segundos. Padrão é ``30.0``.
            client (Any | None, optional): Cliente pré-instanciado (útil para testes).
                Padrão é ``None``.

        Raises:
            LLMToolingError: Se a inicialização do cliente OpenAI falhar.
        """
        self.model = model
        self.base_url = base_url
        self.max_tokens = max_tokens
        self.timeout = timeout

        if client is not None:
            self.client = client
            return

        from openai import OpenAI

        # Servidores OpenAI-compatible locais (ex.: Ollama) exigem string não vazia no SDK.
        effective_api_key = api_key or "not-needed"

        try:
            self.client = OpenAI(
                api_key=effective_api_key,
                base_url=base_url,
                timeout=timeout,
            )
        except Exception as exc:
            raise LLMToolingError(f"Falha ao inicializar cliente OpenAI: {exc}") from exc

    def _build_tools(self, tool_schemas: list[dict[str, Any]]) -> list[dict[str, Any]]:
        """Converte schemas genéricos para o formato de ``tools`` do Chat Completions.

        Args:
            tool_schemas (list[dict[str, Any]]): Schemas JSON produzidos por ``BaseCommand``.

        Returns:
            list[dict[str, Any]]: Lista de definições no formato OpenAI ``type="function"``.
        """
        tools: list[dict[str, Any]] = []

        for schema in tool_schemas:
            parameters = schema.get("parameters") or {
                "type": "object",
                "properties": {},
                "required": [],
            }
            tools.append(
                {
                    "type": "function",
                    "function": {
                        "name": schema["name"],
                        "description": schema.get("description", ""),
                        "parameters": parameters,
                    },
                }
            )

        return tools

    def _parse_arguments(self, command_name: str, raw_arguments: str | None) -> dict[str, Any]:
        """Desserializa a string JSON de argumentos retornada por um ``tool_call``.

        Args:
            command_name (str): Nome do comando associado à chamada.
            raw_arguments (str | None): Payload JSON serializado retornado pelo modelo.

        Returns:
            dict[str, Any]: Dicionário de argumentos validado.

        Raises:
            LLMToolingError: Se o JSON estiver malformado ou não representar um objeto.
        """
        if not raw_arguments or not raw_arguments.strip():
            return {}

        try:
            parsed = json.loads(raw_arguments)
        except json.JSONDecodeError as exc:
            raise LLMToolingError(
                f'Argumentos JSON inválidos retornados pela OpenAI para "{command_name}": {exc}'
            ) from exc

        if not isinstance(parsed, dict):
            raise LLMToolingError(
                f'Formato inesperado de argumentos retornados pela OpenAI para "{command_name}".'
            )

        return parsed

    def generate(
        self,
        user_input: str,
        system_instruction: str,
        tool_schemas: list[dict[str, Any]],
        history: list[ConversationMessage] | None = None,
    ) -> ProviderResult:
        """Envia a solicitação ao endpoint Chat Completions da OpenAI.

        Args:
            user_input (str): Texto livre digitado pelo usuário.
            system_instruction (str): Instrução de sistema com regras e contexto.
            tool_schemas (list[dict[str, Any]]): Schemas JSON das ferramentas disponíveis.
            history (list[ConversationMessage] | None, optional): Histórico recente da sessão.
                Padrão é ``None``.

        Returns:
            ProviderResult: Chamadas estruturadas ou texto retornado pelo modelo.

        Raises:
            LLMToolingError: Em caso de erro da API OpenAI, rede ou JSON inválido.
        """
        from openai import APIError

        tools = self._build_tools(tool_schemas)
        messages: list[dict[str, str]] = [{"role": "system", "content": system_instruction}]
        if history:
            messages.extend({"role": msg.role, "content": msg.content} for msg in history)
        messages.append({"role": "user", "content": user_input})

        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=messages,
                tools=tools,
                tool_choice="auto",
                max_tokens=self.max_tokens,
            )
        except APIError as exc:
            raise LLMToolingError(f"Erro na API OpenAI: {exc}") from exc
        except Exception as exc:
            raise LLMToolingError(
                f"Erro de rede/conexão durante a requisição OpenAI: {exc}"
            ) from exc

        choices = getattr(response, "choices", None) or []
        if not choices:
            return ProviderResult()

        message = choices[0].message
        raw_tool_calls = getattr(message, "tool_calls", None) or []

        command_calls: list[CommandCall] = []
        for tool_call in raw_tool_calls:
            function = getattr(tool_call, "function", None)
            if function is None or not getattr(function, "name", None):
                continue

            arguments = self._parse_arguments(function.name, getattr(function, "arguments", None))
            command_calls.append(CommandCall(command_name=function.name, arguments=arguments))

        if command_calls:
            return ProviderResult(command_calls=command_calls)

        content = getattr(message, "content", None)
        text = content.strip() if isinstance(content, str) else None
        return ProviderResult(text=text or None)

    def summarize(self, prompt: str, system_instruction: str) -> str:
        """Gera um resumo textual puro via Chat Completions sem ferramentas.

        Args:
            prompt (str): Texto contendo resumo anterior e turnos a compactar.
            system_instruction (str): Diretriz de formato do resumo.

        Returns:
            str: Resumo textual produzido pelo modelo.

        Raises:
            LLMToolingError: Em caso de erro da API, rede ou resposta vazia.
        """
        from openai import APIError

        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": system_instruction},
                    {"role": "user", "content": prompt},
                ],
                max_tokens=self.max_tokens,
            )
        except APIError as exc:
            raise LLMToolingError(f"Erro na API OpenAI ao compactar memória: {exc}") from exc
        except Exception as exc:
            raise LLMToolingError(
                f"Erro de rede/conexão durante a compactação OpenAI: {exc}"
            ) from exc

        choices = getattr(response, "choices", None) or []
        content = getattr(choices[0].message, "content", None) if choices else None
        text = content.strip() if isinstance(content, str) else ""
        if not text:
            raise LLMToolingError("Resposta vazia da OpenAI durante compactação de memória.")
        return text
