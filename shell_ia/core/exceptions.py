from shell_ia.utils import style_text

MESSAGE_DEFAULT = "Um problema inesperado ocorreu no Shell-IA."


class ShellIAError(Exception):
    def __init__(self, message: str = MESSAGE_DEFAULT):
        super().__init__(message)

        message_prefix = style_text("Erro", "red bold")
        message_suffix = style_text(message, "white bold")

        self.message = f"{message_prefix}: {message_suffix}"
