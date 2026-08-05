"""Sigil CLI."""

from __future__ import annotations

import argparse
import json
import os
import shutil
import sys
from pathlib import Path

from sigil import __version__
from sigil.draft import draft_skill_md, skill_from_import
from sigil.doctor import run_doctor
from sigil.evals import format_cases, generate_cases
from sigil.llm import LLMClient
from sigil.loop import tune_lab
from sigil.report import write_report
from sigil.runner import run_lab
from sigil.store import LabStore, list_labs, parse_skill_frontmatter, slugify


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="sigil",
        description="Lab-tested Agent Skills: draft, lock evals, score, improve, export.",
    )
    parser.add_argument("--version", action="version", version=f"sigil {__version__}")
    parser.add_argument(
        "--mock",
        action="store_true",
        help="Use deterministic mock LLM (offline / CI)",
    )
    parser.add_argument(
        "--home",
        help="Override SIGIL_HOME lab root",
    )
    sub = parser.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("create", help="Create a skill from a description")
    p.add_argument("description", help="What the skill should do")
    p.add_argument("--name", help="Skill slug (default: derived from draft)")
    p.add_argument("--threshold", type=float, default=None)

    p = sub.add_parser("import", help="Import an existing SKILL.md or skill directory")
    p.add_argument("path", help="Path to SKILL.md or skill folder")
    p.add_argument("--name", help="Override skill name")
    p.add_argument("--threshold", type=float, default=None)

    p = sub.add_parser("draft-evals", help="Generate eval cases from current skill")
    p.add_argument("name")
    p.add_argument("-n", type=int, default=3, help="Number of cases (default 3)")

    p = sub.add_parser("show-evals", help="Print eval cases")
    p.add_argument("name")

    p = sub.add_parser("lock-evals", help="Lock the eval contract (immutable)")
    p.add_argument("name")

    p = sub.add_parser("run", help="Score current skill vs base model")
    p.add_argument("name")
    p.add_argument("--version", type=int, default=None)

    p = sub.add_parser("tune", help="Improve loop until ship threshold or max rounds")
    p.add_argument("name")
    p.add_argument("--max-rounds", type=int, default=None)
    p.add_argument("--threshold", type=float, default=None)

    p = sub.add_parser("status", help="Show lab status")
    p.add_argument("name")

    p = sub.add_parser("list", help="List labs")

    p = sub.add_parser("export", help="Export portable skill package")
    p.add_argument("name")
    p.add_argument("--out", required=True, help="Output directory")
    p.add_argument("--version", type=int, default=None)

    p = sub.add_parser("report", help="Write HTML report")
    p.add_argument("name")
    p.add_argument("--open", action="store_true", help="Open report in browser (macOS)")

    p = sub.add_parser("dry-run", help="Full offline pipeline on a lab (mock LLM)")
    p.add_argument("name")
    p.add_argument("--max-rounds", type=int, default=2)

    p = sub.add_parser("doctor", help="Print config health (home, labs, API, model)")

    p = sub.add_parser(
        "setup",
        help="Write cloud.md + AGENTS.md/agent.md and install harness skills",
    )
    p.add_argument(
        "--path",
        default=None,
        help="Directory to write docs into (default: sigil repo or cwd)",
    )
    p.add_argument(
        "--no-skills",
        action="store_true",
        help="Skip installing bundled skills into ~/.claude/skills etc.",
    )
    p.add_argument(
        "--skills-only",
        action="store_true",
        help="Only install harness skills, do not rewrite docs",
    )

    args = parser.parse_args(argv)
    if args.home:
        os.environ["SIGIL_HOME"] = args.home

    # no-LLM commands
    if args.cmd == "doctor":
        try:
            return run_doctor()
        except Exception as e:
            print(f"error: {e}", file=sys.stderr)
            return 1
    if args.cmd == "setup":
        try:
            return cmd_setup(args)
        except Exception as e:
            print(f"error: {e}", file=sys.stderr)
            return 1

    mock = bool(args.mock or args.cmd == "dry-run")
    client = LLMClient(mock=mock)

    try:
        if args.cmd == "create":
            return cmd_create(args, client)
        if args.cmd == "import":
            return cmd_import(args)
        if args.cmd == "draft-evals":
            return cmd_draft_evals(args, client)
        if args.cmd == "show-evals":
            return cmd_show_evals(args)
        if args.cmd == "lock-evals":
            return cmd_lock_evals(args)
        if args.cmd == "run":
            return cmd_run(args, client)
        if args.cmd == "tune":
            return cmd_tune(args, client)
        if args.cmd == "status":
            return cmd_status(args)
        if args.cmd == "list":
            return cmd_list()
        if args.cmd == "export":
            return cmd_export(args)
        if args.cmd == "report":
            return cmd_report(args)
        if args.cmd == "dry-run":
            return cmd_dry_run(args, client)
    except Exception as e:
        print(f"error: {e}", file=sys.stderr)
        return 1
    return 0


def cmd_setup(args: argparse.Namespace) -> int:
    from sigil.setup_docs import install_bundled_skills, run_setup, write_docs

    if args.skills_only:
        paths = install_bundled_skills()
        print(f"installed {len(paths)} skill copies into harness skill dirs")
        for p in paths[:12]:
            print(f"  {p}")
        if len(paths) > 12:
            print(f"  … +{len(paths) - 12} more")
        return 0

    path = Path(args.path).resolve() if args.path else None
    result = run_setup(path=path, skills=not args.no_skills, home_docs=True)
    print("sigil setup")
    print("  targets:")
    for t in result["targets"]:
        print(f"    {t}")
    print(f"  docs written: {len(result['docs'])}")
    for d in result["docs"]:
        print(f"    {d}")
    if not args.no_skills:
        print(f"  harness skills: {len(result['skills'])} installs")
        for s in result["skills"][:8]:
            print(f"    {s}")
        if len(result["skills"]) > 8:
            print(f"    … +{len(result['skills']) - 8} more")
    return 0


def cmd_create(args: argparse.Namespace, client: LLMClient) -> int:
    skill_md = draft_skill_md(args.description, name=args.name, client=client)
    fm = parse_skill_frontmatter(skill_md)
    name = slugify(args.name or fm.get("name") or "skill")
    store = LabStore(name)
    meta = store.create(
        description=args.description,
        ship_threshold=args.threshold,
        skill_md=skill_md,
        source=args.description,
    )
    print(f"created lab: {meta.name}")
    print(f"  path: {store.root}")
    print(f"  version: v{meta.current_version}")
    print(f"  status: {meta.status}")
    print("next: sigil draft-evals", meta.name)
    return 0


def cmd_import(args: argparse.Namespace) -> int:
    path = Path(args.path).expanduser().resolve()
    if path.is_dir():
        skill_file = path / "SKILL.md"
        if not skill_file.is_file():
            raise FileNotFoundError(f"no SKILL.md in {path}")
        content = skill_file.read_text(encoding="utf-8")
        name = args.name or path.name
    else:
        content = path.read_text(encoding="utf-8")
        name = args.name or path.parent.name if path.name == "SKILL.md" else path.stem

    skill_md = skill_from_import(content, name=name)
    fm = parse_skill_frontmatter(skill_md)
    name = slugify(args.name or fm.get("name") or name)
    store = LabStore(name)
    desc = fm.get("description") or f"Imported from {path}"
    meta = store.create(
        description=desc,
        ship_threshold=args.threshold,
        skill_md=skill_md,
        source=f"imported:{path}",
    )
    # copy sibling resources if importing a directory
    if path.is_dir():
        for sub in ("scripts", "references", "assets", "evals"):
            src = path / sub
            if src.is_dir():
                dst = store.root / sub
                if dst.exists():
                    shutil.rmtree(dst)
                shutil.copytree(src, dst)
    print(f"imported lab: {meta.name}")
    print(f"  path: {store.root}")
    print("next: sigil draft-evals", meta.name)
    return 0


def cmd_draft_evals(args: argparse.Namespace, client: LLMClient) -> int:
    store = LabStore(args.name)
    skill = store.read_skill()
    cases = generate_cases(skill, n=args.n, client=client)
    store.write_cases(cases)
    meta = store.read_meta()
    meta.status = "evals_drafted"
    store.write_meta(meta)
    print(f"drafted {len(cases)} cases for {store.name}")
    print(format_cases(cases))
    print("review, then: sigil lock-evals", store.name)
    return 0


def cmd_show_evals(args: argparse.Namespace) -> int:
    store = LabStore(args.name)
    cases = store.read_cases()
    if not cases:
        print("no cases; run draft-evals first")
        return 1
    meta = store.read_meta()
    print(f"lab: {store.name}  locked={meta.evals_locked}")
    print(format_cases(cases))
    return 0


def cmd_lock_evals(args: argparse.Namespace) -> int:
    store = LabStore(args.name)
    receipt = store.lock_evals()
    print(f"locked {receipt['case_count']} cases for {store.name}")
    print(f"  sha256: {receipt['sha256'][:16]}…")
    print(f"  at: {receipt['locked_at']}")
    print("next: sigil run", store.name)
    return 0


def cmd_run(args: argparse.Namespace, client: LLMClient) -> int:
    store = LabStore(args.name)
    score = run_lab(store, client=client, version=args.version)
    path = write_report(store, score=score)
    _print_score(store.name, score)
    print(f"report: {path}")
    return 0


def cmd_tune(args: argparse.Namespace, client: LLMClient) -> int:
    store = LabStore(args.name)
    result = tune_lab(
        store,
        client=client,
        max_rounds=args.max_rounds,
        threshold=args.threshold,
    )
    path = write_report(store, score=result.final_score)
    print(f"tune finished: {result.stopped_reason}")
    print(f"  rounds: {result.rounds}")
    print(f"  accepted versions: {result.accepted_versions or 'none'}")
    _print_score(store.name, result.final_score)
    print(f"report: {path}")
    return 0


def cmd_status(args: argparse.Namespace) -> int:
    store = LabStore(args.name)
    meta = store.read_meta()
    print(json.dumps(meta.to_dict(), indent=2))
    print(f"versions: {store.list_versions()}")
    print(f"cases: {len(store.read_cases())}  locked={meta.evals_locked}")
    return 0


def cmd_list() -> int:
    names = list_labs()
    if not names:
        print("no labs")
        return 0
    for name in names:
        store = LabStore(name)
        meta = store.read_meta()
        print(
            f"{name:30}  v{meta.current_version}  "
            f"best={meta.best_score:5.1f}  {meta.status}"
        )
    return 0


def cmd_export(args: argparse.Namespace) -> int:
    store = LabStore(args.name)
    out = store.export_package(Path(args.out), version=args.version)
    print(f"exported {store.name} → {out}")
    return 0


def cmd_report(args: argparse.Namespace) -> int:
    store = LabStore(args.name)
    path = write_report(store)
    print(path)
    if args.open:
        os.system(f'open "{path}"')  # noqa: S605 — local path only
    return 0


def cmd_dry_run(args: argparse.Namespace, client: LLMClient) -> int:
    """Offline end-to-end: ensure lab has skill+evals, lock if needed, tune briefly."""
    store = LabStore(args.name)
    if not store.exists():
        # bootstrap a fixture-like skill
        skill = draft_skill_md(
            "Reviews a git diff and flags real correctness bugs, never style nits",
            name=args.name,
            client=client,
        )
        store.create(
            description="dry-run bootstrap",
            skill_md=skill,
            source="dry-run",
        )
        print(f"bootstrapped lab {store.name}")

    if not store.read_cases():
        cases = generate_cases(store.read_skill(), n=3, client=client)
        store.write_cases(cases)
        print(f"drafted {len(cases)} cases")

    meta = store.read_meta()
    if not meta.evals_locked:
        store.lock_evals()
        print("evals locked")

    result = tune_lab(store, client=client, max_rounds=args.max_rounds)
    path = write_report(store, score=result.final_score)
    print(f"dry-run done: {result.stopped_reason}")
    _print_score(store.name, result.final_score)
    print(f"report: {path}")
    return 0


def _print_score(name: str, score) -> None:
    print(f"lab: {name}  version: v{score.version}  run: {score.run_id}")
    print(f"  with skill:  {score.with_skill_mean:.1f}")
    print(f"  base model:  {score.without_skill_mean:.1f}")
    print(f"  lift:        {score.lift:+.1f}")
    print(f"  cases:       {score.passed_cases}/{score.total_cases} passing")
    print(f"  ship ready:  {score.ship_ready}")


if __name__ == "__main__":
    raise SystemExit(main())
