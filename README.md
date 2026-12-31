# Sigil

**A local lab for Agent Skills.**

A *sigil* is a `SKILL.md` plus a locked eval set. Sigil drafts the skill, freezes the cases, scores the model with the skill and without it, and can rewrite the skill until a threshold. You decide whether that score is good enough to keep.

Crimson Horizon. Local-first. Labs stay on disk under `~/.sigil`.

## What a score means

`sigil dry-run` and `sigil --mock` never call a model. The offline judge floors the with-skill side at 70 and caps the baseline at 55, so the lift is scripted. Use that path to check the CLI.

`sigil run` and `sigil tune` call an OpenAI-compatible API. One model answers the case. One model grades it — the same model, unless you set `SIGIL_JUDGE_MODEL`. The grader is told which side had the skill. The default draft is 3 cases. A case counts as passing at 70. The lab marks ship-ready when the with-skill mean reaches 90. That is a score on a small locked set, not a held-out proof that the skill helps.

## Install

From a checkout of this repo:

```bash
git clone https://github.com/CrimsonSithria/sigil-labs.git
cd sigil-labs
python3 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
```

`pip install` only installs the package. It does not write agent docs or copy skills into Claude, Codex, or Grok. Run `sigil setup` when you want that.

The command is `sigil`. The Python distribution name is **`sigil-labs`**. The name `sigil` on PyPI is a different project (Joshua Ginsberg's outbound gateway for AWS API calls, [j00bar/sigil](https://github.com/j00bar/sigil)).

Source: [github.com/CrimsonSithria/sigil-labs](https://github.com/CrimsonSithria/sigil-labs)

## Configure

OpenAI-compatible API (OpenAI, Azure OpenAI, DeepSeek, local vLLM, LM Studio, etc.):

```bash
export SIGIL_API_KEY=sk-...          # or OPENAI_API_KEY / DEEPSEEK_API_KEY
export SIGIL_BASE_URL=https://api.openai.com/v1
export SIGIL_MODEL=gpt-4o-mini       # target model under test
export SIGIL_JUDGE_MODEL=gpt-4o-mini # optional; defaults to target
```

Optional:

```bash
export SIGIL_HOME=~/.sigil           # default lab root
export SIGIL_SHIP_THRESHOLD=90       # default ship score
export SIGIL_MAX_ROUNDS=10           # tune loop cap
```

## Quickstart

```bash
# 1. Create a sigil from a plain-language job description
sigil create "Reviews a git diff and flags real correctness bugs, never style nits" \
  --name code-reviewer

# 2. Generate eval cases (default: 3)
sigil draft-evals code-reviewer

# 3. Inspect and lock the contract (immutable after this)
sigil show-evals code-reviewer
sigil lock-evals code-reviewer

# 4. Score current version vs base model
sigil run code-reviewer

# 5. Improve until score >= threshold (default 90) or max rounds
sigil tune code-reviewer

# 6. Export + HTML report
sigil export code-reviewer --out ./dist/code-reviewer
sigil report code-reviewer
```

Import an existing skill:

```bash
sigil import ~/.claude/skills/my-skill --name my-skill
sigil draft-evals my-skill
sigil lock-evals my-skill
sigil run my-skill
```

## Lab layout

Each lab lives under `$SIGIL_HOME/labs/<name>/`:

```text
code-reviewer/
├── meta.json
├── SKILL.md
├── source.md
├── evals/
│   ├── cases.jsonl
│   └── locked.json
├── versions/
│   ├── v1.md
│   └── v1.score.json
├── runs/
│   └── <run-id>/
└── report.html
```

## Product rules

1. **Eval contract is fixed.** Once locked, cases do not change during tuning.
2. **Baseline is the base model.** Every score includes with-skill and without-skill.
3. **Monotonic accept.** A new version is kept only if its score is strictly higher than the previous best.
4. **Ship threshold.** Tuning stops when score ≥ target (default 90) or max rounds hit.
5. **Portable export.** Standard Agent Skills package + `SIGIL.json` receipt + `INSTALL.md`.

## How the CLI works

Lifecycle (one lab = one skill slug under `$SIGIL_HOME/labs/<name>/`):

```text
create / import  →  draft-evals  →  lock-evals  →  run  →  tune  →  export / report
     SKILL.md         cases.jsonl     immutable      score     improve     package
```

| Command | Purpose |
|---------|---------|
| `sigil create "..."` | Draft from description |
| `sigil import <path>` | Import existing `SKILL.md` or skill dir |
| `sigil draft-evals <name>` | Generate eval cases |
| `sigil show-evals <name>` | Print cases |
| `sigil lock-evals <name>` | Freeze the eval contract |
| `sigil run <name>` | Score current version |
| `sigil tune <name>` | Improve loop |
| `sigil status <name>` | Versions + scores |
| `sigil list` | All labs |
| `sigil export <name>` | Portable package (+ `INSTALL.md`) |
| `sigil report <name>` | HTML report |
| `sigil dry-run <name>` | Offline mock pipeline |
| `sigil doctor` | Config health |
| `sigil setup` | Write `cloud.md` + `AGENTS.md`/`agent.md`; install harness skills |
| `sigil queue add <labs…>` | Enqueue labs (`--job run\|tune\|full`) |
| `sigil queue list` | Show queue |
| `sigil queue drain --workers N` | Run pending jobs in parallel |
| `sigil batch <labs…>` | Enqueue + drain in one shot |
| `sigil run --case-workers N` | Parallel eval cases inside one lab |

### Parallel queue

Labs are independent — run many at once:

```bash
# enqueue then drain
sigil queue add skill-a skill-b skill-c --job run
sigil queue drain --workers 4

# one-shot batch
sigil --mock batch skill-a skill-b skill-c --workers 3 --job full

# within one lab, parallelize cases
sigil run my-skill --case-workers 3
```

Env: `SIGIL_QUEUE_WORKERS` (default 4), `SIGIL_CASE_WORKERS` (default 2).

Jobs live in `$SIGIL_HOME/queue/jobs.json`.

### Docs and harness skills

`sigil setup` writes `cloud.md`, `AGENTS.md`, and `agent.md`, and copies the bundled skills into the harness skill directories. Those markdown files are machine-local. Do not commit them.

```bash
sigil setup
sigil setup --skills-only
```

Bundled skills for agents/harnesses:

- **`sigil`** — how to operate the CLI
- **`sigil-create-skill`** — create/import/tune a new skill *with* Sigil

## Development

```bash
pip install -e ".[dev]"
pytest -q
sigil dry-run fixture-code-reviewer
```

## License

MIT
