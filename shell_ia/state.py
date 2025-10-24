import os
from pathlib import Path


class ShellState:
    def __init__(self):
        try:
            self.cwd = Path.cwd()
        except FileNotFoundError:
            self.cwd = Path.home()
            os.chdir(self.cwd)

    def get_cwd(self) -> Path:
        return self.cwd

    def get_display_cwd(self) -> str:
        display_path = ""

        try:
            home_path = Path.home()

            if self.cwd == home_path:
                display_path = "~"
            else:
                try:
                    relative_path = self.cwd.relative_to(home_path)
                    reduced_path = Path("~") / relative_path
                    display_path = str(reduced_path)
                except ValueError:
                    display_path = str(self.cwd)
        except Exception:
            display_path = str(self.cwd)

        return display_path

    def reset_cwd(self):
        self.cwd = Path.cwd()

    def resolve_path(self, user_path: str) -> Path:
        expanded_path = Path(user_path).expanduser()

        if expanded_path.is_absolute():
            return expanded_path.resolve(strict=False)

        return (self.cwd / expanded_path).resolve(strict=False)
