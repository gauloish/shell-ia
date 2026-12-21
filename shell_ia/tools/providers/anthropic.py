"""Adaptador de provedor LLM para a API Anthropic Claude (``anthropic``)."""

from typing import Any

from shell_ia.core.exceptions import LLMToolingError

from .base import CommandCall, ConversationMessage, LLMProvider, ProviderResult


class AnthropicProvider(LLMProvider):
    """Implementa ``LLMProvider`` utilizando o SDK oficial ``anthropic``.

    Attributes:
        provider_name (str): Sempre ``"anthropic"``.
        model (str): Identificador do modelo Claude utilizado.
        max_tokens (int): Limite máximo de tokens de resposta (obrigatório na Messages API).
        timeout (float): Tempo limite HTTP em segundos.
        client (Any): Instância autenticada de ``anthropic.Anthropic``.
    """

    provider_name: str = "anthropic"

    def __init__(
        self,
        api_key: str,
        model: str,
        max_tokens: int = 1024,
        timeout: float = 30.0,
        client: Any | None = None,
    ) -> None:
        """Inicializa o adaptador Anthropic com importação sob demanda do SDK.

        Args:
            api_key (str): Chave da API Anthropic.
            model (str): Nome do modelo (por exemplo, ``"claude-sonnet-4-5"``).
            max_tokens (int, optional): Limite máximo de tokens gerados. Padrão é ``1024``.
            timeout (float, optional): Tempo limite HTTP em segundos. Padrão é ``30.0``.
            client (Any | None, optional): Cliente pré-instanciado (útil para testes).
                Padrão é ``None``.

        Raises:
            LLMToolingError: Se a inicialização do cliente Anthropic falhar.
        """
        self.model = model
        self.max_tokens = max_tokens
        self.timeout = timeout

        if client is not None:
            self.client = client
            return

        from anthropic import Anthropic

        try:
            self.client = Anthropic(api_key=api_key, timeout=timeout)
        except Exception as exc:
            raise LLMToolingError(f"Falha ao inicializar cliente Anthropic: {exc}") from exc

    def _build_tools(self, tool_schemas: list[dict[str, Any]]) -> list[dict[str, Any]]:
        """Converte schemas genéricos para o formato ``tools`` da Anthropic Messages API.

        Args:
            tool_schemas (list[dict[str, Any]]): Schemas JSON produzidos por ``BaseCommand``.

        Returns:
            list[dict[str, Any]]: Lista de ferramentas com ``name``, ``description`` e
            ``input_schema``.
        """
        tools: list[dict[str, Any]] = []

        for schema in tool_schemas:
            input_schema = schema.get("parameters") or {
                "type": "object",
                "properties": {},
                "required": [],
            }
            tools.append(
                {
                    "name": schema["name"],
                    "description": schema.get("description", ""),
                    "input_schema": input_schema,
                }
            )

        return tools

    def generate(
        self,
        user_input: str,
        system_instruction: str,
        tool_schemas: list[dict[str, Any]],
        history: list[ConversationMessage] | None = None,
    ) -> ProviderResult:
        """Envia a solicitação à Anthropic Messages API e normaliza blocos ``tool_use``/``text``.

        Args:
            user_input (str): Texto livre digitado pelo usuário.
            system_instruction (str): Instrução de sistema com regras e contexto.
            tool_schemas (list[dict[str, Any]]): Schemas JSON das ferramentas disponíveis.
            history (list[ConversationMessage] | None, optional): Histórico recente da sessão.
                Padrão é ``None``.

        Returns:
            ProviderResult: Chamadas estruturadas ou texto concatenado retornado pelo modelo.

        Raises:
            LLMToolingError: Em caso de erro da API Anthropic ou falha de conexão.
        """
        from anthropic import APIError

        tools = self._build_tools(tool_schemas)
        messages: list[dict[str, str]] = []
        if history:
            messages.extend({"role": msg.role, "content": msg.content} for msg in history)
        messages.append({"role": "user", "content": user_input})

        try:
            response = self.client.messages.create(
                model=self.model,
                max_tokens=self.max_tokens,
                system=system_instruction,
                tools=tools,
                messages=messages,
            )
        except APIError as exc:
            raise LLMToolingError(f"Erro na API Anthropic: {exc}") from exc
        except Exception as exc:
            raise LLMToolingError(
                f"Erro de rede/conexão durante a requisição Anthropic: {exc}"
            ) from exc

        command_calls: list[CommandCall] = []
        text_blocks: list[str] = []

        for block in getattr(response, "content", None) or []:
            block_type = getattr(block, "type", None)
            if block_type == "tool_use":
                name = getattr(block, "name", None)
                if not name:
                    continue
                raw_input = getattr(block, "input", None)
                arguments = dict(raw_input) if isinstance(raw_input, dict) else {}
                command_calls.append(CommandCall(command_name=name, arguments=arguments))
            elif block_type == "text":
                block_text = getattr(block, "text", None)
                if isinstance(block_text, str) and block_text.strip():
                    text_blocks.append(block_text.strip())

        if command_calls:
            return ProviderResult(command_calls=command_calls)

        combined_text = "\n\n".join(text_blocks) if text_blocks else None
        return ProviderResult(text=combined_text)

    def summarize(self, prompt: str, system_instruction: str) -> str:
        """Gera um resumo textual puro via Anthropic Messages API sem ferramentas.

        Args:
            prompt (str): Texto contendo resumo anterior e turnos a compactar.
            system_instruction (str): Diretriz de formato do resumo.

        Returns:
            str: Resumo textual produzido pelo modelo.

        Raises:
            LLMToolingError: Em caso de erro da API, rede ou resposta vazia.
        """
        from anthropic import APIError

        try:
            response = self.client.messages.create(
                model=self.model,
                max_tokens=self.max_tokens,
                system=system_instruction,
                messages=[{"role": "user", "content": prompt}],
            )
        except APIError as exc:
            raise LLMToolingError(f"Erro na API Anthropic ao compactar memória: {exc}") from exc
        except Exception as exc:
            raise LLMToolingError(
                f"Erro de rede/conexão durante a compactação Anthropic: {exc}"
            ) from exc

        text_blocks = [
            block.text.strip()
            for block in (getattr(response, "content", None) or [])
            if getattr(block, "type", None) == "text"
            and isinstance(getattr(block, "text", None), str)
            and block.text.strip()
        ]
        combined = "\n\n".join(text_blocks)
        if not combined:
            raise LLMToolingError("Resposta vazia da Anthropic durante compactação de memória.")
        return combined
