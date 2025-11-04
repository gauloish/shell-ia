from rich.console import Console
from shell_ia.core.command import BaseCommand
from shell_ia.state import ShellState


class ChangeDirectoryCommand(BaseCommand):
    name = "cd"

    def execute(self, state: ShellState, console: Console, target_path: str):
        error_message = state.set_cwd(target_path)

        if error_message:
            console.print(f"[bold red]Erro:[/bold red] {error_message}")

        return


class GetCurrentDirectoryCommand(BaseCommand):
    name = "pwd"

    def execute(self, state: ShellState, console: Console):
        cwd_display = state.get_display_cwd()
        console.print(f"[bold]Caminho (Curto):[/bold] [cyan]{cwd_display}[/cyan]")
