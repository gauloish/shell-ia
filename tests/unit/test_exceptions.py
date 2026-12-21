"""Testes unitários para a hierarquia de exceções de domínio do Shell-IA."""

import pytest

from shell_ia.core.exceptions import (
    ConfigurationError,
    DirectoryExistsError,
    ExpandPathError,
    HostWithoutResponseError,
    LLMToolingError,
    LLMToolingResponse,
    PathNotADirectoryError,
    PathNotAFileError,
    PathNotFoundError,
    PermissionDeniedError,
    ProcessNotFoundError,
    ShellCLIError,
    ShellExit,
    ShellIAError,
    ShellSecurityError,
    SymbolicLinkLoopError,
    SystemSupportError,
    TimeoutExpiredError,
)


@pytest.mark.parametrize(
    "exc_cls",
    [
        ShellIAError,
        ConfigurationError,
        ShellSecurityError,
        SystemSupportError,
        ShellCLIError,
        LLMToolingError,
        PathNotFoundError,
        PermissionDeniedError,
        PathNotADirectoryError,
        PathNotAFileError,
        SymbolicLinkLoopError,
        ExpandPathError,
        DirectoryExistsError,
        ProcessNotFoundError,
        TimeoutExpiredError,
        HostWithoutResponseError,
    ],
)
def test_exception_subclass_inherits_shell_ia_error_and_has_default_message(
    exc_cls: type[ShellIAError],
) -> None:
    """Verifica que todas as exceções herdam de ``ShellIAError`` com mensagem não vazia."""
    exc = exc_cls()
    assert isinstance(exc, ShellIAError)
    assert exc.message
    assert str(exc) == exc.message


def test_shell_ia_error_format_updates_message_and_args() -> None:
    """Garante que ``format()`` atualiza ``message`` e ``args`` simultaneamente."""
    exc = PathNotFoundError().format("/caminho/ausente")

    assert exc.message == "O caminho /caminho/ausente não foi encontrado"
    assert str(exc) == exc.message
    assert exc.args == (exc.message,)


def test_shell_exit_and_llm_tooling_response_semantics() -> None:
    """Valida inicialização específica de ``ShellExit`` e ``LLMToolingResponse``."""
    exit_exc = ShellExit()
    assert isinstance(exit_exc, ShellIAError)
    assert exit_exc.message == ""

    response_exc = LLMToolingResponse("Olá!")
    assert response_exc.message == "Olá!"
    assert str(response_exc) == "Olá!"
