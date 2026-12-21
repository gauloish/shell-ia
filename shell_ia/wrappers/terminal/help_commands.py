"""Wrapper do comando ``help`` para descoberta dinâmica de comandos disponíveis no Shell-IA."""

from rich import box
from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich.text import Text

from shell_ia.core.command import BaseCommand, SafeCommand
from shell_ia.core.exceptions import ShellIAError
from shell_ia.state import ShellState
from shell_ia.tools.buffer import OutputBuffer
from shell_ia.tools.parser import CommandParser
from shell_ia.utils.format import style_text


class HelpCommand(SafeCommand):
    """Implementa o comando ``help`` listando dinamicamente os comandos do Shell-IA."""

    name = "help"
    category = "Terminal"

    def __init__(self) -> None:
        """Configura o parser de argumentos para o comando ``help``."""
        super().__init__()
        self.parser = CommandParser(prog=self.name)
        self.parser.add_argument("command_name", nargs="?", default=None, type=str)

    def execute(
        self,
        state: ShellState,
        console: Console,
        command_name: str | None = None,
    ) -> None:
        """Lista todos os comandos disponíveis ou exibe ajuda detalhada de um comando específico.

        Args:
            state (ShellState): Estado atual do shell.
            console (Console): Console Rich utilizado na impressão da ajuda.
            command_name (str | None, optional): Nome do comando específico para consultar
                sintaxe e parâmetros. Quando omitido, exibe a tabela geral. Padrão é ``None``.

        Raises:
            ShellIAError: Se ``command_name`` não corresponder a nenhum comando registrado.
        """
        # Importação tardia para evitar dependência circular com shell_ia.core.registry.
        from shell_ia.core.registry import COMMAND_MAP, COMMAND_REGISTRY

        buffer = OutputBuffer()

        if command_name is not None and command_name.strip():
            normalized_name = command_name.strip().lower()
            command = COMMAND_MAP.get(normalized_name)
            if command is None:
                raise ShellIAError(
                    f'Comando "{normalized_name}" não encontrado. '
                    'Execute "help" para listar todos os comandos disponíveis'
                )

            buffer.insert(self._build_command_detail(command))
            buffer.print(state, console)
            return

        buffer.insert(self._build_overview_table(COMMAND_REGISTRY))
        buffer.print(state, console)

    def _build_overview_table(self, commands: list[BaseCommand]) -> Table:
        """Constrói a tabela geral com todos os comandos agrupados por categoria.

        Args:
            commands (list[BaseCommand]): Lista de instâncias registradas em ``COMMAND_REGISTRY``.

        Returns:
            Table: Tabela Rich formatada para exibição no terminal.
        """
        table = Table(
            title="Comandos Disponíveis no Shell-IA",
            title_style="bold white",
            caption='Use "help <comando>" para ver sintaxe e parâmetros detalhados.',
            caption_style="dim white",
            show_header=True,
            border_style="bright_black",
            header_style="bold white",
            box=box.ROUNDED,
        )

        table.add_column("Comando", style="bold cyan", no_wrap=True)
        table.add_column("Categoria", style="white", no_wrap=True)
        table.add_column("Tipo", no_wrap=True)
        table.add_column("Descrição", style="white", overflow="fold")

        ordered = sorted(commands, key=lambda cmd: (cmd.category.lower(), cmd.name.lower()))

        for command in ordered:
            schema = command.get_tool_schema()
            full_description = str(schema.get("description") or "").strip()
            short_description = (
                full_description.splitlines()[0] if full_description else "Sem descrição."
            )
            safety_badge = (
                style_text("Seguro", "green")
                if command.is_safe()
                else style_text("Crítico", "bold yellow")
            )

            table.add_row(command.name, command.category, safety_badge, short_description)

        return table

    def _build_command_detail(self, command: BaseCommand) -> Panel:
        """Constrói um painel detalhado com sintaxe, descrição e parâmetros de um comando.

        Args:
            command (BaseCommand): Comando registrado selecionado pelo usuário.

        Returns:
            Panel: Painel Rich contendo documentação completa do comando.
        """
        schema = command.get_tool_schema()
        description = str(schema.get("description") or "Sem descrição.").strip()
        raw_usage = Text.from_ansi(command.parser.format_usage()).plain
        usage = raw_usage.strip().removeprefix("usage:").strip()
        safety_label = (
            style_text("Seguro (execução imediata)", "green")
            if command.is_safe()
            else style_text("Crítico (requer confirmação)", "bold yellow")
        )

        layout = Table.grid(expand=False, padding=(0, 1))
        layout.add_column(overflow="fold")
        layout.add_row(f"{style_text('Categoria:', 'bold white')} {command.category}")
        layout.add_row(f"{style_text('Tipo:', 'bold white')} {safety_label}")
        layout.add_row(f"{style_text('Uso CLI:', 'bold white')} {style_text(usage, 'cyan')}")
        layout.add_row("")
        layout.add_row(description)

        parameters = schema.get("parameters") or {}
        properties: dict[str, dict[str, str]] = parameters.get("properties") or {}
        required: set[str] = set(parameters.get("required") or [])

        if properties:
            params_table = Table(
                show_header=True,
                border_style="bright_black",
                header_style="bold white",
                box=box.SIMPLE_HEAD,
            )
            params_table.add_column("Parâmetro", style="bold cyan", no_wrap=True)
            params_table.add_column("Tipo", style="magenta", no_wrap=True)
            params_table.add_column("Obrigatório", no_wrap=True)
            params_table.add_column("Descrição", style="white", overflow="fold")

            for param_name, param_info in properties.items():
                is_required = (
                    style_text("Sim", "bold yellow")
                    if param_name in required
                    else style_text("Não", "dim white")
                )
                params_table.add_row(
                    param_name,
                    param_info.get("type", "string"),
                    is_required,
                    param_info.get("description", ""),
                )

            layout.add_row("")
            layout.add_row(params_table)
        else:
            layout.add_row("")
            layout.add_row(style_text("Este comando não recebe parâmetros.", "dim white"))

        return Panel(
            layout,
            title=f"{style_text('Ajuda:', 'bold white')} {style_text(command.name, 'bold cyan')}",
            title_align="left",
            border_style="bright_black",
            expand=False,
        )
