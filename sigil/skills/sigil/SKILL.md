---
name: sigil
description: >
  Use the Sigil CLI to lab-test Agent Skills (SKILL.md sigils): create/import,
  draft and lock evals, score with vs without skill, tune until ship threshold,
  export portable packages. Use whenever the user mentions Sigil, skill evals,
  skill lab, proving a skill, skill lift, draft-evals, lock-evals, or wants
  a with-vs-without score for a skill. Prefer a live `sigil run` over a dry-run number or an unscored SKILL.md.
---

# Sigil — use the lab

## What Sigil is

Local-first lab for **sigils** (`SKILL.md` + optional resources). Pipeline:

**create/import → draft-evals → lock-evals → run → tune → export/report**

## Prerequisites

```bash
sigil doctor
```

Need API for live runs (`SIGIL_API_KEY` or OpenAI/DeepSeek key). Offline: `sigil --mock` / `sigil dry-run`.

Offline scores are scripted: the mock judge floors the with-skill side at 70 and caps the baseline at 55. Do not report that lift. A live `sigil run` is one model answering and one model grading (same model unless `SIGIL_JUDGE_MODEL` is set). The grader sees which side had the skill. Default draft is 3 cases.

## Commands you will run

| Step | Command |
|------|---------|
| Create | `sigil create "…" --name <slug>` |
| Import | `sigil import <path-to-skill-dir-or-SKILL.md> --name <slug>` |
| Evals | `sigil draft-evals <slug> [-n 3]` then `sigil show-evals <slug>` |
| Lock | `sigil lock-evals <slug>` |
| Score | `sigil run <slug>` |
| Improve | `sigil tune <slug>` |
| Status | `sigil list` · `sigil status <slug>` |
| Export | `sigil export <slug> --out <dir>` |
| Report | `sigil report <slug> [--open]` |
| Docs/skills install | `sigil setup [--path .] [--no-skills] [--skills-only]` |
| Queue add | `sigil queue add <labs…> [--job run\|tune\|full]` |
| Queue drain | `sigil queue drain --workers N` |
| Batch parallel | `sigil batch <labs…> --workers N` |

Parallel: multiple **labs** via queue/batch; multiple **cases** inside a lab via `--case-workers` / `SIGIL_CASE_WORKERS`.

Global flags: `--mock`, `--home <dir>`, `--version`.

## Rules

1. After draft-evals, **show** cases; only lock when acceptable.
2. Never hand-edit locked `cases.jsonl`.
3. Prefer `tune` over rewriting SKILL.md without re-scoring.
4. Report **with_skill / base / lift / ship_ready** from `run` or `status`.
5. Export includes `SKILL.md`, `SIGIL.json`, `INSTALL.md`, locked evals.

## Where data lives

`$SIGIL_HOME/labs/<slug>/` (default `~/.sigil/labs/`).

## Harness install of an export

See `INSTALL.md` in the export dir, or project `cloud.md` after `sigil setup`.

## Related

For **creating a new skill end-to-end with Sigil**, also load **`sigil-create-skill`**.
