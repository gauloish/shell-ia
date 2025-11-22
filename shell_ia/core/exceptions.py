DEFAULT_MESSAGE = "Uma falha inesperada ocorreu no Shell-IA"
SHELL_SECURITY_DEFAULT_MESSAGE = "Uma falha de segurança ocorreu no Shell-IA"
SYSTEM_SUPPORT_DEFAULT_MESSAGE = "O Shell-IA não foi projetado para executar na plataforma {}"
SHELL_CLI_DEFAULT_MESSAGE = "Erro de sintaxe do comando no Shell-IA"
PATH_NOT_FOUND_DEFAULT_MESSAGE = "O caminho {} não foi encontrado"
PERMISSION_DENIED_DEFAULT_MESSAGE = "Permissão negada ao acessar o caminho {}"
PATH_NOT_A_DIRECTORY_DEFAULT_MESSAGE = "O caminho {} não é um diretório"
PATH_NOT_A_FILE_DEFAULT_MESSAGE = "O caminho {} não é um arquivo"
SYMBOLIC_LINK_LOOP_DEFAULT_MESSAGE = "Loop de link simbólico detectado no caminho {}"
EXPAND_PATH_DEFAULT_MESSAGE = "Não foi possível expandir o caminho {}"
DIRECTORY_EXISTS_DEFAULT_MESSAGE = "O diretório {} já existe"
PROCESS_NOT_FOUND_DEFAULT_MESSAGE = "Processo com PID \"{}\" não encontrado"
TIMEOUT_EXPIRED_DEFAULT_MESSAGE = "Tempo de espera de {} expirou"
HOST_WITHOUT_RESPONSE_DEFAULT_MESSAGE = "O host \"{}\" não respondeu"
LLM_TOOLING_DEFAULT_MESSAGE = "Cliente Gemini não inicializado. Chave API ausente ou inválida"


class ShellIAError(Exception):
    def __init__(self, message: str = DEFAULT_MESSAGE):
        super().__init__(message)
        self.message = message

    def format(self, *args, **kwargs):
        self.message = self.message.format(*args, **kwargs)
        return self


# Exceções do Shell
class ShellSecurityError(ShellIAError):
    def __init__(self, message: str = SHELL_SECURITY_DEFAULT_MESSAGE):
        super().__init__(message)


class SystemSupportError(ShellIAError):
    def __init__(self, message: str = SYSTEM_SUPPORT_DEFAULT_MESSAGE):
        super().__init__(message)


class ShellCLIError(ShellIAError):
    def __init__(self, message: str = SHELL_CLI_DEFAULT_MESSAGE):
        super().__init__(message)


class LLMToolingError(ShellIAError):
    def __init__(self, message: str = LLM_TOOLING_DEFAULT_MESSAGE):
        super().__init__(message)


class LLMToolingResponse(ShellIAError):
    def __init__(self, message: str):
        super().__init__(message)


class ShellExit(ShellIAError):
    def __init__(self):
        super().__init__()


# Exceções dos Comandos
class PathNotFoundError(ShellIAError):
    def __init__(self, message: str = PATH_NOT_FOUND_DEFAULT_MESSAGE):
        super().__init__(message)


class PermissionDeniedError(ShellIAError):
    def __init__(self, message: str = PERMISSION_DENIED_DEFAULT_MESSAGE):
        super().__init__(message)


class PathNotADirectoryError(ShellIAError):
    def __init__(self, message: str = PATH_NOT_A_DIRECTORY_DEFAULT_MESSAGE):
        super().__init__(message)


class PathNotAFileError(ShellIAError):
    def __init__(self, message: str = PATH_NOT_A_FILE_DEFAULT_MESSAGE):
        super().__init__(message)


class SymbolicLinkLoopError(ShellIAError):
    def __init__(self, message: str = SYMBOLIC_LINK_LOOP_DEFAULT_MESSAGE):
        super().__init__(message)


class ExpandPathError(ShellIAError):
    def __init__(self, message: str = EXPAND_PATH_DEFAULT_MESSAGE):
        super().__init__(message)


class DirectoryExistsError(ShellIAError):
    def __init__(self, message: str = DIRECTORY_EXISTS_DEFAULT_MESSAGE):
        super().__init__(message)


class ProcessNotFoundError(ShellIAError):
    def __init__(self, message: str = PROCESS_NOT_FOUND_DEFAULT_MESSAGE):
        super().__init__(message)


class TimeoutExpiredError(ShellIAError):
    def __init__(self, message: str = TIMEOUT_EXPIRED_DEFAULT_MESSAGE):
        super().__init__(message)


class HostWithoutResponseError(ShellIAError):
    def __init__(self, message: str = HOST_WITHOUT_RESPONSE_DEFAULT_MESSAGE):
        super().__init__(message)
