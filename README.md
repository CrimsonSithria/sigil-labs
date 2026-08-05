# Sigil

**Lab-tested sigils for AI agents.**

A *sigil* is a sealed `SKILL.md` — instructions that bind an agent to one job. Sigil is the local lab that drafts them, locks evals, scores **with vs without**, and only ships versions the evidence backs.

Crimson Horizon. Local-first. Your sigils stay on disk.

## Install

```bash
cd ~/Desktop/sigil
python3 -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
```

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
sigil import ~/.claude/skills/bytemd-prod-health-check --name bytemd-prod-health-check
sigil draft-evals bytemd-prod-health-check
sigil lock-evals bytemd-prod-health-check
sigil run bytemd-prod-health-check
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

## Product rules (the evidence gate)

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

### Install also refreshes docs + agent skills

```bash
pip install -e ".[dev]"   # post-install hook updates docs + skills
# or anytime:
sigil setup               # repo + ~/.sigil docs, and ~/.claude/skills/sigil*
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

## Org

Private repo: [CrimsonSithria/sigil-labs](https://github.com/CrimsonSithria/sigil-labs)

## License

MIT
