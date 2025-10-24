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

    def reset_cwd(self):
        self.cwd = Path.cwd()

    def resolve_path(self, user_path: str) -> Path:
        expanded_path = Path(user_path).expanduser()

        if expanded_path.is_absolute():
            return expanded_path.resolve(strict=False)
        
        return (self.cwd / expanded_path).resolve(strict=False)
