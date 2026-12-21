"""Testes unitários para ``CommandValidator``."""

from typing import Any

import pytest
from rich.console import Console
from rich.panel import Panel

from shell_ia.tools.validator import CommandValidator


@pytest.mark.parametrize("raw_answer", ["sim", "SIM", " s ", "yes", "Y", "ok"])
def test_validator_accepts_affirmative_responses(
    recording_console: Console,
    monkeypatch: pytest.MonkeyPatch,
    raw_answer: str,
) -> None:
    """Todas as variações afirmativas aceitas devem retornar ``True``."""
    validator = CommandValidator()
    monkeypatch.setattr(validator.session, "prompt", lambda **kwargs: raw_answer)

    assert validator.validate(recording_console, "Deseja prosseguir?") is True


@pytest.mark.parametrize("raw_answer", ["não", "nao", "N", "no", " NÃO "])
def test_validator_rejects_negative_responses(
    recording_console: Console,
    monkeypatch: pytest.MonkeyPatch,
    raw_answer: str,
) -> None:
    """Todas as variações negativas aceitas devem retornar ``False``."""
    validator = CommandValidator()
    monkeypatch.setattr(validator.session, "prompt", lambda **kwargs: raw_answer)

    assert validator.validate(recording_console, "Deseja prosseguir?") is False


def test_validator_retries_until_valid_answer_and_renders_extra_content(
    recording_console: Console,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Respostas inválidas devem repetir o prompt até receber entrada reconhecida."""
    validator = CommandValidator()
    answers = iter(["talvez", "", "sim"])
    monkeypatch.setattr(validator.session, "prompt", lambda **kwargs: next(answers))

    extra = Panel("Prévia do arquivo")
    result = validator.validate(recording_console, "Confirmar gravação?", extra_content=extra)

    assert result is True
    output = recording_console.export_text()
    assert "Confirmar gravação?" in output
    assert "Prévia do arquivo" in output


@pytest.mark.parametrize("interrupt_exc", [KeyboardInterrupt, EOFError])
def test_validator_cancels_cleanly_on_interrupt_or_eof(
    recording_console: Console,
    monkeypatch: pytest.MonkeyPatch,
    interrupt_exc: type[BaseException],
) -> None:
    """``Ctrl+C`` e ``Ctrl+D`` durante a confirmação devem retornar ``False``."""
    validator = CommandValidator()

    def raise_interrupt(*args: Any, **kwargs: Any) -> str:
        raise interrupt_exc()

    monkeypatch.setattr(validator.session, "prompt", raise_interrupt)

    assert validator.validate(recording_console, "Confirmar?") is False


def test_validator_uses_fast_path_without_calling_llm_classifier(
    recording_console: Console,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Respostas diretas (``sim``/``não``) não devem acionar o classificador semântico."""
    classifier_calls: list[tuple[str, str]] = []

    def guard_classifier(question: str, reply: str) -> str:
        classifier_calls.append((question, reply))
        return "ambiguous"

    validator = CommandValidator(classifier=guard_classifier)  # type: ignore[arg-type]
    monkeypatch.setattr(validator.session, "prompt", lambda **kwargs: "sim")
    assert validator.validate(recording_console, "Remover arquivo?") is True
    assert classifier_calls == []

    monkeypatch.setattr(validator.session, "prompt", lambda **kwargs: "não")
    assert validator.validate(recording_console, "Remover arquivo?") is False
    assert classifier_calls == []


def test_validator_accepts_and_rejects_natural_language_via_classifier(
    recording_console: Console,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Frases livres devem delegar ao classificador semântico para aprovação ou recusa."""
    received: list[tuple[str, str]] = []

    def approve_classifier(question: str, reply: str) -> str:
        received.append((question, reply))
        return "approve"

    validator_ok = CommandValidator(classifier=approve_classifier)  # type: ignore[arg-type]
    monkeypatch.setattr(validator_ok.session, "prompt", lambda **kwargs: "pode mandar ver!")
    assert validator_ok.validate(recording_console, "Criar diretório?") is True
    assert received == [("Criar diretório?", "pode mandar ver!")]

    validator_no = CommandValidator(classifier=lambda q, r: "reject")
    monkeypatch.setattr(validator_no.session, "prompt", lambda **kwargs: "melhor cancelar isso")
    assert validator_no.validate(recording_console, "Apagar arquivo?") is False


def test_validator_reprompts_on_ambiguous_or_failing_classifier(
    recording_console: Console,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Respostas ambíguas ou exceções no classificador são *fail-closed* e repetem o prompt."""
    answers = iter(["acho que sim?", "sei lá", "não"])
    call_count = 0

    def flaky_classifier(question: str, reply: str) -> str:
        nonlocal call_count
        call_count += 1
        if call_count == 1:
            return "ambiguous"
        raise RuntimeError("falha de rede")

    validator = CommandValidator(classifier=flaky_classifier)  # type: ignore[arg-type]
    monkeypatch.setattr(validator.session, "prompt", lambda **kwargs: next(answers))

    assert validator.validate(recording_console, "Remover diretório?") is False
    assert call_count == 2
    assert "Resposta ambígua" in recording_console.export_text()
