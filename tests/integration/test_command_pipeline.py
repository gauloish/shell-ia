"""Testes de integração ponta a ponta para o pipeline de comandos do Shell-IA."""

import pytest
from rich.console import Console

from shell_ia.state import ShellState
from shell_ia.tools.executor import CommandExecutor
from shell_ia.tools.llm_client import LLMClient
from tests.conftest import CommandCall, ProviderResult, StubProvider, StubValidator


@pytest.mark.integration
def test_end_to_end_natural_language_workflow_on_real_sandbox(
    sandbox_state: ShellState,
    recording_console: Console,
) -> None:
    """Simula encadeamento completo via LLM: ``mkdir -> touch -> write -> cd -> read -> grep``."""
    provider = StubProvider(
        provider_name="anthropic",
        model="claude-sonnet-4-5",
        result=ProviderResult(
            command_calls=[
                CommandCall("mkdir", {"path": "projetos/relatorio"}),
                CommandCall("touch", {"path": "projetos/relatorio/pauta.txt"}),
                CommandCall(
                    "write",
                    {
                        "path": "projetos/relatorio/pauta.txt",
                        "content": "Entrega final aprovada",
                        "append": False,
                    },
                ),
                CommandCall("cd", {"path": "projetos/relatorio"}),
                CommandCall("read", {"path": "pauta.txt"}),
                CommandCall("grep", {"pattern": "aprovada", "path": "."}),
            ]
        ),
    )

    llm_client = LLMClient(provider=provider)
    executor = CommandExecutor()
    validator = StubValidator(answer=True)

    executor.execute(
        sandbox_state,
        recording_console,
        validator,  # type: ignore[arg-type]
        llm_client,
        "crie projetos/relatorio, salve a pauta e procure por aprovada",
    )

    expected_dir = sandbox_state.home / "projetos" / "relatorio"
    expected_file = expected_dir / "pauta.txt"

    assert sandbox_state.get_cwd() == expected_dir
    assert expected_file.read_text(encoding="utf-8") == "Entrega final aprovada"
    # Apenas os 3 comandos críticos (mkdir, touch, write) devem pedir confirmação.
    assert len(validator.calls) == 3

    output = recording_console.export_text()
    assert "Entrega final aprovada" in output
    assert "Correspondências em" in output


@pytest.mark.integration
def test_end_to_end_mixed_direct_commands_and_rejected_destructive_action(
    sandbox_state: ShellState,
    recording_console: Console,
) -> None:
    """Combina comandos diretos e bloqueio via confirmação recusada em operação destrutiva."""
    executor = CommandExecutor()
    llm_client = LLMClient(
        provider=StubProvider(
            provider_name="openai",
            model="gpt-4o-mini",
            result=ProviderResult(
                command_calls=[CommandCall("rm", {"path": "dados/importante.txt"})]
            ),
        )
    )

    # 1. Cria diretório e arquivo via comandos diretos aprovados.
    approve = StubValidator(answer=True)
    executor.execute(sandbox_state, recording_console, approve, llm_client, "mkdir dados")  # type: ignore[arg-type]
    executor.execute(
        sandbox_state,
        recording_console,
        approve,  # type: ignore[arg-type]
        llm_client,
        'write dados/importante.txt "não remover"',
    )

    target = sandbox_state.home / "dados" / "importante.txt"
    assert target.read_text(encoding="utf-8") == "não remover"

    # 2. IA sugere remoção, mas usuário recusa na confirmação human-in-the-loop.
    reject = StubValidator(answer=False)
    executor.execute(
        sandbox_state,
        recording_console,
        reject,  # type: ignore[arg-type]
        llm_client,
        "apague o arquivo importante dentro de dados",
    )
    assert target.exists()
    assert len(reject.calls) == 1

    # 3. Comando direto de busca confirma que o arquivo permanece íntegro.
    executor.execute(sandbox_state, recording_console, approve, llm_client, "find *.txt dados")  # type: ignore[arg-type]
    assert "importante.txt" in recording_console.export_text()
