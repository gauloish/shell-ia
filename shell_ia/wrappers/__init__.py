from .filesystem import (
    ListItemsCommand,
    RemoveItemCommand,
    CopyItemCommand,
    MoveItemCommand,
    CreateFileCommand,
    CreateDirectoryCommand,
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
    FindTextCommand,
    FindItemsCommand,
)

from .terminal import (
    ClearTerminalCommand,
    ExitTerminalCommand,
)

from .system import (
    ListProcessesCommand,
    StopProcessCommand,
    SystemInfoCommand,
    TestConnectivityCommand,
)


__all__ = [
    # Comandos de "filesystem/"
    "ListItemsCommand",
    "RemoveItemCommand",
    "CopyItemCommand",
    "MoveItemCommand",
    "CreateFileCommand",
    "CreateDirectoryCommand",

    # Comandos de "navigation/"
    "ChangeDirectoryCommand",
    "GetCurrentDirectoryCommand",

    # Comandos de "operations/"
    "ReadFileCommand",
    "WriteFileCommand",

    # Comandos de "search/"
    "FindTextCommand",
    "FindItemsCommand",

    # Comandos de "system/"
    "ListProcessesCommand",
    "StopProcessCommand",
    "SystemInfoCommand",
    "TestConnectivityCommand",
    
    # Comandos de "terminal/"
    "ClearTerminalCommand",
    "ExitTerminalCommand",
]
