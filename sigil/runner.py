"""Run locked evals: with_skill vs without_skill."""

from __future__ import annotations

import os
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone

from sigil.judge import grade_output
from sigil.llm import LLMClient
from sigil.models import CaseResult, EvalCase, RunScore
from sigil.store import LabStore


TARGET_SYSTEM_WITH = """You are an AI coding agent. Follow the skill instructions below carefully.
Only use the skill for this turn. Produce the best possible answer for the user prompt.

# Skill
{skill}
"""

TARGET_SYSTEM_WITHOUT = """You are an AI coding agent. Answer the user prompt helpfully and carefully.
You do not have a specialized skill loaded.
"""


def new_run_id() -> str:
    return datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")


def run_lab(
    store: LabStore,
    *,
    client: LLMClient | None = None,
    judge_client: LLMClient | None = None,
    version: int | None = None,
    case_workers: int | None = None,
) -> RunScore:
    client = client or LLMClient()
    judge_client = judge_client or client
    meta = store.read_meta()
    cases = store.require_locked()
    skill_md = (
        store.read_version(version)
        if version is not None and version > 0
        else store.read_skill()
    )
    ver = version if version is not None else meta.current_version
    run_id = new_run_id()
    store.create_run_dir(run_id)

    cfg_model = client.model
    judge_model = os.environ.get("SIGIL_JUDGE_MODEL") or client.model
    if case_workers is None:
        case_workers = max(1, int(os.environ.get("SIGIL_CASE_WORKERS") or 2))
    case_workers = max(1, min(case_workers, len(cases) or 1))

    def _one(case: EvalCase) -> CaseResult:
        with_out = _run_target(client, case, skill_md=skill_md)
        without_out = _run_target(client, case, skill_md=None)

        with_side = grade_output(
            case,
            with_out.content,
            side="with_skill",
            client=judge_client,
            judge_model=judge_model,
        )
        with_side.model = with_out.model
        with_side.tokens_in = with_out.tokens_in
        with_side.tokens_out = with_out.tokens_out

        without_side = grade_output(
            case,
            without_out.content,
            side="without_skill",
            client=judge_client,
            judge_model=judge_model,
        )
        without_side.model = without_out.model
        without_side.tokens_in = without_out.tokens_in
        without_side.tokens_out = without_out.tokens_out

        store.write_case_artifact(
            run_id, "with_skill", case.id, with_side.to_dict()
        )
        store.write_case_artifact(
            run_id, "without_skill", case.id, without_side.to_dict()
        )
        return CaseResult(
            case_id=case.id,
            with_skill=with_side,
            without_skill=without_side,
        )

    case_results: list[CaseResult]
    if case_workers == 1 or len(cases) <= 1:
        case_results = [_one(c) for c in cases]
    else:
        by_id: dict[str, CaseResult] = {}
        with ThreadPoolExecutor(max_workers=case_workers) as pool:
            futs = {pool.submit(_one, c): c.id for c in cases}
            for fut in as_completed(futs):
                result = fut.result()
                by_id[result.case_id] = result
        # stable order matching cases list
        case_results = [by_id[c.id] for c in cases]

    with_mean = _mean([c.with_skill.score for c in case_results])
    without_mean = _mean([c.without_skill.score for c in case_results])
    # case "pass" if with_skill score >= 70
    passed = sum(1 for c in case_results if c.with_skill.score >= 70.0)
    score = RunScore(
        run_id=run_id,
        version=ver,
        with_skill_mean=round(with_mean, 2),
        without_skill_mean=round(without_mean, 2),
        lift=round(with_mean - without_mean, 2),
        case_results=case_results,
        passed_cases=passed,
        total_cases=len(case_results),
        ship_ready=with_mean >= meta.ship_threshold,
    )
    store.write_run_score(run_id, score)
    if ver > 0:
        store.write_version_score(ver, score)

    meta.last_run_id = run_id
    meta.target_model = cfg_model
    meta.judge_model = judge_model
    meta.status = "shipping" if score.ship_ready else "scoring"
    if score.ship_ready:
        meta.status = "shipped"
    # update best if this version is current working and improves
    if score.with_skill_mean > meta.best_score:
        meta.best_score = score.with_skill_mean
        meta.best_version = ver
    meta.history.append(
        {
            "run_id": run_id,
            "version": ver,
            "with_skill_mean": score.with_skill_mean,
            "without_skill_mean": score.without_skill_mean,
            "lift": score.lift,
        }
    )
    store.write_meta(meta)
    return score


def _run_target(client: LLMClient, case: EvalCase, *, skill_md: str | None):
    if skill_md:
        system = TARGET_SYSTEM_WITH.format(skill=skill_md)
    else:
        system = TARGET_SYSTEM_WITHOUT
    return client.chat(
        [
            {"role": "system", "content": system},
            {"role": "user", "content": case.prompt},
        ],
        temperature=0.2,
        max_tokens=2000,
    )


def _mean(values: list[float]) -> float:
    if not values:
        return 0.0
    return sum(values) / len(values)
