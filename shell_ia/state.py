from pathlib import Path


class ShellState:
    def __init__(self):
        self.cwd = Path.cwd()

    def get_cwd(self):
        return self.cwd

    def set_cwd(self, cwd: Path):
        self.cwd = cwd
