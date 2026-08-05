"""Generate INSTALL.md for exported skill packages."""

from __future__ import annotations


def install_md(name: str) -> str:
    """Portable install instructions for common Agent Skills harnesses."""
    return f"""# Install `{name}`

This package is a portable Agent Skills skill (`SKILL.md` + optional resources).
Copy the whole directory (not just the file) into the harness skill path below.

## Claude Code

User-global:

```bash
mkdir -p ~/.claude/skills/{name}
cp -R ./* ~/.claude/skills/{name}/
```

Project-local (repo checkout):

```bash
mkdir -p .claude/skills/{name}
cp -R ./* .claude/skills/{name}/
```

Then restart Claude Code or run `/reload-plugins` if skills were installed via a plugin.

## Codex

User-global:

```bash
mkdir -p ~/.codex/skills/{name}
cp -R ./* ~/.codex/skills/{name}/
```

Project-local:

```bash
mkdir -p .agents/skills/{name}
cp -R ./* .agents/skills/{name}/
```

## Cursor

Project-local (recommended):

```bash
mkdir -p .cursor/skills/{name}
cp -R ./* .cursor/skills/{name}/
```

User-global (if your Cursor build loads from home):

```bash
mkdir -p ~/.cursor/skills/{name}
cp -R ./* ~/.cursor/skills/{name}/
```

## opencode

User-global:

```bash
mkdir -p ~/.config/opencode/skills/{name}
cp -R ./* ~/.config/opencode/skills/{name}/
```

Project-local:

```bash
mkdir -p .opencode/skills/{name}
cp -R ./* .opencode/skills/{name}/
```

## Verify

After install, the skill directory must contain `SKILL.md` with YAML frontmatter
(`name`, `description`). Optional: `scripts/`, `references/`, `assets/`.

`FORGE.json` is a SkillForge export receipt (score/version audit) — keep it or
drop it; harnesses ignore it.
"""
