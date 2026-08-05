# Sigil — agent guide

> **Generated/updated by `sigil setup` / package install.**  
> Sigil version: `0.1.1` · written: `2026-08-05T09:14:48Z` · CLI: `/Users/dev/Desktop/sigil/.venv/bin/python -m sigil.cli`

You are working in or with **Sigil**: a local lab that turns Agent Skills (`SKILL.md`) into **evidence-backed sigils**.

## When to use Sigil

- User wants a **new skill** with evals, not vibes
- User wants to **import** an existing `SKILL.md` and measure lift
- User asks to **tune / prove / ship** a skill
- User asks “does this skill actually help?”

Load skills: **`sigil`** (CLI usage) and **`sigil-create-skill`** (create/tune workflow).

## Non-negotiable lab rules

1. **Lock evals before tuning** — after `draft-evals`, human or agent reviews, then `lock-evals`. Locked cases never change mid-tune.
2. **Score both sides** — with skill vs without (base model). Report lift.
3. **Monotonic versions** — only keep a version if score strictly improves.
4. **Ship threshold** — default 90 (`SIGIL_SHIP_THRESHOLD`). Prefer `tune` over endless hand-edits.
5. **Export is the deliverable** — `SKILL.md` + `SIGIL.json` + `INSTALL.md` + locked evals.

## Command map

| Goal | Command |
|------|---------|
| Health | `sigil doctor` |
| New from prose | `sigil create "…" --name <slug>` |
| From existing skill | `sigil import <path> --name <slug>` |
| Generate cases | `sigil draft-evals <name> [-n 3]` |
| Review cases | `sigil show-evals <name>` |
| Freeze contract | `sigil lock-evals <name>` |
| Score once | `sigil run <name>` |
| Improve loop | `sigil tune <name>` |
| List labs | `sigil list` / `sigil status <name>` |
| Package | `sigil export <name> --out <dir>` |
| Report | `sigil report <name> [--open]` |
| Offline CI | `sigil --mock …` or `sigil dry-run <name>` |
| Refresh this file + cloud.md + harness skills | `sigil setup` |

## Env

- `SIGIL_API_KEY` / `OPENAI_API_KEY` / `DEEPSEEK_API_KEY`
- `SIGIL_BASE_URL`, `SIGIL_MODEL`, `SIGIL_JUDGE_MODEL`
- `SIGIL_HOME` (default `~/.sigil`)

## Paths

Labs: `$SIGIL_HOME/labs/<name>/`  
Package root (this repo when developing): see `cloud.md`.

## Agent anti-patterns

- Do not invent eval scores without `sigil run` / `tune`
- Do not edit `evals/cases.jsonl` after lock (tamper fails the run)
- Do not claim a skill “ships” below threshold without user override
- Tool-heavy skills (SigNoz, live prod) score poorly on **chat-only** judges — say so; prefer procedure/assertion evals or agent harness later

## Create a skill (short path)

See skill **`sigil-create-skill`**. Minimum:

```bash
sigil create "<job>" --name <slug>
sigil draft-evals <slug>
sigil lock-evals <slug>
sigil run <slug>
# if score < threshold:
sigil tune <slug>
sigil export <slug> --out ./dist/<slug>
```
