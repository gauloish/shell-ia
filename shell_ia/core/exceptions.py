MESSAGE_DEFAULT = "Um problema inesperado ocorreu no Shell-IA."


class ShellIAError(Exception):
    def __init__(self, message: str = MESSAGE_DEFAULT):
        super().__init__(message)
        self.message = message
