from __future__ import annotations

import json

import pytest

from skillforge.models import EvalCase
from skillforge.store import LabStore, slugify


def test_slugify():
    assert slugify("Code Reviewer!") == "code-reviewer"
    with pytest.raises(ValueError):
        slugify("???")


def test_create_and_lock(tmp_path, monkeypatch):
    monkeypatch.setenv("SKILLFORGE_HOME", str(tmp_path))
    store = LabStore("demo")
    store.create(
        description="demo skill",
        skill_md="---\nname: demo\ndescription: d\n---\n\nDo the thing.\n",
    )
    assert store.exists()
    assert store.read_meta().current_version == 1

    cases = [
        EvalCase(id="c1", prompt="p1", expected="e", assertions=["a1"]),
        EvalCase(id="c2", prompt="p2", expected="e", assertions=["a2"]),
    ]
    store.write_cases(cases)
    assert len(store.read_cases()) == 2

    receipt = store.lock_evals()
    assert receipt["case_count"] == 2
    assert store.read_meta().evals_locked

    with pytest.raises(RuntimeError, match="locked"):
        store.write_cases(cases)

    # tamper detection
    store.cases_path.write_text('{"id":"x","prompt":"tampered"}\n', encoding="utf-8")
    with pytest.raises(RuntimeError, match="tampered"):
        store.require_locked()


def test_export(tmp_path, monkeypatch):
    monkeypatch.setenv("SKILLFORGE_HOME", str(tmp_path / "home"))
    store = LabStore("exp")
    store.create(skill_md="---\nname: exp\ndescription: d\n---\n\nBody\n")
    store.write_cases([EvalCase(id="c1", prompt="p", assertions=["a"])])
    store.lock_evals()
    out = store.export_package(tmp_path / "out")
    assert (out / "SKILL.md").is_file()
    assert (out / "evals" / "cases.jsonl").is_file()
    forge = json.loads((out / "FORGE.json").read_text())
    assert forge["name"] == "exp"
    install = (out / "INSTALL.md").read_text(encoding="utf-8")
    assert "Claude Code" in install
    assert "Codex" in install
    assert "Cursor" in install
    assert "opencode" in install
