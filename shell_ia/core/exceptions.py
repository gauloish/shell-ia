message_default = "Erro inesperado no Shell-IA."


class ShellIAError(Exception):
    def __init__(self, message: str = message_default):
        super().__init__(message)
        self.message = message
