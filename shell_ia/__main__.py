from . import repl
from . import state


def main():
    shell_state = state.ShellState()
    repl.start_loop(shell_state)


if __name__ == "__main__":
    main()
