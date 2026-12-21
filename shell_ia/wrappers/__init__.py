"""Exportação unificada de todos os wrappers de comandos do Shell-IA."""

from .filesystem import (
    CopyItemCommand,
    CreateDirectoryCommand,
    CreateFileCommand,
    ListItemsCommand,
    MoveItemCommand,
    RemoveItemCommand,
)
from .navigation import (
    ChangeDirectoryCommand,
    GetCurrentDirectoryCommand,
)
from .operations import (
    ReadFileCommand,
    WriteFileCommand,
)
from .search import (
    FindItemsCommand,
    FindTextCommand,
)
from .system import (
    ListProcessesCommand,
    StopProcessCommand,
    SystemInfoCommand,
    TestConnectivityCommand,
)
from .terminal import (
    ClearTerminalCommand,
    ExitTerminalCommand,
    HelpCommand,
)

__all__ = [
    "ChangeDirectoryCommand",
    "ClearTerminalCommand",
    "CopyItemCommand",
    "CreateDirectoryCommand",
    "CreateFileCommand",
    "ExitTerminalCommand",
    "FindItemsCommand",
    "FindTextCommand",
    "GetCurrentDirectoryCommand",
    "HelpCommand",
    "ListItemsCommand",
    "ListProcessesCommand",
    "MoveItemCommand",
    "ReadFileCommand",
    "RemoveItemCommand",
    "StopProcessCommand",
    "SystemInfoCommand",
    "TestConnectivityCommand",
    "WriteFileCommand",
]
