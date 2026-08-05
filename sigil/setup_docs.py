"""Write cloud.md + AGENTS.md and install harness skills (post-install / sigil setup)."""

from __future__ import annotations

import os
import shutil
import sys
from datetime import datetime, timezone
from importlib import resources
from pathlib import Path

from sigil import __version__


def _package_root() -> Path:
    return Path(__file__).resolve().parent


def _cli_path() -> str:
    return shutil.which("sigil") or f"{sys.executable} -m sigil.cli"


def _render(template: str) -> str:
    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    return (
        template.replace("__SIGIL_VERSION__", __version__)
        .replace("__SIGIL_WRITTEN_AT__", now)
        .replace("__SIGIL_CLI__", _cli_path())
    )


def load_template(name: str) -> str:
    """Load template from package (importlib.resources or filesystem)."""
    path = _package_root() / "templates" / name
    if path.is_file():
        return path.read_text(encoding="utf-8")
    try:
        ref = resources.files("sigil").joinpath("templates", name)
        return ref.read_text(encoding="utf-8")
    except Exception as e:
        raise FileNotFoundError(f"sigil template missing: {name}") from e


def write_docs(target_dir: Path, *, names: tuple[str, ...] = ("cloud.md", "AGENTS.md", "agent.md")) -> list[Path]:
    """Write/update cloud.md and agent docs in target_dir. agent.md mirrors AGENTS.md."""
    target_dir = Path(target_dir).resolve()
    target_dir.mkdir(parents=True, exist_ok=True)
    written: list[Path] = []

    cloud = _render(load_template("cloud.md"))
    agents = _render(load_template("AGENTS.md"))

    mapping = {
        "cloud.md": cloud,
        "AGENTS.md": agents,
        "agent.md": agents,  # alias for harnesses that look for agent.md
    }
    for name in names:
        if name not in mapping:
            continue
        path = target_dir / name
        path.write_text(mapping[name], encoding="utf-8")
        written.append(path)
    return written


def skills_source_dir() -> Path:
    return _package_root() / "skills"


def harness_skill_roots() -> list[Path]:
    home = Path.home()
    return [
        home / ".claude" / "skills",
        home / ".codex" / "skills",
        home / ".agents" / "skills",
        home / ".grok" / "skills",
        home / ".cursor" / "skills",
        home / ".config" / "opencode" / "skills",
    ]


def install_bundled_skills(roots: list[Path] | None = None) -> list[str]:
    """Copy packaged skills into harness skill directories. Returns installed paths."""
    src_root = skills_source_dir()
    if not src_root.is_dir():
        return []
    roots = roots if roots is not None else harness_skill_roots()
    installed: list[str] = []
    for skill_dir in sorted(src_root.iterdir()):
        if not skill_dir.is_dir() or not (skill_dir / "SKILL.md").is_file():
            continue
        name = skill_dir.name
        for root in roots:
            root.mkdir(parents=True, exist_ok=True)
            dest = root / name
            if dest.exists():
                shutil.rmtree(dest)
            shutil.copytree(skill_dir, dest)
            installed.append(str(dest))
    return installed


def discover_repo_root(start: Path | None = None) -> Path | None:
    """Walk up for a Sigil checkout (pyproject name sigil)."""
    cur = (start or Path.cwd()).resolve()
    for _ in range(8):
        py = cur / "pyproject.toml"
        if py.is_file():
            text = py.read_text(encoding="utf-8", errors="replace")
            if 'name = "sigil"' in text or "name = 'sigil'" in text:
                return cur
        if cur.parent == cur:
            break
        cur = cur.parent
    return None


def run_setup(
    path: Path | None = None,
    *,
    skills: bool = True,
    home_docs: bool = True,
) -> dict:
    """
    Update cloud.md + AGENTS.md/agent.md in:
    - path (default: cwd if sigil repo, else SIGIL_HOME)
    - always $SIGIL_HOME for operator reference
    Optionally install bundled skills into harness dirs.
    """
    results: dict = {"docs": [], "skills": [], "targets": []}
    sigil_home = Path(os.environ.get("SIGIL_HOME") or Path.home() / ".sigil").expanduser()

    targets: list[Path] = []
    if path is not None:
        targets.append(Path(path).resolve())
    else:
        repo = discover_repo_root()
        if repo is not None:
            targets.append(repo)
        targets.append(Path.cwd().resolve())

    # dedupe
    seen: set[Path] = set()
    uniq: list[Path] = []
    for t in targets:
        if t not in seen:
            seen.add(t)
            uniq.append(t)

    if home_docs:
        if sigil_home not in seen:
            uniq.append(sigil_home)

    for t in uniq:
        docs = write_docs(t)
        results["docs"].extend(str(p) for p in docs)
        results["targets"].append(str(t))

    if skills:
        results["skills"] = install_bundled_skills()

    return results


def post_install_hook() -> None:
    """Called after pip install/develop — refresh home docs + harness skills."""
    try:
        # Prefer writing into the source checkout when editable-installed
        root = _package_root().parent
        path = root if (root / "pyproject.toml").is_file() else None
        run_setup(path=path, skills=True, home_docs=True)
    except Exception as e:
        print(f"sigil: post-install setup warning: {e}", file=sys.stderr)
