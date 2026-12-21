"""Parser de linha de comando não-destrutivo utilizado para detecção de comandos diretos."""

import argparse
import inspect
import shlex
from typing import Any, NoReturn

from shell_ia.core.exceptions import ShellCLIError


class CommandParser(argparse.ArgumentParser):
    """Especialização de ``argparse.ArgumentParser`` que nunca encerra o processo.

    Erros de sintaxe ou argumentos desconhecidos levantam ``ShellCLIError`` em vez
    de imprimir mensagens no ``stderr`` ou chamar ``sys.exit()``, permitindo que
    entradas em linguagem natural sejam redirecionadas com segurança ao LLM.
    """

    def __init__(self, prog: str | None = None) -> None:
        """Inicializa o parser desabilitando ajuda automática e saída abrupta.

        Args:
            prog (str | None, optional): Nome do comando exibido em mensagens internas.
                Padrão é ``None``.
        """
        kwargs: dict[str, Any] = {
            "prog": prog,
            "add_help": False,
            "exit_on_error": False,
        }
        # Python 3.14+ habilita cores ANSI por padrão em format_usage(), quebrando alinhamento Rich.
        if "color" in inspect.signature(argparse.ArgumentParser.__init__).parameters:
            kwargs["color"] = False

        super().__init__(**kwargs)

    def error(self, message: str) -> NoReturn:
        """Converte qualquer erro de parsing do ``argparse`` em ``ShellCLIError``.

        Args:
            message (str): Mensagem de erro produzida pelo ``argparse``.

        Raises:
            ShellCLIError: Sempre lançada para impedir impressão no ``stderr`` e ``SystemExit``.
        """
        raise ShellCLIError(message)

    def exit(self, status: int = 0, message: str | None = None) -> NoReturn:
        """Impede que o ``argparse`` encerre o processo do REPL via ``sys.exit``.

        Args:
            status (int, optional): Código de saída solicitado pelo ``argparse``. Padrão é ``0``.
            message (str | None, optional): Mensagem opcional associada à saída. Padrão é ``None``.

        Raises:
            ShellCLIError: Sempre lançada no lugar de ``SystemExit``.
        """
        raise ShellCLIError(message or "")

    def parse_args(self, args=None, namespace=None):  # type: ignore[override]
        """Analisa argumentos convertendo falhas de ``argparse`` em ``ShellCLIError``.

        Args:
            args (Sequence[str] | None, optional): Lista de tokens a analisar.
            namespace (argparse.Namespace | None, optional): Namespace alvo.

        Returns:
            argparse.Namespace: Namespace preenchido com os argumentos validados.

        Raises:
            ShellCLIError: Se os argumentos forem inválidos ou não reconhecidos.
        """
        try:
            return super().parse_args(args=args, namespace=namespace)
        except argparse.ArgumentError as exc:
            raise ShellCLIError(str(exc)) from exc

    def tokenize(self, user_input: str) -> list[str]:
        """Divide a entrada do usuário em tokens seguindo regras POSIX de aspas.

        Args:
            user_input (str): Texto bruto digitado no prompt.

        Returns:
            list[str]: Lista de tokens extraídos ou lista vazia se houver erro de aspas.
        """
        try:
            return shlex.split(user_input)
        except ValueError:
            return []
