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
