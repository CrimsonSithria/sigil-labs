from __future__ import annotations

from sigil.cli import main
from sigil.draft import draft_skill_md
from sigil.evals import generate_cases
from sigil.llm import LLMClient
from sigil.queue import JobQueue, drain, execute_job
from sigil.store import LabStore


def _lab(name: str, tmp_path, monkeypatch):
    monkeypatch.setenv("SIGIL_HOME", str(tmp_path))
    client = LLMClient(mock=True)
    skill = draft_skill_md("Review diffs for correctness", name=name, client=client)
    store = LabStore(name)
    store.create(description=name, skill_md=skill)
    store.write_cases(generate_cases(skill, n=3, client=client))
    store.lock_evals()
    return store


def test_queue_add_drain_parallel(tmp_path, monkeypatch):
    monkeypatch.setenv("SIGIL_HOME", str(tmp_path))
    monkeypatch.setenv("SIGIL_QUEUE_WORKERS", "2")
    for name in ("lab-a", "lab-b", "lab-c"):
        _lab(name, tmp_path, monkeypatch)

    q = JobQueue()
    q.add_many(["lab-a", "lab-b", "lab-c"], "run", mock=True, case_workers=2)
    finished = drain(q, workers=2)
    assert len(finished) == 3
    assert all(j.status == "done" for j in finished)
    for j in finished:
        assert j.result.get("with_skill_mean", 0) >= j.result.get("without_skill_mean", 0)


def test_execute_full_job(tmp_path, monkeypatch):
    monkeypatch.setenv("SIGIL_HOME", str(tmp_path))
    client = LLMClient(mock=True)
    skill = draft_skill_md("Code review skill", name="full-lab", client=client)
    store = LabStore("full-lab")
    store.create(skill_md=skill)
    # not locked — full should draft+lock+run
    q = JobQueue()
    job = q.add("full-lab", "full", mock=True)
    job = execute_job(job)
    assert job.status == "done"
    assert store.read_meta().evals_locked


def test_cli_batch(tmp_path, monkeypatch):
    monkeypatch.setenv("SIGIL_HOME", str(tmp_path))
    for name in ("x", "y"):
        _lab(name, tmp_path, monkeypatch)
    rc = main(["--mock", "batch", "x", "y", "--workers", "2", "--job", "run"])
    assert rc == 0
