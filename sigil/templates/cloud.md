# Sigil — cloud & harness map

> **Generated/updated by `sigil setup` / package install.**  
> Sigil version: `__SIGIL_VERSION__`  
> Written: `__SIGIL_WRITTEN_AT__`  
> CLI: `__SIGIL_CLI__`

## What this is

Sigil is a **local-first lab** for Agent Skills (`SKILL.md` “sigils”). It does not host your skills in a cloud control plane. Inference uses whatever **OpenAI-compatible** endpoint you configure (OpenAI, Azure, DeepSeek, local vLLM, LM Studio, etc.).

## Env (inference)

| Variable | Purpose | Default |
|----------|---------|---------|
| `SIGIL_API_KEY` | API key (or `OPENAI_API_KEY` / `DEEPSEEK_API_KEY`) | — |
| `SIGIL_BASE_URL` | Chat completions base URL | `https://api.openai.com/v1` |
| `SIGIL_MODEL` | Target model under test | `gpt-4o-mini` |
| `SIGIL_JUDGE_MODEL` | Judge model for assertions | same as target |
| `SIGIL_HOME` | Lab store root | `~/.sigil` |
| `SIGIL_SHIP_THRESHOLD` | Score to ship (0–100) | `90` |
| `SIGIL_MAX_ROUNDS` | Tune loop cap | `10` |

Offline / CI: `sigil --mock …` or `sigil dry-run <name>` (no API).

## Local lab paths

```text
$SIGIL_HOME/labs/<name>/
  SKILL.md          # working sigil
  evals/cases.jsonl # eval contract
  evals/locked.json # lock receipt
  versions/vN.md    # accepted versions
  runs/<id>/        # with_skill / without_skill artifacts
  report.html
```

## Harness install paths (exported packages)

After `sigil export <name> --out ./dist/<name>`, copy the directory:

| Harness | User-global | Project-local |
|---------|-------------|---------------|
| Claude Code | `~/.claude/skills/<name>/` | `.claude/skills/<name>/` |
| Codex | `~/.codex/skills/<name>/` | `.agents/skills/<name>/` |
| Cursor | `~/.cursor/skills/<name>/` | `.cursor/skills/<name>/` |
| opencode | `~/.config/opencode/skills/<name>/` | `.opencode/skills/<name>/` |
| Grok | `~/.grok/skills/<name>/` | `.grok/skills/<name>/` |

Bundled **how-to** skills (installed by `sigil setup --skills`):

| Skill | Purpose |
|-------|---------|
| `sigil` | Use the Sigil CLI (lab lifecycle) |
| `sigil-create-skill` | Create/import/tune a new skill **with** Sigil |

## CLI lifecycle (one screen)

```bash
sigil create "…" --name my-skill    # or: sigil import path/to/SKILL.md
sigil draft-evals my-skill          # generate cases (default 3)
sigil lock-evals my-skill           # freeze contract
sigil run my-skill                  # score with vs without
sigil tune my-skill                 # improve until threshold
sigil export my-skill --out ./dist/my-skill
sigil report my-skill --open
sigil doctor
```

## Parallel queue

```bash
sigil queue add lab-a lab-b lab-c --job run
sigil queue drain --workers 4
# or
sigil batch lab-a lab-b lab-c --workers 4 --job full
```

| Env | Default | Meaning |
|-----|---------|---------|
| `SIGIL_QUEUE_WORKERS` | 4 | Parallel lab jobs |
| `SIGIL_CASE_WORKERS` | 2 | Parallel eval cases inside one lab |

Queue file: `$SIGIL_HOME/queue/jobs.json`.
## Cloud notes

- **No Sigil SaaS** — privacy = local disk under `$SIGIL_HOME`.
- **Cloud** only means remote LLM APIs you already pay for.
- Factory / Crimson Dawn dogfood: treat Sigil itself as any other repo; do not store secrets in this file.

## Health

```bash
sigil doctor
# api_key: yes/no, base_url, model, lab count
```
