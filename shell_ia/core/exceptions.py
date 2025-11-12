from pathlib import Path
from shell_ia.utils import (
    style_text,
)

MESSAGE_DEFAULT = "Uma falha inesperada ocorreu no Shell-IA"


class ShellIAError(Exception):
    def __init__(self, message: str = MESSAGE_DEFAULT):
        super().__init__(message)
        self.message = message


class ShellSecurityError(ShellIAError):
    def __init__(self, message: str = MESSAGE_DEFAULT):
        # self.message = style_texts(
        #     ("\n 🚨 ERRO DE SEGURANÇA 🚨 \n", "bold white on red"),
        #     message,
        # )

        super().__init__(message)


# Exceções do Filesystem
class PathNotFoundError(ShellIAError):
    def __init__(self, path: str | Path):
        self.message = f"O caminho {style_text(str(path), "bold green")} não foi encontrado"
        super().__init__(self.message)


class PermissionDeniedError(ShellIAError):
    def __init__(self, path: str | Path):
        self.message = f"Permissão negada ao acessar o caminho \"{style_text(str(path), "bold green")}\""
        super().__init__(self.message)


class PathNotADirectoryError(ShellIAError):
    def __init__(self, path: str | Path):
        self.message = f"O caminho \"{style_text(str(path), "bold green")}\" não é um diretório"
        super().__init__(self.message)


class SymbolicLinkLoopError(ShellIAError):
    def __init__(self, path: str | Path):
        self.message = f"Loop de link simbólico detectado no caminho \"{style_text(str(path), "bold green")}\""
        super().__init__(self.message)


class ExpandPathError(ShellIAError):
    def __init__(self, path: str | Path):
        self.message = f"Não foi possível expandir o caminho \"{style_text(str(path), "bold green")}\""
        super().__init__(self.message)


class DirectoryExistsError(ShellIAError):
    def __init__(self, path: str | Path):
        self.message = f"O diretório \"{style_text(str(path), "bold green")}\" já existe"
        super().__init__(self.message)
