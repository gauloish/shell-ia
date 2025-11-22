import os
import platform
import subprocess
import ctypes
import getpass
from pathlib import Path

from shell_ia.core.exceptions import (
    ShellIAError,
    ShellSecurityError,
    SystemSupportError,
    PathNotFoundError,
    PathNotADirectoryError,
    PermissionDeniedError,
    SymbolicLinkLoopError,
    ExpandPathError,
)
from shell_ia.utils.format import (
    style_text,
    style_texts,
)


class ShellState:
    def __init__(self):
        """Inicializa o caminho do diretório de trabalho atual do shell.
        """
        self.output = False

        self.system = platform.system()
        is_super_user = False

        if self.system == "Darwin":
            self.system = "macOS"
        
        try:
            self.username = getpass.getuser()
        except OSError:
            self.username = "N/A"
        
        if self.system not in ("Windows", "Linux", "Darwin"):
            raise SystemSupportError().format(self.system)

        try:
            if self.system in ("Linux", "Darwin"):
                try:
                    if os.geteuid() == 0:
                        is_super_user = True

                except AttributeError:
                    is_super_user = False

                if is_super_user:
                    self.username = "root"

            elif self.system == "Windows":
                try:
                    IsUserAnAdmin = ctypes.windll.shell32.IsUserAnAdmin  # type: ignore
                    IsUserAnAdmin.restype = ctypes.c_bool
                    is_super_user = bool(IsUserAnAdmin())
                except Exception:
                    is_super_user = False

            else:
                is_super_user = False

        except Exception:
            is_super_user = False

        if is_super_user:
            raise ShellSecurityError(style_texts(
                "O Shell-IA foi projetado para {} ser executado por um superusuário ({}).\n",
                ("Por favor, execute-o como um usuário convencional.", "dim white")
            )).format(style_text("NÃO", "bold yellow"), style_text(self.username, "cyan"))
        
        try:
            self.home = Path.home()
        except RuntimeError:
            if self.system in ("Linux", "Darwin"):
                raise ShellSecurityError(style_texts(
                    "O Shell-IA foi projetado para ser executado somente quando $HOME estiver definida.\n",
                    ("Por favor, execute-o em um ambiente adequado.", "dim white")
                ))

            elif self.system == "Windows":
                raise ShellSecurityError(style_texts(
                    "O Shell-IA foi projetado para ser executado somente quando $USERPROFILE estiver definida.\n",
                    ("Por favor, execute-o em um ambiente adequado.", "dim white")
                ))

        try:
            self.cwd = Path.cwd()
        except (FileNotFoundError, PermissionError, OSError):
            self.cwd = self.home

        os.chdir(self.cwd)

        if self.system == "Windows":
            subprocess.run("cls", shell=True)
            
        elif self.system in ("Linux", "Darwin"):
            subprocess.run(["clear"])

    def get_cwd(self) -> Path:
        """Retorna o caminho do diretório atual do shell.

        Returns:
            Path: Caminho do diretório atual.
        """
        return self.cwd

    def set_cwd(self, path: str):
        """Atualiza o caminho do diretório de trabalho atual do shell
        com um novo caminho e move o processo para esse novo diretório.

        Args:
            path (str): Novo caminho do diretório de trabalho atual.

        Raises:
            PathNotFoundError: Lançada quando o caminho não for encontrado.
            PathNotDirectoryError: Lançada quando o caminho não for um diretório.
            PermissionDeniedError: Lançada quando não houver permissão para acessar o caminho.
            ShellIAError: Lançada quando ocorrer alguma falha inesperada.
        """
        target_path = self.resolve_path(path)

        if not target_path.exists():
            raise PathNotFoundError().format(target_path)

        if not target_path.is_dir():
            raise PathNotADirectoryError().format(target_path)

        try:
            os.chdir(target_path)
            self.cwd = target_path

        except PermissionError:
            raise PermissionDeniedError().format(target_path)
        
        except FileNotFoundError:
            raise PathNotFoundError().format(target_path)

        except NotADirectoryError:
            raise PathNotADirectoryError().format(target_path)

        except OSError:
            raise ShellIAError("Falha inesperada ao mudar o diretório de trabalho atual para \"{}\"").format(target_path)

    def get_display_cwd(self, short: bool = True) -> str:
        """Retorna uma visualização formatada do caminho
        do diretório de trabalho atual do shell.

        Args:
            short (bool, optional): Se True, a home é encurtada para "~". Defaults to True.

        Returns:
            str: A visualização formatada do caminho do caminho
            do diretório de trabalho atual do shell.
        """
        if not short:
            return str(self.cwd)

        try:
            if self.cwd == self.home:
                return "~"

            try:
                relative_path = self.cwd.relative_to(self.home)
                reduced_path = Path("~") / relative_path
                return str(reduced_path)

            except ValueError:
                return str(self.cwd)

        except (RuntimeError, OSError):
            return str(self.cwd)

    def reset_cwd(self):
        """Atualiza o caminho do diretório de trabalho atual do shell
        para o diretório atual do processo.
        """
        try:
            self.cwd = Path.cwd()
        except (FileNotFoundError, PermissionError, OSError):
            self.cwd = self.home

        os.chdir(self.cwd)

    def resolve_path(self, path: str) -> Path:
        """Resolve um caminho com base no caminho
        do diretório de trabalho atual do shell.

        Args:
            path (str): Caminho a ser resolvido.

        Raises:
            ExpandPathError: Lançada quando não for possível expandir o caminho.
            SymbolicLinkLoopError: Lançada quando o caminho contém um loop de link simbólico.
            PermissionDeniedError: Lançada quando o acesso ao caminho for negado.
            ShellIAError: Lançada quando ocorrer alguma falha inesperada.

        Returns:
            Path: Retorna o caminho resolvido
        """
        try:
            expanded_path = Path(path).expanduser()
        except RuntimeError:
            raise ExpandPathError().format(path)

        try:
            if expanded_path.is_absolute():
                resolved_path = expanded_path.resolve(strict=False)
            else:
                resolved_path = (self.cwd / expanded_path).resolve(strict=False)

            return resolved_path

        except RuntimeError:
            raise SymbolicLinkLoopError().format(expanded_path)

        except PermissionError:
            raise PermissionDeniedError().format(expanded_path)
    
    def check_path_scope(self, path: Path) -> bool:
        """Verifica se o caminho está na $HOME.

        Args:
            path (Path): Caminho.

        Returns:
            bool: True se o caminho está na $HOME. False, caso contrário.
        """
        try:
            path.relative_to(self.home)
        except ValueError:
            return False
        
        return True
    
    def set_output(self):
        """Define que houveram impressões de saída dos comandos do shell.
        """
        self.output = True

    def get_output(self) -> bool:
        """Indica se houveram impressões de saída dos comandos do shell.

        Returns:
            bool: Se True, houveram saídas dos comandos do shell.
                Se False, então não houveram saídas.
        """
        return self.output
    
    def reset_output(self):
        """Redefine a variável que controla se houveram impressões de saídas
        dos comandos do shell.
        """
        self.output = False
