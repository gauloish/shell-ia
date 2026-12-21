"""Memória contextual por sessão com janela deslizante e compactação assíncrona cumulativa."""

import io
import json
import threading
from collections import deque
from collections.abc import Callable
from concurrent.futures import Future, ThreadPoolExecutor
from dataclasses import dataclass, field
from typing import Any, Literal

from rich.console import Console

from shell_ia.config import Settings
from shell_ia.tools.providers.base import ConversationMessage

DEFAULT_MAX_TURNS = 10
DEFAULT_MAX_OUTPUT_CHARS = 1500
DEFAULT_COMPACTION_BATCH_SIZE = 5
DEFAULT_MAX_SUMMARY_CHARS = 2000

COMPACTION_SYSTEM_INSTRUCTION = (
    "Você compacta o histórico de uma sessão de shell interativo em um resumo factual, "
    "curto e cumulativo em português. Preserve apenas fatos úteis para comandos futuros: "
    "arquivos e diretórios criados, movidos, copiados, editados ou removidos; diretórios "
    "visitados; resultados importantes de buscas (find/grep/ps/ping) e erros relevantes. "
    "Responda em tópicos concisos com marcador '-', sem saudação ou texto introdutório."
)

SummarizerFn = Callable[[str, str], str]


@dataclass(frozen=True)
class ActionRecord:
    """Registra o resultado estruturado da execução de um comando individual.

    Attributes:
        command_name (str): Nome do comando acionado.
        arguments (dict[str, Any]): Argumentos efetivos passados ao comando.
        status (Literal["executed", "rejected", "error"]): Desfecho da tentativa.
        output_excerpt (str): Trecho limpo e truncado da saída exibida no terminal.
        error (str | None): Mensagem de erro quando ``status == "error"``.
    """

    command_name: str
    arguments: dict[str, Any] = field(default_factory=dict)
    status: Literal["executed", "rejected", "error"] = "executed"
    output_excerpt: str = ""
    error: str | None = None


@dataclass(frozen=True)
class MemoryTurn:
    """Representa uma interação completa do usuário no REPL (direta ou via LLM).

    Attributes:
        turn_id (int): Identificador sequencial monotônico do turno na sessão.
        source (Literal["direct", "llm"]): Origem do turno (comando direto ou agente IA).
        user_input (str): Texto bruto digitado pelo usuário.
        actions (tuple[ActionRecord, ...]): Comandos processados durante o turno.
        assistant_text (str | None): Resposta textual livre do agente quando não há tools.
    """

    turn_id: int
    source: Literal["direct", "llm"]
    user_input: str
    actions: tuple[ActionRecord, ...] = ()
    assistant_text: str | None = None


@dataclass(frozen=True)
class MemorySnapshot:
    """Visão imutável e thread-safe do estado atual da memória da sessão.

    Attributes:
        summary (str): Resumo cumulativo consolidado de turnos antigos compactados.
        recent_turns (tuple[MemoryTurn, ...]): Turnos recentes e pendentes ainda não compactados.
    """

    summary: str
    recent_turns: tuple[MemoryTurn, ...]


def render_plain_text(renderable: Any, width: int = 100) -> str:
    """Renderiza qualquer objeto Rich ou string em texto limpo sem códigos ANSI.

    Args:
        renderable (Any): Objeto renderizável pelo Rich (``Panel``, ``Table``, ``Syntax``, ``str``).
        width (int, optional): Largura virtual utilizada na renderização. Padrão é ``100``.

    Returns:
        str: Texto plano aparado sem sequências de escape ANSI.
    """
    if isinstance(renderable, str):
        return renderable.strip()

    buffer = io.StringIO()
    console = Console(
        file=buffer,
        width=width,
        color_system=None,
        force_terminal=False,
        legacy_windows=False,
    )
    console.print(renderable)
    lines = [line.rstrip() for line in buffer.getvalue().splitlines()]
    return "\n".join(lines).strip()


def truncate_output(text: str, max_chars: int) -> str:
    """Trunca textos longos preservando início (~70%) e fim (~30%) com marcador explícito.

    Args:
        text (str): Texto original capturado da saída do terminal.
        max_chars (int): Limite máximo de caracteres permitido (deve ser positivo).

    Returns:
        str: Texto original se couber no limite, ou versão truncada com indicação de omissão.
    """
    cleaned = text.strip()
    if len(cleaned) <= max_chars:
        return cleaned

    omitted = len(cleaned) - max_chars
    marker = f"\n[... {omitted} caracteres omitidos ...]\n"

    if max_chars <= len(marker) + 10:
        return cleaned[:max_chars]

    available = max_chars - len(marker)
    head_len = int(available * 0.7)
    tail_len = available - head_len

    head = cleaned[:head_len].rstrip()
    tail = cleaned[-tail_len:].lstrip() if tail_len > 0 else ""
    return f"{head}{marker}{tail}".strip()


def format_turn_summary_block(turn: MemoryTurn) -> str:
    """Serializa um ``MemoryTurn`` em bloco textual compacto para histórico ou compactação.

    Args:
        turn (MemoryTurn): Turno da sessão a formatar.

    Returns:
        str: Representação textual concisa descrevendo ações, argumentos, status e saída.
    """
    parts: list[str] = []

    if turn.actions:
        origin_label = "comando direto" if turn.source == "direct" else "agente"
        for action in turn.actions:
            args_json = json.dumps(action.arguments, ensure_ascii=False, sort_keys=True)
            header = f"[{origin_label}] {action.command_name}({args_json}) -> {action.status}"
            details: list[str] = [header]
            if action.error:
                details.append(f"Erro: {action.error}")
            if action.output_excerpt:
                details.append(f"Saída:\n{action.output_excerpt}")
            parts.append("\n".join(details))

    if turn.assistant_text:
        parts.append(turn.assistant_text)

    if not parts:
        return "Nenhuma ação executada."

    return "\n\n".join(parts)


def turn_to_messages(turn: MemoryTurn) -> tuple[ConversationMessage, ConversationMessage]:
    """Converte um ``MemoryTurn`` em um par alternado ``(user, assistant)`` para o LLM.

    Args:
        turn (MemoryTurn): Turno registrado na sessão.

    Returns:
        tuple[ConversationMessage, ConversationMessage]: Par de mensagens canônicas.
    """
    user_content = (
        f"[comando direto] {turn.user_input}" if turn.source == "direct" else turn.user_input
    )
    assistant_content = format_turn_summary_block(turn)
    return (
        ConversationMessage(role="user", content=user_content),
        ConversationMessage(role="assistant", content=assistant_content),
    )


class SessionMemory:
    """Gerencia memória por sessão com janela deslizante e compactação assíncrona cumulativa.

    Mantém os últimos ``max_turns`` turnos íntegros em ``_recent_turns``. Quando turnos
    mais antigos saem da janela, eles são acumulados em ``_pending_compaction``; ao atingir
    ``compaction_batch_size``, um worker dedicado (``ThreadPoolExecutor(max_workers=1)``)
    compacta o lote junto ao resumo cumulativo anterior em background, sem bloquear o REPL.

    Attributes:
        max_turns (int): Tamanho ``K`` da janela deslizante de turnos recentes.
        max_output_chars (int): Limite de caracteres preservados por saída de comando.
        compaction_enabled (bool): Indica se a compactação assíncrona está ativa.
        compaction_batch_size (int): Quantidade de turnos excedentes para acionar compactação.
        max_summary_chars (int): Limite máximo de caracteres do resumo cumulativo.
    """

    def __init__(
        self,
        *,
        max_turns: int = DEFAULT_MAX_TURNS,
        max_output_chars: int = DEFAULT_MAX_OUTPUT_CHARS,
        compaction_enabled: bool = True,
        compaction_batch_size: int = DEFAULT_COMPACTION_BATCH_SIZE,
        max_summary_chars: int = DEFAULT_MAX_SUMMARY_CHARS,
        summarizer: SummarizerFn | None = None,
    ) -> None:
        """Inicializa a memória da sessão e o pool de compactação em background.

        Args:
            max_turns (int, optional): Quantidade de turnos recentes mantidos na janela.
                Padrão é ``10``.
            max_output_chars (int, optional): Limite de caracteres por saída capturada.
                Padrão é ``1500``.
            compaction_enabled (bool, optional): Ativa compactação assíncrona cumulativa.
                Padrão é ``True``.
            compaction_batch_size (int, optional): Quantidade de turnos antigos necessários
                para disparar um lote de compactação. Padrão é ``5``.
            max_summary_chars (int, optional): Limite máximo de caracteres do resumo cumulativo.
                Padrão é ``2000``.
            summarizer (SummarizerFn | None, optional): Função de sumarização
                ``(prompt, system_instruction) -> str`` usada para resumir lotes antigos.
                Padrão é ``None``.
        """
        self.max_turns = max(1, max_turns)
        self.max_output_chars = max(100, max_output_chars)
        self.compaction_enabled = compaction_enabled
        self.compaction_batch_size = max(1, compaction_batch_size)
        self.max_summary_chars = max(200, max_summary_chars)

        # Teto defensivo para evitar acúmulo ilimitado caso o LLM fique offline indefinidamente.
        self._max_pending_turns = max(self.compaction_batch_size * 4, self.max_turns * 2)

        self._summarizer = summarizer
        self._lock = threading.Lock()
        self._next_turn_id = 1
        self._summary = ""
        self._recent_turns: deque[MemoryTurn] = deque()
        self._pending_compaction: list[MemoryTurn] = []
        self._compacting = False
        self._closed = False
        self._active_future: Future[None] | None = None
        self._executor = ThreadPoolExecutor(
            max_workers=1,
            thread_name_prefix="shell-ia-memory",
        )

    @classmethod
    def from_settings(
        cls,
        settings: Settings | None,
        summarizer: SummarizerFn | None = None,
    ) -> "SessionMemory | None":
        """Constrói ``SessionMemory`` a partir das configurações tipadas do ambiente.

        Args:
            settings (Settings | None): Configurações validadas da aplicação.
            summarizer (SummarizerFn | None, optional): Função de sumarização do provedor ativo.

        Returns:
            SessionMemory | None: Instância pronta para uso ou ``None`` se a memória estiver
            desabilitada via ``SHELL_IA_MEMORY_ENABLED=false``.
        """
        if settings is None:
            return cls(summarizer=summarizer)

        if not settings.shell_ia_memory_enabled:
            return None

        return cls(
            max_turns=settings.shell_ia_memory_max_turns,
            max_output_chars=settings.shell_ia_memory_max_output_chars,
            compaction_enabled=settings.shell_ia_memory_compaction_enabled,
            compaction_batch_size=settings.shell_ia_memory_compaction_batch_size,
            max_summary_chars=settings.shell_ia_memory_max_summary_chars,
            summarizer=summarizer,
        )

    def record_turn(
        self,
        *,
        source: Literal["direct", "llm"],
        user_input: str,
        actions: list[ActionRecord] | tuple[ActionRecord, ...] = (),
        assistant_text: str | None = None,
    ) -> MemoryTurn:
        """Registra um novo turno na janela deslizante e agenda compactação quando aplicável.

        Args:
            source (Literal["direct", "llm"]): Origem da execução (comando direto ou IA).
            user_input (str): Entrada digitada pelo usuário.
            actions (list[ActionRecord] | tuple[ActionRecord, ...], optional): Ações executadas.
            assistant_text (str | None, optional): Resposta textual do agente sem tools.

        Returns:
            MemoryTurn: Turno imutável gravado na memória.
        """
        normalized_actions = tuple(
            ActionRecord(
                command_name=action.command_name,
                arguments=dict(action.arguments),
                status=action.status,
                output_excerpt=truncate_output(action.output_excerpt, self.max_output_chars),
                error=action.error,
            )
            for action in actions
        )
        truncated_text = (
            truncate_output(assistant_text, self.max_output_chars)
            if assistant_text is not None
            else None
        )

        with self._lock:
            turn = MemoryTurn(
                turn_id=self._next_turn_id,
                source=source,
                user_input=user_input.strip(),
                actions=normalized_actions,
                assistant_text=truncated_text,
            )
            self._next_turn_id += 1
            self._recent_turns.append(turn)

            while len(self._recent_turns) > self.max_turns:
                evicted = self._recent_turns.popleft()
                if self.compaction_enabled and self._summarizer is not None:
                    self._pending_compaction.append(evicted)
                    if len(self._pending_compaction) > self._max_pending_turns:
                        self._pending_compaction = self._pending_compaction[
                            -self._max_pending_turns :
                        ]

            self._maybe_schedule_compaction_locked()
            return turn

    def _maybe_schedule_compaction_locked(self) -> None:
        """Dispara uma tarefa de compactação assíncrona se houver lote pronto.

        Deve ser chamado estritamente com ``self._lock`` adquirido.
        """
        if (
            self._closed
            or self._compacting
            or not self.compaction_enabled
            or self._summarizer is None
            or len(self._pending_compaction) < self.compaction_batch_size
        ):
            return

        batch = tuple(self._pending_compaction)
        base_summary = self._summary
        self._compacting = True
        self._active_future = self._executor.submit(self._run_compaction, base_summary, batch)

    def _build_compaction_prompt(
        self,
        base_summary: str,
        batch: tuple[MemoryTurn, ...],
    ) -> str:
        """Monta o prompt de compactação cumulativa unindo resumo anterior e novo lote.

        Args:
            base_summary (str): Resumo cumulativo consolidado até o momento.
            batch (tuple[MemoryTurn, ...]): Turnos antigos a incorporar no resumo.

        Returns:
            str: Prompt estruturado enviado ao ``summarizer``.
        """
        rendered_turns = [
            f"Turno #{turn.turn_id} ({turn.source}):\n"
            f"Usuário: {turn.user_input}\n"
            f"Resultado:\n{format_turn_summary_block(turn)}"
            for turn in batch
        ]

        previous_block = base_summary if base_summary else "(nenhum resumo anterior)"
        turns_block = "\n\n---\n\n".join(rendered_turns)

        return (
            f"Resumo anterior da sessão:\n{previous_block}\n\n"
            f"Novas interações antigas para incorporar:\n{turns_block}\n\n"
            f"Atualize o resumo cumulativo em no máximo {self.max_summary_chars} caracteres, "
            "mantendo apenas fatos relevantes para comandos futuros."
        )

    def _run_compaction(self, base_summary: str, batch: tuple[MemoryTurn, ...]) -> None:
        """Executa a sumarização em thread de background e aplica o resultado sob lock.

        Falhas de API ou rede são absorvidas silenciosamente para não afetar o REPL;
        os turnos permanecem na fila pendente para tentativa futura.

        Args:
            base_summary (str): Resumo anterior usado como base cumulativa.
            batch (tuple[MemoryTurn, ...]): Lote de turnos antigos a compactar.
        """
        summarizer = self._summarizer
        if summarizer is None:
            with self._lock:
                self._compacting = False
            return

        prompt = self._build_compaction_prompt(base_summary, batch)

        try:
            raw_summary = summarizer(prompt, COMPACTION_SYSTEM_INSTRUCTION)
            cleaned_summary = truncate_output(raw_summary.strip(), self.max_summary_chars)
        except Exception:  # noqa: BLE001
            # Compactação em background nunca deve derrubar ou poluir o REPL.
            with self._lock:
                self._compacting = False
            return

        compacted_ids = {turn.turn_id for turn in batch}

        with self._lock:
            if not self._closed:
                if cleaned_summary:
                    self._summary = cleaned_summary
                self._pending_compaction = [
                    turn for turn in self._pending_compaction if turn.turn_id not in compacted_ids
                ]
            self._compacting = False
            self._maybe_schedule_compaction_locked()

    def get_snapshot(self) -> MemorySnapshot:
        """Retorna um snapshot imutável contendo resumo cumulativo e turnos ativos.

        Turnos ainda pendentes de compactação continuam incluídos no snapshot para
        garantir ausência de lacunas de contexto enquanto a compactação roda em background.

        Returns:
            MemorySnapshot: Resumo atual e sequência cronológica de turnos não compactados.
        """
        with self._lock:
            turns = tuple(self._pending_compaction) + tuple(self._recent_turns)
            return MemorySnapshot(summary=self._summary, recent_turns=turns)

    def build_history_messages(self) -> list[ConversationMessage]:
        """Converte os turnos do snapshot atual em mensagens alternadas ``user``/``assistant``.

        Returns:
            list[ConversationMessage]: Lista ordenada pronta para envio aos adaptadores de LLM.
        """
        snapshot = self.get_snapshot()
        messages: list[ConversationMessage] = []
        for turn in snapshot.recent_turns:
            user_msg, assistant_msg = turn_to_messages(turn)
            messages.append(user_msg)
            messages.append(assistant_msg)
        return messages

    def wait_for_compaction(self, timeout: float | None = 5.0) -> None:
        """Aguarda a conclusão de compactações assíncronas em andamento (útil em testes).

        Args:
            timeout (float | None, optional): Tempo máximo de espera em segundos. Padrão é ``5.0``.
        """
        while True:
            with self._lock:
                future = self._active_future if self._compacting else None
            if future is None:
                return
            future.result(timeout=timeout)

    def clear(self) -> None:
        """Limpa o resumo cumulativo, a fila pendente e a janela de turnos recentes."""
        with self._lock:
            self._summary = ""
            self._recent_turns.clear()
            self._pending_compaction.clear()

    def close(self, *, wait: bool = False) -> None:
        """Encerra o executor de compactação em background ao finalizar a sessão do REPL.

        Args:
            wait (bool, optional): Se ``True``, aguarda a tarefa em andamento finalizar.
                Padrão é ``False`` para saída imediata do terminal.
        """
        with self._lock:
            self._closed = True
        self._executor.shutdown(wait=wait, cancel_futures=not wait)
