import shlex
import argparse
from typing import Dict, Any, List, Union

from shell_ia.core import ShellCLIError


class CustomArgumentParser(argparse.ArgumentParser):
    """Classe customizada para os parsers dos comandos do shell.
    """

    def error(self, message: Union[str, None] = None):
        """Lança um erro de CLI

        Args:
            message (Union[str, None], optional): Mensagem do erro. Defaults to None.

        Raises:
            ShellCLIError: Erro lançado com a mensagem passada.
            ShellCLIError: Erro lançado com a mensagem padrão.
        """
        if message is None:
            raise ShellCLIError()

        raise ShellCLIError(message)
    
    def exit(self, status: int = 0, message: Union[str, None] = None):
        """Lança um erro de CLI caso haja alguma falha no parser do comando.

        Args:
            status (int, optional): Status do parser do comando. Defaults to 0.
            message (Union[str, None], optional): Mensagem de erro. Defaults to None.

        Raises:
            ShellCLIError: Erro lançado com a mensagem passada.
        """
        if status != 0:
            raise ShellCLIError(message or "Comando inválido")

        # TODO: corrigir comportamento ao chamar o comando com a flag '--help'
        # print("help")


def parse_ls(tokens: List[str]) -> Dict[str, Any]:
    """Parser para o comando 'ls'. Essa função analisa a entrada do usuário
    e faz a validação dela de acordo com a sintaxe e os parâmetros do comando,
    retornando os argumentos para a execução do comando.

    Args:
        tokens (List[str]): Tokens da entrada do usuário.

    Returns:
        Dict[str, Any]: Argumentos para a execução do comando.
    """
    parser = CustomArgumentParser(prog="ls", description="Lista itens do diretório.", add_help=True)
    parser.add_argument("-a", action="store_true", dest="show_hidden", help="Mostrar arquivos ocultos.")
    parser.add_argument("-l", action="store_true", dest="detailed", help="Formato de lista detalhada (longo).")
    parser.add_argument("path", nargs="?", default=".", help="Diretório para listar.")
    
    args = parser.parse_args(tokens[1:])

    return {
        "path": args.path,
        "show_hidden": args.show_hidden,
        "detailed": args.detailed,
    }


def parse_cp(tokens: List[str]) -> Dict[str, Any]:
    """Parser para o comando 'cp'. Essa função analisa a entrada do usuário
    e faz a validação dela de acordo com a sintaxe e os parâmetros do comando,
    retornando os argumentos para a execução do comando.

    Args:
        tokens (List[str]): Tokens da entrada do usuário.

    Returns:
        Dict[str, Any]: Argumentos para a execução do comando.
    """
    parser = CustomArgumentParser(prog="cp", description="Copia um item.", add_help=False)
    parser.add_argument("source", help="Caminho de origem.")
    parser.add_argument("target", help="Caminho de destino.")
    
    args = parser.parse_args(tokens[1:])
    return vars(args)


def parse_mv(tokens: List[str]) -> Dict[str, Any]:
    """Parser para o comando 'mv'. Essa função analisa a entrada do usuário
    e faz a validação dela de acordo com a sintaxe e os parâmetros do comando,
    retornando os argumentos para a execução do comando.

    Args:
        tokens (List[str]): Tokens da entrada do usuário.

    Returns:
        Dict[str, Any]: Argumentos para a execução do comando.
    """
    parser = CustomArgumentParser(prog="mv", description="Move um item.", add_help=False)
    parser.add_argument("source", help="Caminho de origem.")
    parser.add_argument("target", help="Caminho de destino.")
    
    args = parser.parse_args(tokens[1:])
    return vars(args)


def parse_rm(tokens: List[str]) -> Dict[str, Any]:
    """Parser para o comando 'rm'. Essa função analisa a entrada do usuário
    e faz a validação dela de acordo com a sintaxe e os parâmetros do comando,
    retornando os argumentos para a execução do comando.

    Args:
        tokens (List[str]): Tokens da entrada do usuário.

    Returns:
        Dict[str, Any]: Argumentos para a execução do comando.
    """
    parser = CustomArgumentParser(prog="rm", description="Remove um item.", add_help=False)
    parser.add_argument("path", help="Caminho do item a ser removido.")
    
    args = parser.parse_args(tokens[1:])
    return vars(args)


def parse_touch(tokens: List[str]) -> Dict[str, Any]:
    """Parser para o comando 'touch'. Essa função analisa a entrada do usuário
    e faz a validação dela de acordo com a sintaxe e os parâmetros do comando,
    retornando os argumentos para a execução do comando.

    Args:
        tokens (List[str]): Tokens da entrada do usuário.

    Returns:
        Dict[str, Any]: Argumentos para a execução do comando.
    """
    parser = CustomArgumentParser(prog="touch", description="Cria ou atualiza um arquivo.", add_help=False)
    parser.add_argument("path", help="Caminho do arquivo.")
    
    args = parser.parse_args(tokens[1:])
    return vars(args)


def parse_mkdir(tokens: List[str]) -> Dict[str, Any]:
    """Parser para o comando 'mkdir'. Essa função analisa a entrada do usuário
    e faz a validação dela de acordo com a sintaxe e os parâmetros do comando,
    retornando os argumentos para a execução do comando.

    Args:
        tokens (List[str]): Tokens da entrada do usuário.

    Returns:
        Dict[str, Any]: Argumentos para a execução do comando.
    """
    parser = CustomArgumentParser(prog="mkdir", description="Cria um diretório.", add_help=False)
    parser.add_argument("path", help="Caminho do diretório.")
    
    args = parser.parse_args(tokens[1:])
    return vars(args)


def parse_pwd(tokens: List[str]) -> Dict[str, Any]:
    """Parser para o comando 'pwd'. Essa função analisa a entrada do usuário
    e faz a validação dela de acordo com a sintaxe e os parâmetros do comando,
    retornando os argumentos para a execução do comando.

    Args:
        tokens (List[str]): Tokens da entrada do usuário.

    Returns:
        Dict[str, Any]: Argumentos para a execução do comando.
    """
    parser = CustomArgumentParser(prog="pwd", description="Imprime o diretório de trabalho atual.", add_help=False)
    args = parser.parse_args(tokens[1:])
    return vars(args)


def parse_cd(tokens: List[str]) -> Dict[str, Any]:
    """Parser para o comando 'cd'. Essa função analisa a entrada do usuário
    e faz a validação dela de acordo com a sintaxe e os parâmetros do comando,
    retornando os argumentos para a execução do comando.

    Args:
        tokens (List[str]): Tokens da entrada do usuário.

    Returns:
        Dict[str, Any]: Argumentos para a execução do comando.
    """
    parser = CustomArgumentParser(prog="cd", description="Navegação para outro diretório.", add_help=False)
    parser.add_argument("path", nargs="?", default="~", help="Diretório para mudar.")
    
    args = parser.parse_args(tokens[1:])
    return vars(args)


def parse_grep(tokens: List[str]) -> Dict[str, Any]:
    """Parser para o comando 'grep'. Essa função analisa a entrada do usuário
    e faz a validação dela de acordo com a sintaxe e os parâmetros do comando,
    retornando os argumentos para a execução do comando.

    Args:
        tokens (List[str]): Tokens da entrada do usuário.

    Returns:
        Dict[str, Any]: Argumentos para a execução do comando.
    """
    parser = CustomArgumentParser(prog="grep", description="Busca padrão de texto em arquivos do diretório.", add_help=False)
    parser.add_argument("pattern", nargs="?", help="Padrão buscado.")
    parser.add_argument("path", nargs="?", default=".", help="Diretório onde ocorrerá a busca.")
    parser.add_argument("-r", action="store_true", dest="recursive", help="Busca recursiva.")
    
    args = parser.parse_args(tokens[1:])
    return vars(args)


def parse_find(tokens: List[str]) -> Dict[str, Any]:
    """Parser para o comando 'find'. Essa função analisa a entrada do usuário
    e faz a validação dela de acordo com a sintaxe e os parâmetros do comando,
    retornando os argumentos para a execução do comando.

    Args:
        tokens (List[str]): Tokens da entrada do usuário.

    Returns:
        Dict[str, Any]: Argumentos para a execução do comando.
    """
    parser = CustomArgumentParser(prog="find", description="Busca por arquivos/diretórios cujo nome correspondam a algum padrão.", add_help=False)
    parser.add_argument("pattern", nargs="?", help="Padrão buscado.")
    parser.add_argument("path", nargs="?", default=".", help="Diretório onde ocorrerá a busca.")
    parser.add_argument("-r", action="store_true", dest="recursive", help="Busca recursiva.")
    
    args = parser.parse_args(tokens[1:])
    return vars(args)


def parse_read(tokens: List[str]) -> Dict[str, Any]:
    """Parser para o comando 'read'. Essa função analisa a entrada do usuário
    e faz a validação dela de acordo com a sintaxe e os parâmetros do comando,
    retornando os argumentos para a execução do comando.

    Args:
        tokens (List[str]): Tokens da entrada do usuário.

    Returns:
        Dict[str, Any]: Argumentos para a execução do comando.
    """
    parser = CustomArgumentParser(prog="read", description="Lê e imprime o conteúdo de um arquivo", add_help=False)
    parser.add_argument("path", nargs="?", help="Arquivo lido e impresso.")
    
    args = parser.parse_args(tokens[1:])
    return vars(args)


def parse_write(tokens: List[str]) -> Dict[str, Any]:
    """Parser para o comando 'write'. Essa função analisa a entrada do usuário
    e faz a validação dela de acordo com a sintaxe e os parâmetros do comando,
    retornando os argumentos para a execução do comando.

    Args:
        tokens (List[str]): Tokens da entrada do usuário.

    Returns:
        Dict[str, Any]: Argumentos para a execução do comando.
    """
    parser = CustomArgumentParser(prog="write", description="Escreve/anexa conteúdo a um arquivo", add_help=False)
    parser.add_argument("path", nargs="?", help="Caminho do arquivo que será escrito.")
    parser.add_argument("content", nargs="?", help="Conteúdo que será escrito no arquivo.")
    parser.add_argument("mode", nargs="?", help="Modo de escrita.")
    
    args = parser.parse_args(tokens[1:])
    return vars(args)


COMMAND_ALIAS_MAP = {
    "ls": parse_ls,
    "cd": parse_cd,
    "pwd": parse_pwd,
    "rm": parse_rm,
    "touch": parse_touch,
    "mkdir": parse_mkdir,
    "cp": parse_cp,
    "mv": parse_mv,
    "grep": parse_grep,
    "find": parse_find,
    "read": parse_read,
    "write": parse_write,
}


def parse_cli_command(user_input: str) -> Union[Dict[str, Any], None]:
    """Fazer o parser do comando.

    Args:
        user_input (str): Entrada do usuário.

    Returns:
        Union[Dict[str, Any], None]: Dicionário com o comando e os argumentos
        do comando.
    """
    try:
        tokens = shlex.split(user_input)
    except ValueError:
        return None

    if not tokens:
        return None
        
    cmd = tokens[0]

    try:
        func = COMMAND_ALIAS_MAP[cmd]
        args = func(tokens)
        
        return {
            "cmd": cmd,
            "args": args,
        }
    
    except Exception as e:
        raise e
