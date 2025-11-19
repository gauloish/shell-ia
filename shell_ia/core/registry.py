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
)


COMMAND_REGISTRY = [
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
]

COMMAND_MAP = {cmd.name: cmd for cmd in COMMAND_REGISTRY}
