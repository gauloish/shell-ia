"""Testes unitários para ``SessionMemory``, captura Rich e compactação assíncrona."""

import threading
from collections.abc import Callable

from rich.panel import Panel
from rich.table import Table

from shell_ia.config import Settings
from shell_ia.tools.memory import (
    ActionRecord,
    SessionMemory,
    render_plain_text,
    truncate_output,
    turn_to_messages,
)


def test_render_plain_text_strips_rich_formatting_and_ansi() -> None:
    """``render_plain_text`` deve converter Painel, Tabela e string em texto puro legível."""
    assert render_plain_text("  texto simples  ") == "texto simples"

    panel = Panel("[bold green]Conteúdo importante[/]", title="Resultado")
    plain_panel = render_plain_text(panel)
    assert "Conteúdo importante" in plain_panel
    assert "\x1b[" not in plain_panel

    table = Table(title="Arquivos")
    table.add_column("Nome")
    table.add_row("relatorio.txt")
    plain_table = render_plain_text(table)
    assert "relatorio.txt" in plain_table


def test_truncate_output_preserves_head_and_tail_with_marker() -> None:
    """Textos acima de ``max_chars`` devem preservar início, fim e marcador de omissão."""
    short = "curto"
    assert truncate_output(short, 100) == "curto"

    long_text = "INICIO_" + ("x" * 400) + "_FINAL"
    truncated = truncate_output(long_text, 120)
    assert truncated.startswith("INICIO_")
    assert truncated.endswith("_FINAL")
    assert "caracteres omitidos" in truncated

    # Limite muito pequeno recorre ao corte direto sem quebrar.
    assert len(truncate_output("abcdefghij" * 5, 20)) <= 20


def test_sliding_window_keeps_last_k_turns_and_truncates_outputs() -> None:
    """Sem summarizer, a memória mantém exatamente os últimos ``K`` turnos com saídas truncadas."""
    memory = SessionMemory(max_turns=3, max_output_chars=120, compaction_enabled=False)
    try:
        for i in range(1, 6):
            memory.record_turn(
                source="direct" if i % 2 else "llm",
                user_input=f"comando {i}",
                actions=[
                    ActionRecord(
                        command_name="ls",
                        arguments={"path": f"dir_{i}"},
                        status="executed",
                        output_excerpt=f"SAIDA_{i}_" + ("z" * 300),
                    )
                ],
            )

        snapshot = memory.get_snapshot()
        assert snapshot.summary == ""
        assert [turn.turn_id for turn in snapshot.recent_turns] == [3, 4, 5]
        assert "caracteres omitidos" in snapshot.recent_turns[0].actions[0].output_excerpt

        messages = memory.build_history_messages()
        assert len(messages) == 6
        assert [msg.role for msg in messages] == [
            "user",
            "assistant",
            "user",
            "assistant",
            "user",
            "assistant",
        ]
        assert messages[0].content.startswith("[comando direto]")
        assert not messages[2].content.startswith("[comando direto]")
    finally:
        memory.close(wait=True)


def test_async_cumulative_compaction_triggers_at_batch_size_and_chains() -> None:
    """Ao acumular ``compaction_batch_size`` turnos excedentes, compacta cumulativamente."""
    compaction_prompts: list[str] = []

    def fake_summarizer(prompt: str, system_instruction: str) -> str:
        compaction_prompts.append(prompt)
        return f"- Resumo lote #{len(compaction_prompts)}"

    memory = SessionMemory(
        max_turns=2,
        compaction_enabled=True,
        compaction_batch_size=3,
        max_summary_chars=500,
        summarizer=fake_summarizer,
    )
    try:
        # 4 turnos: 2 na janela recente + 2 pendentes (< batch_size=3) -> ainda não compacta.
        for i in range(1, 5):
            memory.record_turn(source="direct", user_input=f"cmd {i}")
        memory.wait_for_compaction()
        assert len(compaction_prompts) == 0

        # 5º turno: 3º turno pendente atinge batch_size=3 -> dispara 1ª compactação.
        memory.record_turn(source="llm", user_input="cmd 5", assistant_text="feito")
        memory.wait_for_compaction()

        snap1 = memory.get_snapshot()
        assert len(compaction_prompts) == 1
        assert snap1.summary == "- Resumo lote #1"
        assert [t.turn_id for t in snap1.recent_turns] == [4, 5]

        # Mais 3 turnos disparam a 2ª compactação cumulativa recebendo o resumo anterior.
        for i in range(6, 9):
            memory.record_turn(source="llm", user_input=f"cmd {i}", assistant_text=f"ok {i}")
        memory.wait_for_compaction()

        snap2 = memory.get_snapshot()
        assert len(compaction_prompts) == 2
        assert "- Resumo lote #1" in compaction_prompts[1]
        assert snap2.summary == "- Resumo lote #2"
        assert [t.turn_id for t in snap2.recent_turns] == [7, 8]
    finally:
        memory.close(wait=True)


def test_in_flight_compaction_preserves_pending_turns_in_snapshot() -> None:
    """Enquanto a compactação executa em background, os turnos pendentes não somem do snapshot."""
    started = threading.Event()
    release = threading.Event()

    def blocking_summarizer(prompt: str, system_instruction: str) -> str:
        started.set()
        release.wait(timeout=5.0)
        return "- Resumo concluído em background"

    memory = SessionMemory(
        max_turns=2,
        compaction_enabled=True,
        compaction_batch_size=2,
        summarizer=blocking_summarizer,
    )
    try:
        for i in range(1, 5):
            memory.record_turn(source="direct", user_input=f"turno {i}")

        assert started.wait(timeout=2.0)

        # Durante o voo, snapshot ainda mantém os turnos 1..4 (2 pendentes + 2 recentes).
        mid_snapshot = memory.get_snapshot()
        assert mid_snapshot.summary == ""
        assert [t.turn_id for t in mid_snapshot.recent_turns] == [1, 2, 3, 4]

        release.set()
        memory.wait_for_compaction()

        final_snapshot = memory.get_snapshot()
        assert final_snapshot.summary == "- Resumo concluído em background"
        assert [t.turn_id for t in final_snapshot.recent_turns] == [3, 4]
    finally:
        release.set()
        memory.close(wait=True)


def test_compaction_failure_is_absorbed_and_preserves_pending_turns() -> None:
    """Erro no summarizer não quebra a sessão e mantém os turnos pendentes para nova tentativa."""
    attempts = 0

    def flaky_summarizer(prompt: str, system_instruction: str) -> str:
        nonlocal attempts
        attempts += 1
        if attempts == 1:
            raise RuntimeError("API temporariamente indisponível")
        return "- Resumo recuperado na segunda tentativa"

    memory = SessionMemory(
        max_turns=1,
        compaction_enabled=True,
        compaction_batch_size=2,
        summarizer=flaky_summarizer,
    )
    try:
        for i in range(1, 4):
            memory.record_turn(source="direct", user_input=f"cmd {i}")
        memory.wait_for_compaction()

        assert attempts == 1
        snap_after_fail = memory.get_snapshot()
        assert snap_after_fail.summary == ""
        assert [t.turn_id for t in snap_after_fail.recent_turns] == [1, 2, 3]

        # Novo turno dispara nova tentativa que agora sucede.
        memory.record_turn(source="direct", user_input="cmd 4")
        memory.wait_for_compaction()

        assert attempts == 2
        snap_recovered = memory.get_snapshot()
        assert snap_recovered.summary == "- Resumo recuperado na segunda tentativa"
        assert [t.turn_id for t in snap_recovered.recent_turns] == [4]
    finally:
        memory.close(wait=True)


def test_memory_from_settings_and_clear(make_settings: Callable[..., Settings]) -> None:
    """Valida fábrica ``from_settings`` (habilitada/desabilitada) e limpeza via ``clear()``."""
    disabled = SessionMemory.from_settings(make_settings(shell_ia_memory_enabled=False))
    assert disabled is None

    enabled = SessionMemory.from_settings(
        make_settings(
            shell_ia_memory_max_turns=6,
            shell_ia_memory_compaction_batch_size=5,
            shell_ia_memory_max_output_chars=800,
        )
    )
    assert enabled is not None
    try:
        assert enabled.max_turns == 6
        assert enabled.compaction_batch_size == 5
        assert enabled.max_output_chars == 800

        turn = enabled.record_turn(
            source="llm",
            user_input="oi",
            actions=[ActionRecord("rm", {"path": "x"}, status="error", error="negado")],
        )
        user_msg, assistant_msg = turn_to_messages(turn)
        assert user_msg.content == "oi"
        assert "Erro: negado" in assistant_msg.content

        enabled.clear()
        snap = enabled.get_snapshot()
        assert snap.summary == ""
        assert snap.recent_turns == ()
    finally:
        enabled.close(wait=True)
