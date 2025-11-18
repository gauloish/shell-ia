import shlex
import argparse
from typing import Dict, Any, List

# ----------------------------------------------------------------------
# 1. EXCEÇÃO CUSTOMIZADA DE PARSING
#    Usada para capturar erros do argparse e impedir que ele encerre o programa.
# ----------------------------------------------------------------------


class ShellCLIError(Exception):
    """
    Exceção customizada para erros de sintaxe CLI (modo de teste).
    É lançada quando argparse falha ou o usuário pede --help.
    """
    pass

# ----------------------------------------------------------------------
# 2. PARSER CUSTOMIZADO PARA INIBIR SAÍDA DO PROGRAMA
#    O argparse lança SystemExit ao encontrar um erro ou --help.
#    Substituímos o método "exit" para lançar nossa exceção customizada.
# ----------------------------------------------------------------------


class CustomArgumentParser(argparse.ArgumentParser):
    """ArgumentParser que levanta uma exceção em vez de chamar sys.exit()."""
    def error(self, message):
        raise ShellCLIError(f"Erro de sintaxe: {message}")
    
    def exit(self, status=0, message=None):
        if status != 0:
            raise ShellCLIError(f"Erro de execução: {message or "Comando inválido"}")
        # Se for status 0 (sucesso ou help), tratamos como um erro de sintaxe para o executor.
        raise ShellCLIError(message or "Ajuda solicitada. Nenhuma ação executada.")

# ----------------------------------------------------------------------
# 3. PARSERS INDIVIDUAIS
#    Cada função configura e chama seu parser específico.
# ----------------------------------------------------------------------


def parse_ls(tokens: List[str]) -> Dict[str, Any]:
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
    parser = CustomArgumentParser(prog="cp", description="Copia um item.", add_help=False)
    parser.add_argument("source", help="Caminho de origem.")
    parser.add_argument("target", help="Caminho de destino.")
    
    args = parser.parse_args(tokens[1:])
    return vars(args)


def parse_mv(tokens: List[str]) -> Dict[str, Any]:
    parser = CustomArgumentParser(prog="mv", description="Move um item.", add_help=False)
    parser.add_argument("source", help="Caminho de origem.")
    parser.add_argument("target", help="Caminho de destino.")
    
    args = parser.parse_args(tokens[1:])
    return vars(args)


def parse_rm(tokens: List[str]) -> Dict[str, Any]:
    parser = CustomArgumentParser(prog="rm", description="Remove um item.", add_help=False)
    # parser.add_argument("-r", action="store_true", dest="recursive", help="Remoção recursiva (para diretórios não vazios).")
    parser.add_argument("path", help="Caminho do item a ser removido.")
    
    args = parser.parse_args(tokens[1:])
    return vars(args)


def parse_touch(tokens: List[str]) -> Dict[str, Any]:
    parser = CustomArgumentParser(prog="touch", description="Cria ou atualiza um arquivo.", add_help=False)
    parser.add_argument("path", help="Caminho do arquivo.")
    
    args = parser.parse_args(tokens[1:])
    return vars(args)


def parse_mkdir(tokens: List[str]) -> Dict[str, Any]:
    parser = CustomArgumentParser(prog="mkdir", description="Cria um diretório.", add_help=False)
    parser.add_argument("path", help="Caminho do diretório.")
    
    args = parser.parse_args(tokens[1:])
    return vars(args)


def parse_pwd(tokens: List[str]) -> Dict[str, Any]:
    parser = CustomArgumentParser(prog="pwd", description="Imprime o diretório de trabalho atual.", add_help=False)
    args = parser.parse_args(tokens[1:])
    return vars(args)


def parse_cd(tokens: List[str]) -> Dict[str, Any]:
    parser = CustomArgumentParser(prog="cd", description="Navegação para outro diretório.", add_help=False)
    parser.add_argument("path", nargs="?", default="~", help="Diretório para mudar.")
    
    args = parser.parse_args(tokens[1:])
    return vars(args)


def parse_grep(tokens: List[str]) -> Dict[str, Any]:
    parser = CustomArgumentParser(prog="grep", description="Busca padrão de texto em arquivos do diretório.", add_help=False)
    parser.add_argument("pattern", nargs="?", help="Padrão buscado.")
    parser.add_argument("path", nargs="?", default=".", help="Diretório onde ocorrerá a busca.")
    parser.add_argument("-r", action="store_true", dest="recursive", help="Busca recursiva.")
    
    args = parser.parse_args(tokens[1:])
    return vars(args)


def parse_find(tokens: List[str]) -> Dict[str, Any]:
    parser = CustomArgumentParser(prog="find", description="Busca por arquivos/diretórios cujo nome correspondam a algum padrão.", add_help=False)
    parser.add_argument("pattern", nargs="?", help="Padrão buscado.")
    parser.add_argument("path", nargs="?", default=".", help="Diretório onde ocorrerá a busca.")
    parser.add_argument("-r", action="store_true", dest="recursive", help="Busca recursiva.")
    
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
}


def parse_cli_command(user_input: str) -> Dict[str, Any] | None:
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
    
    except Exception:
        return None
