from __future__ import annotations

from pathlib import Path

from sigil.setup_docs import discover_repo_root, install_bundled_skills, write_docs
from sigil.cli import main


def test_write_docs(tmp_path: Path):
    written = write_docs(tmp_path)
    names = {p.name for p in written}
    assert "cloud.md" in names
    assert "AGENTS.md" in names
    assert "agent.md" in names
    cloud = (tmp_path / "cloud.md").read_text()
    assert "Sigil" in cloud
    assert "SIGIL_" in cloud
    agents = (tmp_path / "AGENTS.md").read_text()
    assert "sigil create" in agents
    assert (tmp_path / "agent.md").read_text() == agents
    blob = cloud + agents
    assert "/Users/" not in blob
    assert ".venv" not in blob
    assert "package install" not in blob
    assert "CLI: `sigil`" in blob or "CLI: `python -m sigil.cli`" in blob


def test_discover_repo_root():
    root = discover_repo_root(Path(__file__).resolve().parent)
    assert root is not None
    text = (root / "pyproject.toml").read_text()
    assert 'name = "sigil-labs"' in text
    assert "sigil.cli:main" in text


def test_install_bundled_skills(tmp_path: Path):
    root = tmp_path / "skills"
    installed = install_bundled_skills(roots=[root])
    assert installed
    assert (root / "sigil" / "SKILL.md").is_file()
    assert (root / "sigil-create-skill" / "SKILL.md").is_file()
    text = (root / "sigil-create-skill" / "SKILL.md").read_text()
    assert "sigil create" in text
    assert "lock-evals" in text


def test_cli_setup(tmp_path: Path, monkeypatch):
    monkeypatch.setenv("SIGIL_HOME", str(tmp_path / "home"))
    dest = tmp_path / "proj"
    dest.mkdir()
    rc = main(["setup", "--path", str(dest), "--no-skills"])
    assert rc == 0
    assert (dest / "cloud.md").is_file()
    assert (dest / "AGENTS.md").is_file()
    assert (dest / "agent.md").is_file()
