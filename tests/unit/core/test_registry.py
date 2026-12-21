"""Testes unitários de integridade para ``COMMAND_REGISTRY`` e ``COMMAND_MAP``."""

from shell_ia.core.command import NotSafeCommand, SafeCommand
from shell_ia.core.registry import COMMAND_MAP, COMMAND_REGISTRY

EXPECTED_SAFE_COMMANDS = {
    "ls",
    "cd",
    "pwd",
    "read",
    "find",
    "grep",
    "ps",
    "info",
    "ping",
    "clear",
    "help",
}
EXPECTED_NOT_SAFE_COMMANDS = {"rm", "cp", "mv", "touch", "mkdir", "write", "kill", "exit"}


def test_registry_contains_all_expected_commands_without_duplicates() -> None:
    """Valida que todos os 18 comandos estão registrados com nomes únicos e sincronizados."""
    names = [cmd.name for cmd in COMMAND_REGISTRY]

    assert len(names) == len(set(names))
    assert set(names) == EXPECTED_SAFE_COMMANDS | EXPECTED_NOT_SAFE_COMMANDS
    assert set(COMMAND_MAP.keys()) == set(names)


def test_registry_security_classification_and_tool_schemas() -> None:
    """Confirma classificação seguro/crítico e geração de schema válido para cada comando."""
    for name, command in COMMAND_MAP.items():
        if name in EXPECTED_SAFE_COMMANDS:
            assert isinstance(command, SafeCommand)
            assert command.is_safe() is True
        else:
            assert isinstance(command, NotSafeCommand)
            assert command.is_safe() is False

        schema = command.get_tool_schema()
        assert schema["name"] == name
        assert command.category != "Geral"
        assert isinstance(schema["description"], str) and schema["description"]
        assert schema["parameters"]["type"] == "object"
        assert "properties" in schema["parameters"]
        assert "required" in schema["parameters"]
