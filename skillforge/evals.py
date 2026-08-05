"""Generate and manage eval cases for a skill lab."""

from __future__ import annotations

import json
import re

from skillforge.llm import LLMClient
from skillforge.models import EvalCase


EVAL_SYSTEM = """You design evaluation cases for Agent Skills.

Return a JSON object: {"cases": [ ... ]}
Each case has:
- id: short id like case-01
- prompt: realistic user prompt that should exercise the skill
- expected: one-line success description
- assertions: 2-5 checkable strings a judge can grade yes/no against the model output

Rules:
- Cases must be diverse (happy path, edge case, negative/non-trigger adjacent if useful)
- Assertions must be objective and grounded in the skill's job
- Do not change the skill; only write tests for it
- Prefer 3 cases unless told otherwise
"""


def generate_cases(
    skill_md: str,
    *,
    n: int = 3,
    client: LLMClient | None = None,
) -> list[EvalCase]:
    client = client or LLMClient()
    user = (
        f"Create {n} eval cases for this skill.\n\n"
        f"SKILL.md:\n```\n{skill_md}\n```\n\n"
        "Return JSON only with key 'cases'."
    )
    result = client.chat(
        [
            {"role": "system", "content": EVAL_SYSTEM},
            {"role": "user", "content": user},
        ],
        temperature=0.3,
        max_tokens=3000,
        response_json=not client.mock,
    )
    data = _parse_json(result.content)
    raw_cases = data.get("cases") if isinstance(data, dict) else None
    if not isinstance(raw_cases, list) or not raw_cases:
        # mock path may return cases at top level differently
        if isinstance(data, list):
            raw_cases = data
        else:
            raise RuntimeError(f"judge returned no cases: {result.content[:400]}")
    cases: list[EvalCase] = []
    for i, item in enumerate(raw_cases[:n], start=1):
        if not isinstance(item, dict):
            continue
        cid = str(item.get("id") or f"case-{i:02d}")
        prompt = str(item.get("prompt") or "").strip()
        if not prompt:
            continue
        assertions = item.get("assertions") or []
        if isinstance(assertions, str):
            assertions = [assertions]
        cases.append(
            EvalCase(
                id=cid,
                prompt=prompt,
                expected=str(item.get("expected") or ""),
                assertions=[str(a) for a in assertions if str(a).strip()],
            )
        )
    if not cases:
        raise RuntimeError("failed to generate any eval cases")
    return cases


def format_cases(cases: list[EvalCase]) -> str:
    lines: list[str] = []
    for c in cases:
        lines.append(f"## {c.id}")
        lines.append(f"prompt: {c.prompt}")
        if c.expected:
            lines.append(f"expected: {c.expected}")
        if c.assertions:
            lines.append("assertions:")
            for a in c.assertions:
                lines.append(f"  - {a}")
        lines.append("")
    return "\n".join(lines).rstrip() + "\n"


def _parse_json(text: str) -> dict | list:
    t = text.strip()
    if t.startswith("```"):
        t = re.sub(r"^```(?:json)?\n?", "", t)
        t = re.sub(r"\n?```$", "", t)
    try:
        return json.loads(t)
    except json.JSONDecodeError:
        # try to find first object
        start = t.find("{")
        end = t.rfind("}")
        if start >= 0 and end > start:
            return json.loads(t[start : end + 1])
        raise
