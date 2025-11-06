import os
from pathlib import Path

from shell_ia.core import (
    ShellIAError,
    PathNotFoundError,
    PathNotADirectoryError,
    PermissionDeniedError,
    SymbolicLinkLoopError,
    ExpandPathError,
)


class ShellState:
    def __init__(self):
        """Inicializa o caminho do diretório de trabalho atual do shell
        """
        try:
            self.cwd = Path.cwd()
        except (FileNotFoundError, PermissionError, OSError):
            try:
                self.cwd = Path.home()
            except RuntimeError:
                self.cwd = Path("/")

            os.chdir(self.cwd)

    def get_cwd(self) -> Path:
        """Retorna o caminho do diretório atual do shell

        Returns:
            Path: Caminho do diretório atual
        """
        return self.cwd

    def set_cwd(self, path: str):
        """Atualiza o caminho do diretório de trabalho atual do shell
        com um novo caminho e move o processo para esse novo diretório

        Args:
            path (str): Novo caminho do diretório de trabalho atual

        Raises:
            PathNotFoundError: Lançada quando o caminho não for encontrado
            PathNotDirectoryError: Lançada quando o caminho não for um diretório
            PermissionDeniedError: Lançada quando não houver permissão para acessar o caminho
            ShellIAError: Lançada quando ocorrer alguma falha inesperada
        """
        target_path = self.resolve_path(path)

        if not target_path.exists():
            raise PathNotFoundError(target_path)

        if not target_path.is_dir():
            raise PathNotADirectoryError(target_path)

        try:
            os.chdir(target_path)
            self.cwd = target_path

        except PermissionError:
            raise PermissionDeniedError(target_path)
        
        except FileNotFoundError:
            raise PathNotFoundError(target_path)

        except NotADirectoryError:
            raise PathNotADirectoryError(target_path)

        except OSError:
            raise ShellIAError(f"Falha inesperada ao mudar o diretório de trabalho para \"{target_path}\"")

    def get_display_cwd(self, short: bool = True) -> str:
        """Retorna uma visualização formatada do caminho
        do diretório de trabalho atual do shell

        Args:
            short (bool, optional): Se True, a home é encurtada para "~". Defaults to True.

        Returns:
            str: A visualização formatada do caminho do caminho
            do diretório de trabalho atual do shell
        """
        if not short:
            return str(self.cwd)

        try:
            home_path = Path.home()

            if self.cwd == home_path:
                return "~"

            try:
                relative_path = self.cwd.relative_to(home_path)
                reduced_path = Path("~") / relative_path
                return str(reduced_path)

            except ValueError:
                return str(self.cwd)

        except (RuntimeError, OSError):
            return str(self.cwd)

    def reset_cwd(self):
        """Atualiza o caminho do diretório de trabalho atual do shell
        para o diretório atual do processo
        """
        try:
            self.cwd = Path.cwd()
        except (FileNotFoundError, PermissionError, OSError):
            try:
                self.cwd = Path.home()
            except RuntimeError:
                self.cwd = Path("/")

            os.chdir(self.cwd)

    def resolve_path(self, path: str) -> Path:
        """Resolve um caminho com base no caminho
        do diretório de trabalho atual do shell

        Args:
            path (str): Caminho a ser resolvido

        Raises:
            ExpandPathError: Lançada quando não for possível expandir o caminho
            SymbolicLinkLoopError: Lançada quando o caminho contém um loop de link simbólico
            PermissionDeniedError: Lançada quando o acesso ao caminho for negado
            ShellIAError: Lançada quando ocorrer alguma falha inesperada

        Returns:
            Path: Retorna o caminho resolvido
        """
        try:
            expanded_path = Path(path).expanduser()
        except RuntimeError:
            raise ExpandPathError(path)

        try:
            if expanded_path.is_absolute():
                resolved_path = expanded_path.resolve(strict=False)
            else:
                resolved_path = (self.cwd / expanded_path).resolve(strict=False)

            return resolved_path

        except RuntimeError:
            raise SymbolicLinkLoopError(path)

        except PermissionError:
            raise PermissionDeniedError(path)
