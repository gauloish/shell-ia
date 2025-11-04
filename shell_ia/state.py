import os
from pathlib import Path
from shell_ia.core import ShellIAError


class ShellState:
    def __init__(self):
        try:
            self.cwd = Path.cwd()
        except FileNotFoundError:
            self.cwd = Path.home()
            os.chdir(self.cwd)

    def get_cwd(self) -> Path:
        return self.cwd

    def set_cwd(self, user_path: str):
        target_path = self.resolve_path(user_path)

        if not target_path.exists():
            raise ShellIAError(f"O caminho \"{user_path}\" não foi encontrado.")

        if not target_path.is_dir():
            raise ShellIAError(f"O caminho \"{user_path}\" não é um diretório.")

        try:
            os.chdir(target_path)
            self.cwd = target_path

        except PermissionError:
            raise ShellIAError(f"Permissão negada para acessar \"{user_path}\".")

        except Exception:
            raise ShellIAError()

    def get_display_cwd(self, short: bool = True) -> str:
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

        except Exception:
            return str(self.cwd)

    def reset_cwd(self):
        try:
            self.cwd = Path.cwd()
        except FileNotFoundError:
            self.cwd = Path.home()
            os.chdir(self.cwd)

    def resolve_path(self, user_path: str) -> Path:
        expanded_path = Path(user_path).expanduser()

        if expanded_path.is_absolute():
            return expanded_path.resolve(strict=False)

        return (self.cwd / expanded_path).resolve(strict=False)
