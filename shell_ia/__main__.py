import sys
import os

from dotenv import load_dotenv

from . import repl
from . import state

load_dotenv()

if not os.getenv("GEMINI_API_KEY"):
    print("Você precisa definir uma chave GEMINI_API_KEY para executar o Shell-IA!!!")
    sys.exit(0)

version = (
    sys.version_info.major,
    sys.version_info.minor,
)

if version != (3, 13):
    print("A versão 3.13 do Python é necessário para executar o Shell-IA!!!")
    sys.exit(0)


def main():
    shell_state = state.ShellState()
    repl.start_loop(shell_state)


if __name__ == "__main__":
    main()
