"""Rewrite a skill based on failing eval evidence."""

from __future__ import annotations

import re

from skillforge.llm import LLMClient
from skillforge.models import RunScore


IMPROVE_SYSTEM = """You improve Agent Skills (SKILL.md) using evaluation evidence.

Output ONLY the full revised SKILL.md (frontmatter + body). No fences.

Rules:
- Keep the skill's name stable unless it is clearly wrong
- Fix failures shown in the evidence; do not rewrite for style alone
- Add concrete guardrails, output formats, and edge cases that failed
- Prefer the weakest sufficient instructions that would have passed
- Do not add unrelated scope
- Stay under ~250 lines
"""


def improve_skill(
    skill_md: str,
    score: RunScore,
    *,
    client: LLMClient | None = None,
) -> str:
    client = client or LLMClient()
    evidence = _format_evidence(score)
    user = (
        "Rewrite the SKILL.md so the next eval pass scores higher.\n\n"
        f"CURRENT SCORE: {score.with_skill_mean} "
        f"(baseline without skill: {score.without_skill_mean}, lift: {score.lift})\n"
        f"CASES PASSING (>=70): {score.passed_cases}/{score.total_cases}\n\n"
        f"CURRENT SKILL.md:\n```\n{skill_md}\n```\n\n"
        f"EVIDENCE (failures first):\n{evidence}\n\n"
        "Improve the skill.md based on this evidence."
    )
    result = client.chat(
        [
            {"role": "system", "content": IMPROVE_SYSTEM},
            {"role": "user", "content": user},
        ],
        temperature=0.35,
        max_tokens=3500,
    )
    return _strip_fences(result.content)


def _format_evidence(score: RunScore) -> str:
    # Sort cases by with_skill score ascending (worst first)
    cases = sorted(score.case_results, key=lambda c: c.with_skill.score)
    parts: list[str] = []
    for c in cases:
        failed = [r for r in c.with_skill.assertion_results if not r.passed]
        parts.append(f"### {c.case_id} — with_skill={c.with_skill.score}")
        parts.append(f"without_skill={c.without_skill.score}")
        if failed:
            parts.append("failed assertions:")
            for r in failed:
                parts.append(f"  - {r.assertion} ({r.notes})")
        parts.append(f"with_skill output:\n{c.with_skill.output[:800]}")
        parts.append(f"without_skill output:\n{c.without_skill.output[:400]}")
        parts.append("")
    return "\n".join(parts)


def _strip_fences(text: str) -> str:
    t = text.strip()
    if t.startswith("```"):
        t = re.sub(r"^```(?:markdown|md)?\n?", "", t)
        t = re.sub(r"\n?```$", "", t)
    return t.strip() + "\n"
