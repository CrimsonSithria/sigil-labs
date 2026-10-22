---
name: sigil-create-skill
description: >
  Create a new Agent Skill (SKILL.md sigil) using the Sigil lab — not by writing
  SKILL.md alone. Use when the user wants a new skill, to capture a workflow as a
  skill, to improve an existing skill with evals, or says "make a skill with Sigil",
  "lab-test this skill", "prove this skill", or "turn this into a skill". Always
  prefer Sigil create/import → draft-evals → lock → run/tune → export over freehand
  SKILL.md only.
---

# Create a skill with Sigil

## Goal

Ship a **lab-tested** sigil: `SKILL.md` + locked evals + score (and preferably tune to threshold).

## Preconditions

1. `sigil doctor` — note API key / mock.
2. If missing CLI: install from repo (`pip install -e ".[dev]"`) then `sigil setup --skills`.
3. Load sibling skill **`sigil`** for full command reference.

## Path A — brand new skill

1. **Interview** (short): outcome, trigger phrases, output format, hard boundaries, edge cases.
2. **Create**
   ```bash
   sigil create "<one-paragraph job description including triggers>" --name <kebab-slug>
   ```
   Or draft prose then create. Prefer a pushy `description` in frontmatter (when to trigger).
3. **Evals**
   ```bash
   sigil draft-evals <slug> -n 3
   sigil show-evals <slug>
   ```
   Adjust by re-drafting **before** lock if cases are wrong. Do not lock garbage cases.
4. **Lock**
   ```bash
   sigil lock-evals <slug>
   ```
5. **Score**
   ```bash
   sigil run <slug>
   ```
   Record with_skill, base, lift.
6. **Tune** (if below threshold, default 90)
   ```bash
   sigil tune <slug>
   ```
7. **Export + install for harnesses**
   ```bash
   sigil export <slug> --out ./dist/<slug>
   # then copy per INSTALL.md into ~/.claude/skills/<slug>/ etc.
   ```
8. **Report**
   ```bash
   sigil report <slug> --open
   ```

## Path B — existing skill on disk

```bash
sigil import ~/.claude/skills/<existing> --name <slug>
sigil draft-evals <slug>
# review
sigil lock-evals <slug>
sigil run <slug>
sigil tune <slug>   # if needed
sigil export <slug> --out ./dist/<slug>
```

## Path C — offline / CI

```bash
sigil --mock create "…" --name <slug>
sigil --mock draft-evals <slug>
sigil lock-evals <slug>
sigil --mock run <slug>
# or
sigil dry-run <slug>
```

Mock and dry-run scores are scripted (with-skill floored at 70, baseline capped at 55). Use them to check the CLI. Do not report that lift. A number you can cite comes from `sigil run` without `--mock`.

## Writing a good create description

Include:

- **What** success looks like (artifacts, format)
- **When** to trigger (phrases, contexts) — slightly pushy
- **Never** do (style nits, scope creep, unsafe actions)
- Domain constraints (repo, tools, SLOs) without baking one-off hostnames into the core claim

## Eval quality bar

Good cases:

- Realistic user prompts
- 2–5 **objective** assertions per case
- Mix: happy path + edge + adjacent non-trigger if useful

Bad cases:

- Require live prod tools the chat runner cannot call (unless assertions are procedural)
- Vague “answer is good” only

If live `draft-evals` returns invalid JSON, retry once; fall back to `--mock` draft then edit cases carefully **before** lock.

## Done means

- [ ] Lab exists under `$SIGIL_HOME/labs/<slug>/`
- [ ] Evals locked
- [ ] At least one live `sigil run` (not `--mock` or dry-run) if you report a score
- [ ] Export dir with `SKILL.md` + `SIGIL.json` + `INSTALL.md`
- [ ] User told score, lift, and install path for their harness

## Anti-patterns

- Writing only `SKILL.md` and calling it done
- Tuning by editing skill without re-running `sigil run` / `tune`
- Unlocking by deleting `locked.json` to “fix” cases mid-flight
- Claiming ship without threshold or user override
