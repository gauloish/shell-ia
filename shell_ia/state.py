"""Gerenciamento do estado de execução, diretório de trabalho e sandbox do Shell-IA."""

import ctypes
import getpass
import os
import platform
from pathlib import Path

from shell_ia.config import Settings
from shell_ia.core.exceptions import (
    ExpandPathError,
    PathNotADirectoryError,
    PathNotFoundError,
    PermissionDeniedError,
    ShellIAError,
    ShellSecurityError,
    SymbolicLinkLoopError,
    SystemSupportError,
)
from shell_ia.utils.format import style_text, style_texts

SUPPORTED_SYSTEMS = ("Windows", "Linux", "Darwin")


class ShellState:
    """Mantém o estado interno da sessão do shell e impõe políticas de segurança.

    Valida a plataforma operacional, bloqueia execução com privilégios elevados
    (``root``/Administrador), ancora o diretório ``$HOME`` e controla o diretório
    de trabalho atual (CWD).

    Attributes:
        settings (Settings | None): Configurações carregadas do ambiente para a sessão.
        output (bool): Indica se houve impressão de saída no ciclo atual do REPL.
        system (str): Identificador nativo da plataforma (``Windows``, ``Linux`` ou ``Darwin``).
        display_system (str): Nome amigável da plataforma para exibição (``macOS`` para ``Darwin``).
        username (str): Nome do usuário corrente do sistema operacional.
        home (Path): Caminho resolvido do diretório ``$HOME`` usado como âncora da sandbox.
        cwd (Path): Caminho atual do diretório de trabalho do processo.
    """

    def __init__(self, settings: Settings | None = None) -> None:
        """Inicializa o estado do shell e aplica as verificações de segurança.

        Args:
            settings (Settings | None, optional): Configurações validadas da aplicação.
                Padrão é ``None``.

        Raises:
            SystemSupportError: Se o sistema operacional não for Windows, Linux ou macOS.
            ShellSecurityError: Se o shell for iniciado como superusuário ou sem ``$HOME``.
        """
        self.settings = settings
        self.output = False
        self._capture_active = False
        self._captured_outputs: list[object] = []

        raw_system = platform.system()
        if raw_system not in SUPPORTED_SYSTEMS:
            raise SystemSupportError().format(raw_system)

        self.system = raw_system
        self.display_system = "macOS" if raw_system == "Darwin" else raw_system

        try:
            self.username = getpass.getuser()
        except (OSError, KeyError):
            self.username = "N/A"

        is_super_user = self._detect_super_user()
        if is_super_user:
            if self.system in ("Linux", "Darwin"):
                self.username = "root"

            raise ShellSecurityError(
                style_texts(
                    "O Shell-IA foi projetado para {} ser executado por um superusuário ({}).\n",
                    ("Por favor, execute-o como um usuário convencional.", "dim white"),
                )
            ).format(style_text("NÃO", "bold yellow"), style_text(self.username, "cyan"))

        try:
            self.home = Path.home().resolve()
        except RuntimeError as exc:
            env_var = "$USERPROFILE" if self.system == "Windows" else "$HOME"
            raise ShellSecurityError(
                style_texts(
                    f"O Shell-IA foi projetado para ser executado somente quando {env_var} "
                    "estiver definida.\n",
                    ("Por favor, execute-o em um ambiente adequado.", "dim white"),
                )
            ) from exc

        try:
            self.cwd = Path.cwd().resolve()
        except (FileNotFoundError, PermissionError, OSError):
            self.cwd = self.home

        os.chdir(self.cwd)

    def _detect_super_user(self) -> bool:
        """Verifica se o processo atual possui privilégios de superusuário.

        Returns:
            bool: ``True`` se executado como ``root`` (POSIX) ou Administrador (Windows).
        """
        if self.system in ("Linux", "Darwin"):
            geteuid = getattr(os, "geteuid", None)
            return bool(geteuid is not None and geteuid() == 0)

        if self.system == "Windows":
            try:
                windll = getattr(ctypes, "windll", None)
                if windll is None:
                    return False
                is_user_an_admin = windll.shell32.IsUserAnAdmin
                is_user_an_admin.restype = ctypes.c_bool
                return bool(is_user_an_admin())
            except (AttributeError, OSError):
                return False

        return False

    def get_cwd(self) -> Path:
        """Retorna o caminho do diretório de trabalho atual do shell.

        Returns:
            Path: Diretório de trabalho atual.
        """
        return self.cwd

    def set_cwd(self, path: str) -> None:
        """Atualiza o diretório de trabalho atual do shell e sincroniza ``os.chdir``.

        Args:
            path (str): Novo caminho de destino (absoluto, relativo ou contendo ``~``).

        Raises:
            PathNotFoundError: Se o caminho de destino não existir.
            PathNotADirectoryError: Se o destino não for um diretório.
            PermissionDeniedError: Se não houver permissão de acesso ao diretório.
            ShellIAError: Se ocorrer erro inesperado do sistema operacional ao mudar o CWD.
        """
        target_path = self.resolve_path(path)

        if not target_path.exists():
            raise PathNotFoundError().format(target_path)

        if not target_path.is_dir():
            raise PathNotADirectoryError().format(target_path)

        try:
            os.chdir(target_path)
            self.cwd = target_path
        except PermissionError as exc:
            raise PermissionDeniedError().format(target_path) from exc
        except FileNotFoundError as exc:
            raise PathNotFoundError().format(target_path) from exc
        except NotADirectoryError as exc:
            raise PathNotADirectoryError().format(target_path) from exc
        except OSError as exc:
            raise ShellIAError(
                'Falha inesperada ao mudar o diretório de trabalho atual para "{}"'
            ).format(target_path) from exc

    def get_display_cwd(self, short: bool = True) -> str:
        """Retorna representação textual do diretório de trabalho atual para exibição.

        Args:
            short (bool, optional): Se ``True``, substitui o prefixo ``$HOME`` por ``~``.
                Padrão é ``True``.

        Returns:
            str: Caminho formatado para exibição no prompt ou em comandos.
        """
        if not short:
            return str(self.cwd)

        try:
            if self.cwd == self.home:
                return "~"

            try:
                relative_path = self.cwd.relative_to(self.home)
                return str(Path("~") / relative_path)
            except ValueError:
                return str(self.cwd)
        except (RuntimeError, OSError):
            return str(self.cwd)

    def reset_cwd(self) -> None:
        """Sincroniza o diretório de trabalho interno com o CWD real ou retorna para ``$HOME``."""
        try:
            current = Path.cwd().resolve()
            self.cwd = current if current.exists() else self.home
        except (FileNotFoundError, PermissionError, OSError):
            self.cwd = self.home

        os.chdir(self.cwd)

    def resolve_path(self, path: str, *, follow_symlinks: bool = True) -> Path:
        """Resolve um caminho relativo ou absoluto com expansão de ``~``.

        Args:
            path (str): Caminho informado pelo usuário ou pelo LLM.
            follow_symlinks (bool, optional): Se ``False``, resolve os diretórios pais
                sem desreferenciar o componente final quando ele for um link simbólico.
                Padrão é ``True``.

        Returns:
            Path: Caminho absoluto normalizado.

        Raises:
            ExpandPathError: Se não for possível expandir ``~`` no caminho.
            SymbolicLinkLoopError: Se for detectado loop de link simbólico.
            PermissionDeniedError: Se houver erro de permissão durante a resolução.
        """
        try:
            expanded_path = Path(path).expanduser()
        except RuntimeError as exc:
            raise ExpandPathError().format(path) from exc

        candidate = expanded_path if expanded_path.is_absolute() else (self.cwd / expanded_path)

        try:
            if not follow_symlinks and candidate.name and candidate.is_symlink():
                return candidate.parent.resolve(strict=False) / candidate.name
            return candidate.resolve(strict=False)
        except RuntimeError as exc:
            raise SymbolicLinkLoopError().format(expanded_path) from exc
        except PermissionError as exc:
            raise PermissionDeniedError().format(expanded_path) from exc

    def check_path_scope(
        self,
        path: Path,
        *,
        allow_home_root: bool = True,
        follow_symlinks: bool = True,
    ) -> bool:
        """Verifica se o caminho alvo está contido na sandbox ancorada em ``$HOME``.

        Args:
            path (Path): Caminho já resolvido a ser validado.
            allow_home_root (bool, optional): Se ``False``, rejeita o próprio diretório
                raiz ``$HOME`` (recomendado para operações destrutivas como ``rm`` e ``mv``).
                Padrão é ``True``.
            follow_symlinks (bool, optional): Se ``False``, valida o caminho do próprio link
                sem desreferenciar o destino apontado. Padrão é ``True``.

        Returns:
            bool: ``True`` se estiver dentro do escopo permitido; ``False`` caso contrário.
        """
        if not follow_symlinks and path.name and path.is_symlink():
            resolved = path.parent.resolve(strict=False) / path.name
        else:
            resolved = path.resolve(strict=False)

        if not allow_home_root and resolved == self.home:
            return False

        try:
            resolved.relative_to(self.home)
        except ValueError:
            return False

        return True

    def set_output(self) -> None:
        """Sinaliza que o ciclo atual de execução produziu saída no console."""
        self.output = True

    def get_output(self) -> bool:
        """Indica se houve impressão de saída no ciclo atual do REPL.

        Returns:
            bool: ``True`` se houve saída; ``False`` caso contrário.
        """
        return self.output

    def reset_output(self) -> None:
        """Reinicia o marcador de saída para a próxima iteração do REPL."""
        self.output = False

    def start_output_capture(self) -> None:
        """Ativa a gravação temporária de itens impressos pelo ``OutputBuffer``."""
        self._capture_active = True
        self._captured_outputs.clear()

    def record_output_renderable(self, renderable: object) -> None:
        """Armazena um objeto renderizável quando a captura de saída estiver ativa.

        Args:
            renderable (object): Painel, tabela ou texto impresso pelo comando.
        """
        if self._capture_active:
            self._captured_outputs.append(renderable)

    def consume_captured_outputs(self) -> list[object]:
        """Encerra a captura atual e retorna todos os objetos acumulados na execução.

        Returns:
            list[object]: Lista de objetos renderizáveis capturados desde ``start_output_capture``.
        """
        captured = list(self._captured_outputs)
        self._captured_outputs.clear()
        self._capture_active = False
        return captured
