from __future__ import annotations

from pathlib import Path

from sigil.cli import main

FIXTURE = Path(__file__).parent / "fixtures" / "code-reviewer"


def test_cli_dry_run(tmp_path, monkeypatch):
    monkeypatch.setenv("SIGIL_HOME", str(tmp_path))
    rc = main(["--home", str(tmp_path), "dry-run", "fixture-code-reviewer", "--max-rounds", "1"])
    assert rc == 0
    labs = list((tmp_path / "labs").iterdir())
    assert any(p.name == "fixture-code-reviewer" for p in labs)


def test_cli_list_empty(tmp_path, monkeypatch, capsys):
    monkeypatch.setenv("SIGIL_HOME", str(tmp_path))
    rc = main(["--home", str(tmp_path), "list"])
    assert rc == 0
    assert "no labs" in capsys.readouterr().out


def test_cli_import_fixture(tmp_path, monkeypatch, capsys):
    monkeypatch.setenv("SIGIL_HOME", str(tmp_path))
    rc = main(["--home", str(tmp_path), "import", str(FIXTURE)])
    assert rc == 0
    out = capsys.readouterr().out
    assert "imported lab: code-reviewer" in out
    assert (tmp_path / "labs" / "code-reviewer" / "SKILL.md").is_file()


def test_cli_doctor(tmp_path, monkeypatch, capsys):
    monkeypatch.setenv("SIGIL_HOME", str(tmp_path))
    monkeypatch.delenv("SIGIL_API_KEY", raising=False)
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    monkeypatch.delenv("DEEPSEEK_API_KEY", raising=False)
    monkeypatch.setenv("SIGIL_BASE_URL", "https://example.test/v1")
    monkeypatch.setenv("SIGIL_MODEL", "test-model")
    monkeypatch.setenv("SIGIL_JUDGE_MODEL", "judge-model")
    rc = main(["--home", str(tmp_path), "doctor"])
    assert rc == 0
    out = capsys.readouterr().out
    assert "sigil doctor" in out
    assert "api_key:  no" in out
    assert "base_url: https://example.test/v1" in out
    assert "model:    test-model" in out
    assert "judge:    judge-model" in out
    assert "labs:     0" in out
    assert str(tmp_path) in out


def test_cli_export_install_md(tmp_path, monkeypatch):
    monkeypatch.setenv("SIGIL_HOME", str(tmp_path / "home"))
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
    assert (out_dir / "SIGIL.json").is_file()


def test_cli_report_open(tmp_path, monkeypatch):
    monkeypatch.setenv("SIGIL_HOME", str(tmp_path))
    opened: list[str] = []
    monkeypatch.setattr("sigil.cli.webbrowser.open", lambda url: opened.append(url) or True)
    rc = main(["--home", str(tmp_path), "import", str(FIXTURE), "--name", "rep-test"])
    assert rc == 0
    rc = main(["--home", str(tmp_path), "report", "rep-test", "--open"])
    assert rc == 0
    assert len(opened) == 1
    assert opened[0].startswith("file://")
    assert opened[0].endswith("/rep-test/report.html")


def test_cli_import_file_custom_name(tmp_path, monkeypatch):
    monkeypatch.setenv("SIGIL_HOME", str(tmp_path / "home"))
    src = tmp_path / "custom.md"
    src.write_text("---\ndescription: Custom test skill\n---\n\nDo work.\n", encoding="utf-8")
    rc = main(["--home", str(tmp_path / "home"), "import", str(src), "--name", "my-skill"])
    assert rc == 0
    assert (tmp_path / "home" / "labs" / "my-skill" / "SKILL.md").is_file()
