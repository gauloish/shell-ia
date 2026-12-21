"""Wrapper do comando ``grep`` para busca de expressões regulares em arquivos de texto."""

import re
import unicodedata
from pathlib import Path

from rich.console import Console

from shell_ia.core.command import SafeCommand
from shell_ia.core.exceptions import (
    PathNotFoundError,
    PermissionDeniedError,
    ShellIAError,
)
from shell_ia.state import ShellState
from shell_ia.tools.buffer import OutputBuffer
from shell_ia.tools.parser import CommandParser
from shell_ia.utils.format import format_response, style_path, style_text, style_texts

MAX_LENGTH = 80
DEFAULT_MAX_FILE_SIZE_BYTES = 5 * 1024 * 1024
BINARY_SNIFF_BYTES = 8192


class FindTextCommand(SafeCommand):
    """Implementa o comando ``grep`` buscando expressões regulares em arquivos de texto."""

    name = "grep"
    category = "Busca"

    def __init__(self) -> None:
        """Configura o parser de argumentos para o comando ``grep``."""
        super().__init__()
        self.parser = CommandParser(prog=self.name)
        self.parser.add_argument("pattern", type=str)
        self.parser.add_argument("path", nargs="?", default=".", type=str)
        self.parser.add_argument("-r", action="store_true", dest="recursive")

    def execute(
        self,
        state: ShellState,
        console: Console,
        pattern: str,
        path: str = ".",
        recursive: bool = False,
    ) -> None:
        """Busca por ``pattern`` (regex) nos arquivos de texto em ``path``.

        Ignora automaticamente arquivos binários ou que ultrapassem o limite configurado
        em ``SHELL_IA_MAX_FILE_SIZE_MB``.

        Args:
            state (ShellState): Estado atual do shell.
            console (Console): Console Rich para impressão das correspondências.
            pattern (str): Expressão regular pesquisada linha a linha.
            path (str, optional): Arquivo único ou diretório onde a busca ocorre. Padrão é ``"."``.
            recursive (bool, optional): Se ``True``, percorre subdiretórios recursivamente.
                Padrão é ``False``.

        Raises:
            PathNotFoundError: Se o caminho informado não existir.
            PermissionDeniedError: Se faltar permissão para acessar o caminho.
            ShellIAError: Se ``pattern`` for uma regex inválida ou ocorrer falha de E/S.
        """
        resolved_path = state.resolve_path(path)

        if not resolved_path.exists():
            raise PathNotFoundError().format(style_path(resolved_path))

        try:
            regex = re.compile(pattern)
        except re.error as exc:
            raise ShellIAError(f'Expressão regular inválida "{pattern}": {exc}') from exc

        try:
            files = self.get_files(resolved_path, recursive)
        except PermissionError as exc:
            raise PermissionDeniedError().format(style_path(resolved_path)) from exc
        except OSError as exc:
            raise ShellIAError('Não foi possível buscar pelo padrão "{}" em {}').format(
                pattern,
                style_path(resolved_path),
            ) from exc

        max_bytes = (
            state.settings.max_file_size_bytes
            if state.settings is not None
            else DEFAULT_MAX_FILE_SIZE_BYTES
        )

        found_matches = False
        buffer = OutputBuffer()

        for file in files:
            content = self._read_searchable_text(file, max_bytes)
            if content is None:
                continue

            results: list[str] = []
            for line_number, raw_line in enumerate(content.splitlines(), start=1):
                line = self.clean_line(raw_line)
                match = regex.search(line)
                if match:
                    results.append(
                        f"{style_text(str(line_number), 'bold white')}. "
                        f"{self.highlight_match(line, match)}"
                    )

            if results:
                found_matches = True
                buffer.insert(
                    format_response(
                        title=(
                            f"{style_text('Correspondências em', 'bold white')} {style_path(file)}"
                        ),
                        message=results,
                    )
                )

        if not found_matches:
            buffer.insert(
                format_response(
                    message=(
                        f'O padrão "{style_text(pattern, "bold purple")}" '
                        f"não foi encontrado em {style_path(resolved_path)}."
                    )
                )
            )

        buffer.print(state, console)

    def _read_searchable_text(self, file: Path, max_bytes: int) -> str | None:
        """Lê o conteúdo de um arquivo caso ele seja textual e esteja dentro do limite de tamanho.

        Args:
            file (Path): Caminho do arquivo candidato à busca.
            max_bytes (int): Tamanho máximo permitido em bytes.

        Returns:
            str | None: Conteúdo decodificado em UTF-8 ou ``None`` se o arquivo for
            binário, grande demais ou ilegível.
        """
        try:
            if file.stat().st_size > max_bytes:
                return None

            with file.open("rb") as raw_file:
                sample = raw_file.read(BINARY_SNIFF_BYTES)
            if b"\x00" in sample:
                return None

            return file.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            return None

    def clean_line(self, line: str) -> str:
        """Normaliza a linha removendo caracteres de controle e quebras invisíveis.

        Args:
            line (str): Linha original lida do arquivo.

        Returns:
            str: Linha saneada pronta para busca e renderização.
        """
        line = unicodedata.normalize("NFC", line)
        line = "".join(char for char in line if char.isprintable() or char in "\n\t")
        line = re.sub(r"[\x00-\x08\x0B-\x0C\x0E-\x1F\x7F]", "", line)
        return line.replace("\r", "")

    def get_files(self, path: Path, recursive: bool) -> list[Path]:
        """Coleta os arquivos regulares disponíveis a partir de ``path``.

        Args:
            path (Path): Arquivo ou diretório base.
            recursive (bool): Se ``True``, coleta recursivamente em subdiretórios.

        Returns:
            list[Path]: Lista ordenada de caminhos de arquivos regulares.
        """
        if path.is_file():
            return [path]

        if path.is_dir():
            candidates = path.rglob("*") if recursive else path.iterdir()
            return sorted(
                (item for item in candidates if item.is_file()),
                key=lambda item: str(item).lower(),
            )

        return []

    def highlight_match(self, line: str, match: re.Match[str]) -> str:
        """Destaca a correspondência encontrada, truncando linhas longas ao redor do trecho.

        Args:
            line (str): Linha completa de texto.
            match (re.Match[str]): Objeto de correspondência da expressão regular.

        Returns:
            str: Linha estilizada com tags Rich destacando o trecho correspondente.
        """
        start, end = match.span()

        if len(line) <= MAX_LENGTH:
            return style_texts(
                (line[:start], "bright_black"),
                (line[start:end], "bold purple"),
                (line[end:], "bright_black"),
            )

        context_before = 15
        window_start = max(0, start - context_before)
        window_end = min(len(line), window_start + MAX_LENGTH)

        segments: list[tuple[str, str]] = []
        if window_start > 0:
            segments.append(("[...]", "white"))

        if start > window_start:
            segments.append((line[window_start:start], "bright_black"))

        highlight_end = min(end, window_end)
        segments.append((line[start:highlight_end], "bold purple"))

        if highlight_end < window_end:
            segments.append((line[highlight_end:window_end], "bright_black"))

        if window_end < len(line):
            segments.append(("[...]", "white"))

        return style_texts(*segments)
