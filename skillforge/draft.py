"""Draft SKILL.md from a prose description or improve frontmatter."""

from __future__ import annotations

import re

from skillforge.llm import LLMClient
from skillforge.store import slugify


DRAFT_SYSTEM = """You write Agent Skills (SKILL.md files) for AI coding agents.

Output ONLY the SKILL.md content: YAML frontmatter (name, description) then markdown body.
No surrounding code fences.

Rules for a strong skill:
- name: short kebab-case identifier
- description: what it does AND when to trigger (a bit pushy so agents select it)
- body: imperative instructions, clear definition of done, output format, edge cases
- Keep body under ~200 lines; prefer concrete over vague
- No malware, exfil, or deceptive instructions
"""


def draft_skill_md(
    description: str,
    *,
    name: str | None = None,
    client: LLMClient | None = None,
) -> str:
    client = client or LLMClient()
    preferred = slugify(name) if name else None
    user = (
        "Write a complete SKILL.md for this job:\n\n"
        f"{description.strip()}\n\n"
    )
    if preferred:
        user += f"Use name: {preferred}\n"
    user += "Generate a SKILL.md that an agent can follow without further clarification."

    result = client.chat(
        [
            {"role": "system", "content": DRAFT_SYSTEM},
            {"role": "user", "content": user},
        ],
        temperature=0.3,
        max_tokens=3000,
    )
    return _strip_fences(result.content)


def skill_from_import(path_content: str, *, name: str | None = None) -> str:
    content = path_content.strip()
    if not content:
        raise ValueError("empty skill content")
    if name:
        content = _ensure_name(content, slugify(name))
    return content.rstrip() + "\n"


def _strip_fences(text: str) -> str:
    t = text.strip()
    if t.startswith("```"):
        t = re.sub(r"^```(?:markdown|md)?\n?", "", t)
        t = re.sub(r"\n?```$", "", t)
    return t.strip() + "\n"


def _ensure_name(skill_md: str, name: str) -> str:
    text = skill_md.lstrip()
    if text.startswith("---"):
        end = text.find("\n---", 3)
        if end > 0:
            block = text[3:end]
            body = text[end + 4 :]
            lines = block.splitlines()
            replaced = False
            new_lines: list[str] = []
            for line in lines:
                if line.strip().startswith("name:"):
                    new_lines.append(f"name: {name}")
                    replaced = True
                else:
                    new_lines.append(line)
            if not replaced:
                new_lines.insert(0, f"name: {name}")
            return "---\n" + "\n".join(new_lines) + "\n---" + body
    return f"---\nname: {name}\ndescription: Imported skill.\n---\n\n{skill_md}"
