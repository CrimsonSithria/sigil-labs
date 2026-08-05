from __future__ import annotations

from pathlib import Path

from skillforge.cli import main

FIXTURE = Path(__file__).parent / "fixtures" / "code-reviewer"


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


def test_cli_import_fixture(tmp_path, monkeypatch, capsys):
    monkeypatch.setenv("SKILLFORGE_HOME", str(tmp_path))
    rc = main(["--home", str(tmp_path), "import", str(FIXTURE)])
    assert rc == 0
    out = capsys.readouterr().out
    assert "imported lab: code-reviewer" in out
    assert (tmp_path / "labs" / "code-reviewer" / "SKILL.md").is_file()


def test_cli_doctor(tmp_path, monkeypatch, capsys):
    monkeypatch.setenv("SKILLFORGE_HOME", str(tmp_path))
    monkeypatch.delenv("SKILLFORGE_API_KEY", raising=False)
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    monkeypatch.delenv("DEEPSEEK_API_KEY", raising=False)
    monkeypatch.setenv("SKILLFORGE_BASE_URL", "https://example.test/v1")
    monkeypatch.setenv("SKILLFORGE_MODEL", "test-model")
    monkeypatch.setenv("SKILLFORGE_JUDGE_MODEL", "judge-model")
    rc = main(["--home", str(tmp_path), "doctor"])
    assert rc == 0
    out = capsys.readouterr().out
    assert "skillforge doctor" in out
    assert "api_key:  no" in out
    assert "base_url: https://example.test/v1" in out
    assert "model:    test-model" in out
    assert "judge:    judge-model" in out
    assert "labs:     0" in out
    assert str(tmp_path) in out


def test_cli_export_install_md(tmp_path, monkeypatch):
    monkeypatch.setenv("SKILLFORGE_HOME", str(tmp_path / "home"))
    rc = main(["--home", str(tmp_path / "home"), "import", str(FIXTURE), "--name", "code-reviewer"])
    assert rc == 0
    out_dir = tmp_path / "dist" / "code-reviewer"
    rc = main(
        [
            "--home",
            str(tmp_path / "home"),
            "export",
            "code-reviewer",
            "--out",
            str(out_dir),
        ]
    )
    assert rc == 0
    install = (out_dir / "INSTALL.md").read_text(encoding="utf-8")
    assert "Claude Code" in install
    assert "Codex" in install
    assert "Cursor" in install
    assert "opencode" in install
    assert "~/.claude/skills/" in install
    assert "~/.codex/skills/" in install
    assert ".cursor/skills/" in install
    assert (out_dir / "SKILL.md").is_file()
    assert (out_dir / "FORGE.json").is_file()
