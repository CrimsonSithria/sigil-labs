# SkillForge

**Lab-tested Agent Skills for AI coding agents.**

Draft a `SKILL.md`, lock a small eval contract, score **with skill vs without skill**, keep only versions that improve the score, and ship when evidence says so. Export to Claude Code, Codex, Cursor, opencode, Grok, and any harness that loads Agent Skills.

Inspired by the same problem space as skilltune.dev — built from scratch for Crimson Horizon. Local-first. No cloud lab. Your skills stay on disk.

## Install

```bash
cd ~/GitHub/skillforge
pip install -e ".[dev]"
# or without editable: pip install -e .
```

## Configure

OpenAI-compatible API (OpenAI, Azure OpenAI, DeepSeek, local vLLM, LM Studio, etc.):

```bash
export SKILLFORGE_API_KEY=sk-...          # or OPENAI_API_KEY
export SKILLFORGE_BASE_URL=https://api.openai.com/v1
export SKILLFORGE_MODEL=gpt-4o-mini       # target model under test
export SKILLFORGE_JUDGE_MODEL=gpt-4o-mini # optional; defaults to target
```

Optional:

```bash
export SKILLFORGE_HOME=~/.skillforge      # default lab root
export SKILLFORGE_SHIP_THRESHOLD=90       # default ship score
export SKILLFORGE_MAX_ROUNDS=10           # tune loop cap
```

## Quickstart

```bash
# 1. Create a skill from a plain-language job description
skillforge create "Reviews a git diff and flags real correctness bugs, never style nits" \
  --name code-reviewer

# 2. Generate eval cases from the skill (default: 3)
skillforge draft-evals code-reviewer

# 3. Inspect and lock the contract (immutable after this)
skillforge show-evals code-reviewer
skillforge lock-evals code-reviewer

# 4. Score current version vs base model
skillforge run code-reviewer

# 5. Improve until score >= threshold (default 90) or max rounds
skillforge tune code-reviewer

# 6. Export + HTML report
skillforge export code-reviewer --out ./dist/code-reviewer
skillforge report code-reviewer
```

Import an existing skill:

```bash
skillforge import ~/.claude/skills/bytemd-prod-health-check --name bytemd-prod-health-check
skillforge draft-evals bytemd-prod-health-check
skillforge lock-evals bytemd-prod-health-check
skillforge run bytemd-prod-health-check
```

## Lab layout

Each skill lives under `$SKILLFORGE_HOME/labs/<name>/`:

```text
code-reviewer/
├── meta.json              # name, threshold, status, scores
├── SKILL.md               # current working skill
├── source.md              # original description (if created from prose)
├── evals/
│   ├── cases.jsonl        # draft or locked cases
│   └── locked.json        # lock receipt (hash + timestamp)
├── versions/
│   ├── v1.md
│   ├── v1.score.json
│   └── ...
├── runs/
│   └── <run-id>/
│       ├── with_skill/<case>.json
│       ├── without_skill/<case>.json
│       └── scores.json
└── report.html
```

## Product rules (the evidence gate)

1. **Eval contract is fixed.** Once locked, cases do not change during tuning.
2. **Baseline is the base model.** Every score includes with-skill and without-skill.
3. **Monotonic accept.** A new version is kept only if its score is strictly higher than the previous best.
4. **Ship threshold.** Tuning stops when score ≥ target (default 90) or max rounds hit.
5. **Portable export.** Output is a standard Agent Skills package (`SKILL.md` + optional resources).

## CLI reference

| Command | Purpose |
|---------|---------|
| `skillforge create "..."` | Draft skill from description |
| `skillforge import <path>` | Import existing `SKILL.md` or skill dir |
| `skillforge draft-evals <name>` | Generate eval cases |
| `skillforge show-evals <name>` | Print cases |
| `skillforge lock-evals <name>` | Freeze the eval contract |
| `skillforge run <name>` | Score current skill |
| `skillforge tune <name>` | Improve loop |
| `skillforge status <name>` | Versions + scores |
| `skillforge list` | All labs |
| `skillforge export <name>` | Write portable package (+ `INSTALL.md`) |
| `skillforge report <name>` | Write/open HTML report |
| `skillforge dry-run <name>` | Score with fixture/mock (no API) |
| `skillforge doctor` | Config health (home, labs, API, model) |

Check local config without hitting the network:

```bash
skillforge doctor
```

Export includes `INSTALL.md` with install paths for Claude Code, Codex, Cursor, and opencode.

## How scoring works

For each locked case:

1. Call the **target** model with the skill body injected as instructions.
2. Call the same model **without** the skill (baseline).
3. Call the **judge** model with the case assertions; grade both outputs.
4. Case score = fraction of assertions passed (0–100).
5. Lab score = mean of case scores for the with-skill side.
6. Lift = with-skill mean − without-skill mean.

Deterministic mock mode (`--mock` / `dry-run`) exists for offline CI.

## Development

```bash
pip install -e ".[dev]"
pytest -q
skillforge dry-run fixture-code-reviewer   # uses tests/fixtures after import
```

## Org

Private repo: [CrimsonSithria/skillforge](https://github.com/CrimsonSithria/skillforge)

## License

MIT
