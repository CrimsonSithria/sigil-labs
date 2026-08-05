# Sigil — Agent Notes

Local-first lab for Agent Skills (`SKILL.md` as sealed sigils).

## Commands

```bash
pip install -e ".[dev]"
pytest -q
sigil dry-run demo-skill
```

## Architecture

- `sigil/store.py` — filesystem lab under `$SIGIL_HOME/labs/<name>/`
- `sigil/llm.py` — OpenAI-compatible client + mock mode
- `sigil/runner.py` — with_skill vs without_skill runs
- `sigil/judge.py` — assertion grading
- `sigil/loop.py` — monotonic improve loop
- `sigil/cli.py` — entrypoint

## Invariants

1. Locked evals never change during tune.
2. Accept a new version only if score strictly improves.
3. Export is portable Agent Skills package + `SIGIL.json` receipt.
