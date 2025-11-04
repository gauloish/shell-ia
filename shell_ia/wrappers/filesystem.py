# Em shell_ia/wrappers/filesystem.py

from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.columns import Columns
from shell_ia.core.command import BaseCommand
from shell_ia.state import ShellState
from shell_ia.core.exceptions import ShellIAError
from shell_ia.utils.format import style_text
from ._fs_impl import list_items_logic, _format_permissions


class ListItemsCommand(BaseCommand):
    """
    Implementa o comando 'ls' / 'dir'. Lista conteúdo de um diretório.
    """
    name = "list_items"

    def execute(self, state: ShellState,
                console: Console,
                path: str = '.',
                detailed: bool = False,
                show_hidden: bool = False):
        """
        Lista arquivos e diretórios em um caminho específico.
        
        Args:
            state (ShellState): Estado do shell.
            console (Console): Console Rich para formatação de saída.
            path (str): O caminho do diretório a ser listado. Padrão é '.'.
            detailed (bool): Se True, mostra formato longo com detalhes (ls -l).
            show_hidden (bool): Se True, mostra arquivos e pastas ocultos (ls -a).
        """
        try:
            # 1. Resolução e Validação do Caminho
            resolved_path = state.resolve_path(path)
            
            if not resolved_path.exists():
                raise ShellIAError(f"O diretório '{path}' não existe.")
            
            if not resolved_path.is_dir():
                # Se for um arquivo, não listamos, apenas mostramos a informação do arquivo em si
                file_info = list_items_logic(resolved_path.parent, show_hidden=True)
                # Opcional: Implementar uma exibição de arquivo único aqui
                self._print_simple_list(resolved_path.parent, console, file_info, highlight_name=resolved_path.name)
                return

            # 2. Executa a Lógica (coleta os dados)
            items_data = list_items_logic(resolved_path, show_hidden)
            
            # 3. Formatação da Saída (Usando Rich)
            if detailed:
                self._print_detailed_list(resolved_path, console, items_data)
            else:
                self._print_simple_list(resolved_path, console, items_data)

        except PermissionError as e:
            # Lança a exceção customizada para o Executor
            raise PermissionDeniedError(f"Acesso negado para listar o diretório '{path}'.")
        except PathNotFoundError:
             # A exceção é lançada acima se não existir, e aqui é tratada pelo executor
             raise
        except Exception as e:
            # Captura exceções genéricas (ex: problemas no I/O)
            raise CommandExecutionError(f"Falha inesperada ao listar itens: {e}")

    # --- Métodos de Formatação (Internal View Logic) ---

    def _get_item_style(self, item_data: Dict[str, Any]) -> str:
        """Determina a cor e o ícone com base no tipo de arquivo."""
        if item_data['is_dir']:
            return ":file_folder: [bold blue]", "[bold blue]"
        if item_data['is_symlink']:
            return ":link: [cyan]", "[cyan]"
        # Podemos adicionar mais lógica aqui (ex: .py é amarelo)
        return ":page_facing_up: [white]", "[white]"

    def _print_simple_list(self, path: pathlib.Path, console: Console, items_data: List[Dict], highlight_name: str | None = None):
        """Imprime a lista de arquivos em colunas (ls simples)."""
        items_output = []
        for item in items_data:
            icon_style, text_style = self._get_item_style(item)
            
            name_to_style = item['name']
            if highlight_name and item['name'] == highlight_name:
                 text_style = "bold yellow on default" # Destaca o arquivo único

            # Usamos style_text para segurança
            styled_name = style_text(name_to_style, text_style)
            items_output.append(f"{icon_style} {styled_name}")
        
        # O Panel e Columns criam uma saída responsiva e organizada
        console.print(Panel(
            Columns(items_output, equal=True, width=15),
            title=f"Conteúdo de [green]{path}[/green]",
            border_style="dim"
        ))


    def _print_detailed_list(self, path: pathlib.Path, console: Console, items_data: List[Dict]):
        """Imprime a lista detalhada em formato de tabela (ls -l)."""
        from rich.table import Table

        table = Table(
            title=f"Detalhes de [green]{path}[/green]", 
            show_header=True, 
            header_style="bold magenta", 
            border_style="dim"
        )
        
        # Define as colunas
        table.add_column("Permissões", style="dim", width=12)
        table.add_column("Tamanho", justify="right", style="cyan", width=10)
        table.add_column("Data Mod.", style="magenta", width=15)
        table.add_column("Nome", style="bold", no_wrap=True)

        for item in items_data:
            # Obtém o estilo visual do nome
            icon_style, text_style = self._get_item_style(item)
            
            # Formata a linha
            table.add_row(
                _format_permissions(item['mode']),
                style_text(str(item['size']), "dim cyan"),
                item['modified'],
                f"{icon_style} {style_text(item['name'], text_style)}",
            )
                
        console.print(table)