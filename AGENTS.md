# SkillForge — Agent Notes

Local-first lab for Agent Skills (`SKILL.md`).

## Commands

```bash
pip install -e ".[dev]"
pytest -q
skillforge dry-run demo-skill
```

## Architecture

- `skillforge/store.py` — filesystem lab under `$SKILLFORGE_HOME/labs/<name>/`
- `skillforge/llm.py` — OpenAI-compatible client + mock mode
- `skillforge/runner.py` — with_skill vs without_skill runs
- `skillforge/judge.py` — assertion grading
- `skillforge/loop.py` — monotonic improve loop
- `skillforge/cli.py` — entrypoint

## Invariants

1. Locked evals never change during tune.
2. Accept a new version only if score strictly improves.
3. Export is portable Agent Skills package + `FORGE.json` receipt.
