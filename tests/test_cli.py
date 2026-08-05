from __future__ import annotations

from skillforge.cli import main


def test_cli_dry_run(tmp_path, monkeypatch):
    monkeypatch.setenv("SKILLFORGE_HOME", str(tmp_path))
    rc = main(["--home", str(tmp_path), "dry-run", "fixture-code-reviewer", "--max-rounds", "1"])
    assert rc == 0
    labs = list((tmp_path / "labs").iterdir())
    assert any(p.name == "fixture-code-reviewer" for p in labs)


def test_cli_list_empty(tmp_path, monkeypatch, capsys):
    monkeypatch.setenv("SKILLFORGE_HOME", str(tmp_path))
    rc = main(["--home", str(tmp_path), "list"])
    assert rc == 0
    assert "no labs" in capsys.readouterr().out
