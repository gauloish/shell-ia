from typing import List, Dict, Any

from shell_ia.core.registry import COMMAND_MAP


class LLMClient:
    def __init__(self):
        self.tools: List[Dict[str, Any]] = []

        for _, command in COMMAND_MAP.items():
            self.tools.append(command.get_tool_schema())

    def get_command_calls(self, user_input: str) -> List[Dict[str, Any]]:
        raise NotImplementedError
