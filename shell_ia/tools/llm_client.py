from typing import List, Dict, Any

from google import genai
from google.genai import types
from google.genai.errors import APIError

from shell_ia.core.registry import COMMAND_MAP
from shell_ia.core.exceptions import (
    LLMToolingError,
    LLMToolingResponse,
)


class LLMClient:
    def __init__(self):
        """Cria o cliente LLM e a lista de tool schemas do shell.
        """
        self.tools: List[Dict[str, Any]] = []

        for _, command in COMMAND_MAP.items():
            self.tools.append(command.get_tool_schema())

        self.client = None

        try:
            self.client = genai.Client()
        except Exception:
            pass

    def get_command_calls(self, user_input: str) -> List[Dict[str, Any]]:
        """Gera a lista de chamadas a partir da entrada do usuário.

        Args:
            user_input (str): Entrada do usuário.

        Raises:
            LLMToolingError: Lançada caso ocorra algum erro na geração da resposta do LLM.
            LLMToolingError: Lançada caso ocorra algum erro de rede/conexão.
            LLMToolingError: Lançada caso o LLM não consiga gerar a lista de chamadas de comandos.
            LLMToolingError: Lançada caso o LLM não consiga processar a requisição.

        Returns:
            List[Dict[str, Any]]: Lista de chamadas de comandos do shell.
        """
        if not self.client:
            return []

        system_instruction = (
            "Você é um parser de comandos de terminal, seguro e eficiente. Sua única tarefa "
            "é traduzir a intenção do usuário para uma das funções disponíveis no formato JSON. "
            "NUNCA execute código Python ou comandos de shell. Se a intenção "
            "não corresponder a nenhuma função, retorne apenas uma resposta curta e útil em linguagem natural."
        )
        
        config = types.GenerateContentConfig(
            system_instruction=system_instruction,
            tools=[{"function_declarations": self.tools}]
        )

        try:
            response = self.client.models.generate_content(
                model="gemini-2.5-flash",
                contents=user_input,
                config=config
            )

        except APIError as e:
            raise LLMToolingError(f"Erro na API Gemini: {e}")
        
        except Exception as e:
            raise LLMToolingError(f"Erro de rede/conexão durante a requisição: {e}")

        if response.function_calls:
            command_calls = []

            for command_call in response.function_calls:
                command_name = command_call.name
                arguments = command_call.args

                command_calls.append({
                    "command_name": command_name,
                    "arguments": arguments,
                })
            
            return command_calls
        
        elif response.text:
            raise LLMToolingResponse(response.text)
            
        raise LLMToolingError("Desculpe, a IA não conseguiu processar sua solicitação.")
