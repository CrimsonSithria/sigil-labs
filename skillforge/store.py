"""Filesystem lab store under SKILLFORGE_HOME/labs/<name>/."""

from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
from datetime import datetime, timezone
from pathlib import Path

from skillforge.models import EvalCase, LabMeta, RunScore


def utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def home_dir() -> Path:
    raw = os.environ.get("SKILLFORGE_HOME") or os.path.expanduser("~/.skillforge")
    return Path(raw).expanduser().resolve()


def labs_root() -> Path:
    root = home_dir() / "labs"
    root.mkdir(parents=True, exist_ok=True)
    return root


def slugify(name: str) -> str:
    s = name.strip().lower()
    s = re.sub(r"[^a-z0-9]+", "-", s)
    s = re.sub(r"-+", "-", s).strip("-")
    if not s:
        raise ValueError("skill name is empty after slugify")
    return s


def lab_path(name: str) -> Path:
    return labs_root() / slugify(name)


class LabStore:
    def __init__(self, name: str):
        self.name = slugify(name)
        self.root = lab_path(self.name)

    @property
    def meta_path(self) -> Path:
        return self.root / "meta.json"

    @property
    def skill_path(self) -> Path:
        return self.root / "SKILL.md"

    @property
    def source_path(self) -> Path:
        return self.root / "source.md"

    @property
    def evals_dir(self) -> Path:
        return self.root / "evals"

    @property
    def cases_path(self) -> Path:
        return self.evals_dir / "cases.jsonl"

    @property
    def locked_path(self) -> Path:
        return self.evals_dir / "locked.json"

    @property
    def versions_dir(self) -> Path:
        return self.root / "versions"

    @property
    def runs_dir(self) -> Path:
        return self.root / "runs"

    @property
    def report_path(self) -> Path:
        return self.root / "report.html"

    def exists(self) -> bool:
        return self.meta_path.is_file()

    def ensure_layout(self) -> None:
        self.root.mkdir(parents=True, exist_ok=True)
        self.evals_dir.mkdir(exist_ok=True)
        self.versions_dir.mkdir(exist_ok=True)
        self.runs_dir.mkdir(exist_ok=True)

    def create(
        self,
        description: str = "",
        ship_threshold: float | None = None,
        skill_md: str = "",
        source: str = "",
    ) -> LabMeta:
        if self.exists():
            raise FileExistsError(f"lab already exists: {self.name}")
        self.ensure_layout()
        threshold = ship_threshold
        if threshold is None:
            threshold = float(os.environ.get("SKILLFORGE_SHIP_THRESHOLD") or 90)
        now = utc_now()
        meta = LabMeta(
            name=self.name,
            description=description,
            status="draft",
            current_version=0,
            ship_threshold=threshold,
            created_at=now,
            updated_at=now,
        )
        self.write_meta(meta)
        if skill_md:
            self.write_skill(skill_md)
            self.save_version(1, skill_md)
            meta.current_version = 1
            meta.updated_at = utc_now()
            self.write_meta(meta)
        if source:
            self.source_path.write_text(source, encoding="utf-8")
        return meta

    def read_meta(self) -> LabMeta:
        if not self.meta_path.is_file():
            raise FileNotFoundError(f"lab not found: {self.name}")
        data = json.loads(self.meta_path.read_text(encoding="utf-8"))
        return LabMeta.from_dict(data)

    def write_meta(self, meta: LabMeta) -> None:
        self.ensure_layout()
        meta.updated_at = utc_now()
        self.meta_path.write_text(
            json.dumps(meta.to_dict(), indent=2) + "\n", encoding="utf-8"
        )

    def read_skill(self) -> str:
        if not self.skill_path.is_file():
            raise FileNotFoundError(f"SKILL.md missing for lab: {self.name}")
        return self.skill_path.read_text(encoding="utf-8")

    def write_skill(self, content: str) -> None:
        self.ensure_layout()
        self.skill_path.write_text(content.rstrip() + "\n", encoding="utf-8")

    def read_cases(self) -> list[EvalCase]:
        if not self.cases_path.is_file():
            return []
        cases: list[EvalCase] = []
        for line in self.cases_path.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if not line:
                continue
            cases.append(EvalCase.from_dict(json.loads(line)))
        return cases

    def write_cases(self, cases: list[EvalCase]) -> None:
        meta = self.read_meta()
        if meta.evals_locked:
            raise RuntimeError(
                f"evals are locked for {self.name}; unlock is not allowed"
            )
        self.ensure_layout()
        lines = [json.dumps(c.to_dict(), ensure_ascii=False) for c in cases]
        self.cases_path.write_text("\n".join(lines) + ("\n" if lines else ""), encoding="utf-8")

    def cases_hash(self) -> str:
        raw = self.cases_path.read_bytes() if self.cases_path.is_file() else b""
        return hashlib.sha256(raw).hexdigest()

    def lock_evals(self) -> dict:
        meta = self.read_meta()
        cases = self.read_cases()
        if not cases:
            raise RuntimeError("no eval cases to lock; run draft-evals first")
        if meta.evals_locked:
            raise RuntimeError(f"evals already locked for {self.name}")
        receipt = {
            "locked_at": utc_now(),
            "case_count": len(cases),
            "sha256": self.cases_hash(),
            "case_ids": [c.id for c in cases],
        }
        self.locked_path.write_text(
            json.dumps(receipt, indent=2) + "\n", encoding="utf-8"
        )
        meta.evals_locked = True
        meta.status = "locked"
        self.write_meta(meta)
        return receipt

    def require_locked(self) -> list[EvalCase]:
        meta = self.read_meta()
        if not meta.evals_locked:
            raise RuntimeError(f"evals not locked for {self.name}; run lock-evals")
        cases = self.read_cases()
        if not cases:
            raise RuntimeError("locked but cases.jsonl is empty")
        if self.locked_path.is_file():
            receipt = json.loads(self.locked_path.read_text(encoding="utf-8"))
            if receipt.get("sha256") and receipt["sha256"] != self.cases_hash():
                raise RuntimeError(
                    "cases.jsonl hash does not match lock receipt — eval contract was tampered with"
                )
        return cases

    def save_version(self, version: int, skill_md: str) -> Path:
        self.versions_dir.mkdir(exist_ok=True)
        path = self.versions_dir / f"v{version}.md"
        path.write_text(skill_md.rstrip() + "\n", encoding="utf-8")
        return path

    def write_version_score(self, version: int, score: RunScore) -> Path:
        path = self.versions_dir / f"v{version}.score.json"
        path.write_text(json.dumps(score.to_dict(), indent=2) + "\n", encoding="utf-8")
        return path

    def read_version(self, version: int) -> str:
        path = self.versions_dir / f"v{version}.md"
        if not path.is_file():
            raise FileNotFoundError(f"version v{version} not found")
        return path.read_text(encoding="utf-8")

    def list_versions(self) -> list[int]:
        versions: list[int] = []
        if not self.versions_dir.is_dir():
            return versions
        for p in self.versions_dir.glob("v*.md"):
            m = re.fullmatch(r"v(\d+)\.md", p.name)
            if m:
                versions.append(int(m.group(1)))
        return sorted(versions)

    def create_run_dir(self, run_id: str) -> Path:
        run_dir = self.runs_dir / run_id
        (run_dir / "with_skill").mkdir(parents=True, exist_ok=True)
        (run_dir / "without_skill").mkdir(parents=True, exist_ok=True)
        return run_dir

    def write_run_score(self, run_id: str, score: RunScore) -> Path:
        run_dir = self.runs_dir / run_id
        run_dir.mkdir(parents=True, exist_ok=True)
        path = run_dir / "scores.json"
        path.write_text(json.dumps(score.to_dict(), indent=2) + "\n", encoding="utf-8")
        return path

    def write_case_artifact(
        self, run_id: str, side: str, case_id: str, payload: dict
    ) -> Path:
        run_dir = self.runs_dir / run_id
        side_dir = run_dir / side
        side_dir.mkdir(parents=True, exist_ok=True)
        path = side_dir / f"{case_id}.json"
        path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
        return path

    def export_package(self, out_dir: Path, version: int | None = None) -> Path:
        from skillforge.export_install import install_md

        meta = self.read_meta()
        ver = version if version is not None else meta.best_version or meta.current_version
        if ver <= 0:
            skill = self.read_skill()
        else:
            skill = self.read_version(ver)
        out = Path(out_dir)
        out.mkdir(parents=True, exist_ok=True)
        skill_file = out / "SKILL.md"
        skill_file.write_text(skill.rstrip() + "\n", encoding="utf-8")
        # copy locked evals for audit trail in export
        if self.cases_path.is_file():
            evals_out = out / "evals"
            evals_out.mkdir(exist_ok=True)
            shutil.copy2(self.cases_path, evals_out / "cases.jsonl")
            if self.locked_path.is_file():
                shutil.copy2(self.locked_path, evals_out / "locked.json")
        receipt = {
            "name": meta.name,
            "exported_version": ver,
            "best_score": meta.best_score,
            "best_version": meta.best_version,
            "ship_threshold": meta.ship_threshold,
            "status": meta.status,
            "exported_at": utc_now(),
        }
        (out / "FORGE.json").write_text(
            json.dumps(receipt, indent=2) + "\n", encoding="utf-8"
        )
        (out / "INSTALL.md").write_text(install_md(meta.name), encoding="utf-8")
        return out


def list_labs() -> list[str]:
    root = labs_root()
    names: list[str] = []
    for p in sorted(root.iterdir()):
        if p.is_dir() and (p / "meta.json").is_file():
            names.append(p.name)
    return names


def parse_skill_frontmatter(skill_md: str) -> dict[str, str]:
    """Minimal YAML frontmatter parse for name/description."""
    text = skill_md.lstrip()
    if not text.startswith("---"):
        return {}
    end = text.find("\n---", 3)
    if end < 0:
        return {}
    block = text[3:end].strip()
    out: dict[str, str] = {}
    for line in block.splitlines():
        if ":" not in line:
            continue
        key, val = line.split(":", 1)
        out[key.strip()] = val.strip().strip("\"'")
    return out
