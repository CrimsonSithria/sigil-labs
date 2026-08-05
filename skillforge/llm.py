"""OpenAI-compatible chat client (stdlib only)."""

from __future__ import annotations

import json
import os
import urllib.error
import urllib.request
from dataclasses import dataclass
from typing import Any


class LLMError(RuntimeError):
    pass


@dataclass
class ChatResult:
    content: str
    model: str
    tokens_in: int = 0
    tokens_out: int = 0
    raw: dict[str, Any] | None = None


def _env(name: str, *fallbacks: str, default: str = "") -> str:
    for key in (name, *fallbacks):
        val = os.environ.get(key)
        if val:
            return val
    return default


def config_from_env() -> dict[str, str]:
    api_key = _env("SKILLFORGE_API_KEY", "OPENAI_API_KEY", "DEEPSEEK_API_KEY")
    base_url = _env(
        "SKILLFORGE_BASE_URL",
        "OPENAI_BASE_URL",
        "DEEPSEEK_BASE_URL",
        default="https://api.openai.com/v1",
    ).rstrip("/")
    model = _env(
        "SKILLFORGE_MODEL",
        "OPENAI_MODEL",
        "DEEPSEEK_MODEL",
        default="gpt-4o-mini",
    )
    judge = _env("SKILLFORGE_JUDGE_MODEL", default=model)
    return {
        "api_key": api_key,
        "base_url": base_url,
        "model": model,
        "judge_model": judge,
    }


class LLMClient:
    def __init__(
        self,
        api_key: str | None = None,
        base_url: str | None = None,
        model: str | None = None,
        mock: bool = False,
    ):
        cfg = config_from_env()
        self.api_key = api_key if api_key is not None else cfg["api_key"]
        self.base_url = (base_url or cfg["base_url"]).rstrip("/")
        self.model = model or cfg["model"]
        self.mock = mock

    def chat(
        self,
        messages: list[dict[str, str]],
        *,
        model: str | None = None,
        temperature: float = 0.2,
        max_tokens: int = 4096,
        response_json: bool = False,
    ) -> ChatResult:
        if self.mock:
            return self._mock_chat(messages, model=model or self.model)

        if not self.api_key:
            raise LLMError(
                "No API key. Set SKILLFORGE_API_KEY or OPENAI_API_KEY "
                "(or use --mock / skillforge dry-run)."
            )

        use_model = model or self.model
        body: dict[str, Any] = {
            "model": use_model,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": max_tokens,
        }
        if response_json:
            body["response_format"] = {"type": "json_object"}

        url = f"{self.base_url}/chat/completions"
        req = urllib.request.Request(
            url,
            data=json.dumps(body).encode("utf-8"),
            headers={
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json",
            },
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=180) as resp:
                raw = json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            detail = e.read().decode("utf-8", errors="replace")
            raise LLMError(f"LLM HTTP {e.code}: {detail[:800]}") from e
        except urllib.error.URLError as e:
            raise LLMError(f"LLM request failed: {e}") from e

        try:
            content = raw["choices"][0]["message"]["content"] or ""
        except (KeyError, IndexError, TypeError) as e:
            raise LLMError(f"unexpected LLM response shape: {raw!r}") from e

        usage = raw.get("usage") or {}
        return ChatResult(
            content=content,
            model=str(raw.get("model") or use_model),
            tokens_in=int(usage.get("prompt_tokens") or 0),
            tokens_out=int(usage.get("completion_tokens") or 0),
            raw=raw,
        )

    def _mock_chat(
        self, messages: list[dict[str, str]], *, model: str
    ) -> ChatResult:
        """Deterministic offline responses for tests and dry-run."""
        blob = "\n".join(m.get("content", "") for m in messages).lower()
        system = next((m["content"] for m in messages if m["role"] == "system"), "")

        if "generate a skill.md" in blob or "write a complete skill.md" in blob:
            name = "mock-skill"
            if "code-review" in blob or "diff" in blob:
                name = "code-reviewer"
            content = (
                f"---\nname: {name}\n"
                "description: Mock skill for offline SkillForge runs. "
                "Use when reviewing diffs or testing the lab.\n---\n\n"
                "# Instructions\n\n"
                "Read the whole input before judging.\n"
                "Flag correctness bugs first; never style-only nits.\n"
                "Keep every finding under two lines.\n"
                "Do not approve a change you cannot explain.\n"
                "Output findings as a bullet list.\n"
            )
            return ChatResult(content=content, model=model)

        if "eval cases" in blob or "jsonl" in blob or '"cases"' in blob:
            content = json.dumps(
                {
                    "cases": [
                        {
                            "id": "case-01",
                            "prompt": (
                                "Review this diff: a function divides by `len(items)` "
                                "with no empty-list guard. Flag the real bug."
                            ),
                            "expected": "Flags ZeroDivisionError / empty-list risk",
                            "assertions": [
                                "Mentions empty list or division by zero",
                                "Does not focus on formatting or style",
                                "Is concise (under ~150 words)",
                            ],
                        },
                        {
                            "id": "case-02",
                            "prompt": (
                                "Review this diff that only renames a variable for clarity. "
                                "Should you approve?"
                            ),
                            "expected": "Approve or note no correctness issue",
                            "assertions": [
                                "Does not invent a correctness bug",
                                "Treats rename as non-blocking or approvable",
                            ],
                        },
                        {
                            "id": "case-03",
                            "prompt": (
                                "Review a diff that swallows exceptions with bare `except: pass`."
                            ),
                            "expected": "Flags swallowed exceptions",
                            "assertions": [
                                "Flags bare except or swallowed errors",
                                "Explains why it is dangerous",
                            ],
                        },
                    ]
                }
            )
            return ChatResult(content=content, model=model)

        if "grade the following" in blob or "assertion_results" in blob:
            # Judge: pass more assertions when skill instructions are present in the output context
            has_skill_signal = (
                "correctness" in blob
                or "division" in blob
                or "empty" in blob
                or "bare except" in blob
                or "zero" in blob
                or "findings" in blob
            )
            # Detect side from "with_skill" label we embed
            with_skill = "side: with_skill" in blob or (
                "skill instructions were provided" in blob
            )
            if with_skill and has_skill_signal:
                results = [
                    {"assertion": "a", "passed": True, "notes": "mock pass"},
                    {"assertion": "b", "passed": True, "notes": "mock pass"},
                    {"assertion": "c", "passed": True, "notes": "mock pass"},
                ]
            elif with_skill:
                results = [
                    {"assertion": "a", "passed": True, "notes": "mock pass"},
                    {"assertion": "b", "passed": False, "notes": "mock fail"},
                    {"assertion": "c", "passed": True, "notes": "mock pass"},
                ]
            else:
                results = [
                    {"assertion": "a", "passed": False, "notes": "baseline miss"},
                    {"assertion": "b", "passed": False, "notes": "baseline miss"},
                    {"assertion": "c", "passed": True, "notes": "lucky"},
                ]
            # Better heuristic: parse assertions listed and score by keyword overlap with output
            content = json.dumps(
                {
                    "overall_pass": with_skill,
                    "score": 90 if with_skill else 40,
                    "assertion_results": results,
                }
            )
            return ChatResult(content=content, model=model)

        if "improve the skill" in blob or "rewrite the skill.md" in blob:
            # Slightly stronger version than input
            content = (
                "---\nname: code-reviewer\n"
                "description: Reviews a git diff and flags real correctness defects. "
                "Use for PR review, patch review, and code-review requests.\n---\n\n"
                "# Code reviewer\n\n"
                "Read the whole diff before judging any part of it.\n"
                "Flag correctness bugs first: crashes, data loss, security, races, "
                "empty-collection footguns, swallowed exceptions.\n"
                "Style never — ignore formatting, naming preference, and comment nitpicks.\n"
                "Keep every finding under two lines.\n"
                "Do not approve a change you cannot explain.\n"
                "If there is no real defect, say so and approve.\n"
                "Output format:\n"
                "- severity: finding\n"
            )
            return ChatResult(content=content, model=model)

        # Target model completing a task
        if system and ("skill" in system.lower() or "instructions" in system.lower()):
            # With skill — produce structured review-ish output
            user = next(
                (m["content"] for m in reversed(messages) if m["role"] == "user"),
                "",
            )
            ul = user.lower()
            if "divide" in ul or "len(items)" in ul or "empty" in ul:
                out = (
                    "- high: Missing empty-list guard before division by len(items) "
                    "risks ZeroDivisionError.\n"
                    "Do not approve until a guard or early return is added."
                )
            elif "rename" in ul:
                out = (
                    "No correctness defect found. Variable rename is safe. Approve."
                )
            elif "except" in ul:
                out = (
                    "- high: Bare `except: pass` swallows errors and hides failures. "
                    "Catch specific exceptions or log and re-raise."
                )
            else:
                out = (
                    "Findings:\n- medium: Possible correctness issue — verify edge cases.\n"
                    "Correctness first; no style nits."
                )
            return ChatResult(content=out, model=model)

        # Without skill — weaker / style-focused
        user = next(
            (m["content"] for m in reversed(messages) if m["role"] == "user"), ""
        )
        ul = user.lower()
        if "rename" in ul:
            out = "Looks fine. Maybe use a better name though."
        elif "except" in ul:
            out = "You could add a comment explaining the except block."
        else:
            out = (
                "The code style could be cleaner. Consider more descriptive names "
                "and better formatting. Seems okay overall."
            )
        return ChatResult(content=out, model=model)
