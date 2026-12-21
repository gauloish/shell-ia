"""Registro central (allow-list) de todos os comandos disponíveis no Shell-IA."""

from shell_ia.core.command import BaseCommand
from shell_ia.wrappers import (
    ChangeDirectoryCommand,
    ClearTerminalCommand,
    CopyItemCommand,
    CreateDirectoryCommand,
    CreateFileCommand,
    ExitTerminalCommand,
    FindItemsCommand,
    FindTextCommand,
    GetCurrentDirectoryCommand,
    HelpCommand,
    ListItemsCommand,
    ListProcessesCommand,
    MoveItemCommand,
    ReadFileCommand,
    RemoveItemCommand,
    StopProcessCommand,
    SystemInfoCommand,
    TestConnectivityCommand,
    WriteFileCommand,
)

COMMAND_REGISTRY: list[BaseCommand] = [
    # Comandos de filesystem
    ListItemsCommand(),
    RemoveItemCommand(),
    CopyItemCommand(),
    MoveItemCommand(),
    CreateFileCommand(),
    CreateDirectoryCommand(),
    # Comandos de navegação
    ChangeDirectoryCommand(),
    GetCurrentDirectoryCommand(),
    # Comandos de operações em arquivo
    ReadFileCommand(),
    WriteFileCommand(),
    # Comandos de busca
    FindTextCommand(),
    FindItemsCommand(),
    # Comandos de sistema
    ListProcessesCommand(),
    StopProcessCommand(),
    SystemInfoCommand(),
    TestConnectivityCommand(),
    # Comandos de terminal
    ClearTerminalCommand(),
    ExitTerminalCommand(),
    HelpCommand(),
]

COMMAND_MAP: dict[str, BaseCommand] = {cmd.name: cmd for cmd in COMMAND_REGISTRY}
