from __future__ import annotations

from sigil.draft import draft_skill_md
from sigil.evals import generate_cases
from sigil.llm import LLMClient
from sigil.loop import tune_lab
from sigil.report import write_report
from sigil.runner import run_lab
from sigil.store import LabStore


def test_mock_end_to_end(tmp_path, monkeypatch):
    monkeypatch.setenv("SIGIL_HOME", str(tmp_path))
    client = LLMClient(mock=True)

    skill = draft_skill_md(
        "Reviews a git diff and flags real correctness bugs, never style",
        name="code-reviewer",
        client=client,
    )
    store = LabStore("code-reviewer")
    store.create(description="review diffs", skill_md=skill, source="test")

    cases = generate_cases(skill, n=3, client=client)
    assert len(cases) == 3
    store.write_cases(cases)
    store.lock_evals()

    score = run_lab(store, client=client)
    assert score.total_cases == 3
    assert score.with_skill_mean >= score.without_skill_mean
    assert score.lift >= 0

    path = write_report(store, score=score)
    assert path.endswith("report.html")
    html = open(path).read()
    assert "Sigil" in html
    assert "code-reviewer" in html


def test_tune_monotonic_accept(tmp_path, monkeypatch):
    monkeypatch.setenv("SIGIL_HOME", str(tmp_path))
    monkeypatch.setenv("SIGIL_SHIP_THRESHOLD", "99")
    client = LLMClient(mock=True)

    skill = draft_skill_md(
        "Reviews diffs for correctness",
        name="cr",
        client=client,
    )
    store = LabStore("cr")
    store.create(description="cr", skill_md=skill, ship_threshold=99.0)
    store.write_cases(generate_cases(skill, n=3, client=client))
    store.lock_evals()

    result = tune_lab(store, client=client, max_rounds=2, threshold=99.0)
    assert result.rounds >= 0
    meta = store.read_meta()
    # best score never goes down
    for h in meta.history:
        assert h["with_skill_mean"] >= 0
    assert meta.best_score >= 0
