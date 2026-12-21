"""Hierarquia de exceções de domínio do Shell-IA."""

DEFAULT_MESSAGE = "Uma falha inesperada ocorreu no Shell-IA"
CONFIGURATION_DEFAULT_MESSAGE = "Falha ao carregar as configurações do Shell-IA"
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
PROCESS_NOT_FOUND_DEFAULT_MESSAGE = 'Processo com PID "{}" não encontrado'
TIMEOUT_EXPIRED_DEFAULT_MESSAGE = "Tempo de espera de {} expirou"
HOST_WITHOUT_RESPONSE_DEFAULT_MESSAGE = 'O host "{}" não respondeu'
LLM_TOOLING_DEFAULT_MESSAGE = "Cliente LLM não inicializado. Chave de API ausente ou inválida"


class ShellIAError(Exception):
    """Exceção base para todos os erros controlados do Shell-IA.

    Attributes:
        message (str): Mensagem descritiva do erro exibida ao usuário.
    """

    def __init__(self, message: str = DEFAULT_MESSAGE) -> None:
        """Inicializa a exceção com uma mensagem padrão ou personalizada.

        Args:
            message (str, optional): Mensagem descritiva do erro. Padrão é ``DEFAULT_MESSAGE``.
        """
        super().__init__(message)
        self.message = message

    def format(self, *args: object, **kwargs: object) -> "ShellIAError":
        """Interpola argumentos na mensagem da exceção e atualiza ``self.args``.

        Args:
            *args (object): Argumentos posicionais para formatação via ``str.format``.
            **kwargs (object): Argumentos nomeados para formatação via ``str.format``.

        Returns:
            ShellIAError: Própria instância da exceção com a mensagem atualizada.
        """
        self.message = self.message.format(*args, **kwargs)
        self.args = (self.message,)
        return self


class ConfigurationError(ShellIAError):
    """Lançada quando há erro nas variáveis de ambiente ou configurações da aplicação."""

    def __init__(self, message: str = CONFIGURATION_DEFAULT_MESSAGE) -> None:
        """Inicializa a exceção de configuração.

        Args:
            message (str, optional): Detalhe do erro de configuração.
        """
        super().__init__(message)


class ShellSecurityError(ShellIAError):
    """Lançada quando uma política de segurança do shell é violada."""

    def __init__(self, message: str = SHELL_SECURITY_DEFAULT_MESSAGE) -> None:
        """Inicializa a exceção de segurança.

        Args:
            message (str, optional): Descrição da violação de segurança.
        """
        super().__init__(message)


class SystemSupportError(ShellIAError):
    """Lançada quando o sistema operacional atual não é suportado pelo shell."""

    def __init__(self, message: str = SYSTEM_SUPPORT_DEFAULT_MESSAGE) -> None:
        """Inicializa a exceção de plataforma não suportada.

        Args:
            message (str, optional): Mensagem ou template de erro de plataforma.
        """
        super().__init__(message)


class ShellCLIError(ShellIAError):
    """Lançada quando a entrada não corresponde à sintaxe válida de um comando direto."""

    def __init__(self, message: str = SHELL_CLI_DEFAULT_MESSAGE) -> None:
        """Inicializa a exceção de sintaxe de CLI.

        Args:
            message (str, optional): Descrição do erro de sintaxe.
        """
        super().__init__(message)


class LLMToolingError(ShellIAError):
    """Lançada quando ocorre falha na comunicação ou processamento de ferramentas pelo LLM."""

    def __init__(self, message: str = LLM_TOOLING_DEFAULT_MESSAGE) -> None:
        """Inicializa a exceção de integração com o LLM.

        Args:
            message (str, optional): Mensagem de falha do cliente LLM.
        """
        super().__init__(message)


class LLMToolingResponse(ShellIAError):
    """Sinaliza uma resposta em linguagem natural retornada pelo LLM sem chamadas de função."""

    def __init__(self, message: str) -> None:
        """Inicializa a resposta textual do LLM.

        Args:
            message (str): Texto retornado pelo modelo para exibição ao usuário.
        """
        super().__init__(message)


class ShellExit(ShellIAError):
    """Sinaliza o encerramento voluntário da sessão do REPL."""

    def __init__(self) -> None:
        """Inicializa a exceção de saída do shell."""
        super().__init__("")


class PathNotFoundError(ShellIAError):
    """Lançada quando um arquivo ou diretório referenciado não existe."""

    def __init__(self, message: str = PATH_NOT_FOUND_DEFAULT_MESSAGE) -> None:
        """Inicializa a exceção de caminho inexistente.

        Args:
            message (str, optional): Mensagem ou template indicando o caminho não encontrado.
        """
        super().__init__(message)


class PermissionDeniedError(ShellIAError):
    """Lançada quando uma operação viola permissões do SO ou a sandbox ``$HOME``."""

    def __init__(self, message: str = PERMISSION_DENIED_DEFAULT_MESSAGE) -> None:
        """Inicializa a exceção de permissão negada.

        Args:
            message (str, optional): Mensagem ou template de permissão negada.
        """
        super().__init__(message)


class PathNotADirectoryError(ShellIAError):
    """Lançada quando se espera um diretório mas o caminho aponta para outro tipo de item."""

    def __init__(self, message: str = PATH_NOT_A_DIRECTORY_DEFAULT_MESSAGE) -> None:
        """Inicializa a exceção de caminho que não é diretório.

        Args:
            message (str, optional): Mensagem ou template indicando o caminho inválido.
        """
        super().__init__(message)


class PathNotAFileError(ShellIAError):
    """Lançada quando se espera um arquivo regular mas o caminho não corresponde a um arquivo."""

    def __init__(self, message: str = PATH_NOT_A_FILE_DEFAULT_MESSAGE) -> None:
        """Inicializa a exceção de caminho que não é arquivo.

        Args:
            message (str, optional): Mensagem ou template indicando o caminho inválido.
        """
        super().__init__(message)


class SymbolicLinkLoopError(ShellIAError):
    """Lançada ao detectar um ciclo de links simbólicos na resolução de caminhos."""

    def __init__(self, message: str = SYMBOLIC_LINK_LOOP_DEFAULT_MESSAGE) -> None:
        """Inicializa a exceção de loop de link simbólico.

        Args:
            message (str, optional): Mensagem ou template do erro.
        """
        super().__init__(message)


class ExpandPathError(ShellIAError):
    """Lançada quando não é possível expandir ``~`` ou variáveis de caminho."""

    def __init__(self, message: str = EXPAND_PATH_DEFAULT_MESSAGE) -> None:
        """Inicializa a exceção de expansão de caminho.

        Args:
            message (str, optional): Mensagem ou template do erro.
        """
        super().__init__(message)


class DirectoryExistsError(ShellIAError):
    """Lançada ao tentar criar um diretório que já existe."""

    def __init__(self, message: str = DIRECTORY_EXISTS_DEFAULT_MESSAGE) -> None:
        """Inicializa a exceção de diretório já existente.

        Args:
            message (str, optional): Mensagem ou template do erro.
        """
        super().__init__(message)


class ProcessNotFoundError(ShellIAError):
    """Lançada quando não existe processo ativo com o PID especificado."""

    def __init__(self, message: str = PROCESS_NOT_FOUND_DEFAULT_MESSAGE) -> None:
        """Inicializa a exceção de processo não encontrado.

        Args:
            message (str, optional): Mensagem ou template contendo o PID.
        """
        super().__init__(message)


class TimeoutExpiredError(ShellIAError):
    """Lançada quando uma operação excede o tempo limite configurado."""

    def __init__(self, message: str = TIMEOUT_EXPIRED_DEFAULT_MESSAGE) -> None:
        """Inicializa a exceção de timeout excedido.

        Args:
            message (str, optional): Mensagem ou template indicando o tempo limite.
        """
        super().__init__(message)


class HostWithoutResponseError(ShellIAError):
    """Lançada quando um host não responde ao teste de conectividade."""

    def __init__(self, message: str = HOST_WITHOUT_RESPONSE_DEFAULT_MESSAGE) -> None:
        """Inicializa a exceção de host sem resposta.

        Args:
            message (str, optional): Mensagem ou template indicando o host.
        """
        super().__init__(message)
