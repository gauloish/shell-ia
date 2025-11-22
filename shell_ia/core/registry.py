from typing import List, Dict

from shell_ia.core.command import BaseCommand
from shell_ia.wrappers import (
    ListItemsCommand,
    RemoveItemCommand,
    CopyItemCommand,
    MoveItemCommand,
    CreateFileCommand,
    CreateDirectoryCommand,
    ChangeDirectoryCommand,
    GetCurrentDirectoryCommand,
    ReadFileCommand,
    WriteFileCommand,
    FindTextCommand,
    FindItemsCommand,
    ListProcessesCommand,
    # StopProcessCommand,
    SystemInfoCommand,
    TestConnectivityCommand,
    ClearTerminalCommand,
    ExitTerminalCommand,
)


COMMAND_REGISTRY: List[BaseCommand] = [
    # Comandos do "filesystem/"
    ListItemsCommand(),
    RemoveItemCommand(),
    CopyItemCommand(),
    MoveItemCommand(),
    CreateFileCommand(),
    CreateDirectoryCommand(),

    # Comandos de "navigation/"
    ChangeDirectoryCommand(),
    GetCurrentDirectoryCommand(),

    # Comandos de "operations/
    ReadFileCommand(),
    WriteFileCommand(),

    # Comandos de "search/"
    FindTextCommand(),
    FindItemsCommand(),

    # Comandos de "system/"
    ListProcessesCommand(),
    # StopProcessCommand(),
    SystemInfoCommand(),
    TestConnectivityCommand(),

    # Comandos de "terminal/"
    ClearTerminalCommand(),
    ExitTerminalCommand(),
]

COMMAND_MAP: Dict[str, BaseCommand] = {cmd.name: cmd for cmd in COMMAND_REGISTRY}
