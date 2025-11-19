import shlex
import argparse
from typing import List, Union


class ArgumentParser(argparse.ArgumentParser):
    """Classe especializada para 'argparse.ArgumentParser'.
    """

    def __init__(self, prog: Union[str, None] = None):
        """Simplifica a inicialização dos parsers.

        Args:
            prog (str): Nome do comando.
        """
        super().__init__(prog=prog, add_help=False, exit_on_error=False)

    def tokenize_user_input(self, user_input: str) -> List[str]:
        """Tokeniza a entrada do usuário para o parser.

        Args:
            user_input (str): Entrada do usuário.

        Returns:
            List[str]: Tokens da entrada.
        """
        try:
            tokens = shlex.split(user_input)
        except Exception:
            tokens = []
        
        return tokens
