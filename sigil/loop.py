"""Tune loop: run → improve → accept only if score rises → stop at threshold."""

from __future__ import annotations

import os
from dataclasses import dataclass

from sigil.improve import improve_skill
from sigil.llm import LLMClient
from sigil.models import RunScore
from sigil.runner import run_lab
from sigil.store import LabStore


@dataclass
class TuneResult:
    final_score: RunScore
    rounds: int
    accepted_versions: list[int]
    stopped_reason: str


def tune_lab(
    store: LabStore,
    *,
    client: LLMClient | None = None,
    max_rounds: int | None = None,
    threshold: float | None = None,
    case_workers: int | None = None,
) -> TuneResult:
    client = client or LLMClient()
    meta = store.read_meta()
    store.require_locked()

    if max_rounds is None:
        max_rounds = int(os.environ.get("SIGIL_MAX_ROUNDS") or 10)
    if threshold is None:
        threshold = meta.ship_threshold

    if meta.current_version <= 0:
        # ensure v1 exists
        skill = store.read_skill()
        store.save_version(1, skill)
        meta.current_version = 1
        store.write_meta(meta)

    accepted: list[int] = []
    last_score = run_lab(store, client=client, case_workers=case_workers)
    best = last_score.with_skill_mean
    if last_score.with_skill_mean >= threshold:
        meta = store.read_meta()
        meta.status = "shipped"
        store.write_meta(meta)
        return TuneResult(
            final_score=last_score,
            rounds=0,
            accepted_versions=[meta.current_version],
            stopped_reason=f"already at/above threshold {threshold}",
        )

    rounds = 0
    for _ in range(max_rounds):
        rounds += 1
        current_skill = store.read_skill()
        candidate = improve_skill(current_skill, last_score, client=client)

        # provisional write + score as next version number
        next_ver = store.read_meta().current_version + 1
        store.write_skill(candidate)
        store.save_version(next_ver, candidate)
        meta = store.read_meta()
        meta.current_version = next_ver
        store.write_meta(meta)

        candidate_score = run_lab(
            store, client=client, version=next_ver, case_workers=case_workers
        )

        if candidate_score.with_skill_mean > best:
            # accept
            best = candidate_score.with_skill_mean
            accepted.append(next_ver)
            last_score = candidate_score
            meta = store.read_meta()
            meta.best_score = best
            meta.best_version = next_ver
            if best >= threshold:
                meta.status = "shipped"
                store.write_meta(meta)
                return TuneResult(
                    final_score=candidate_score,
                    rounds=rounds,
                    accepted_versions=accepted,
                    stopped_reason=f"reached ship threshold {threshold}",
                )
            store.write_meta(meta)
        else:
            # reject: revert working skill to previous best
            meta = store.read_meta()
            prev = meta.best_version or (next_ver - 1)
            if prev > 0:
                prev_md = store.read_version(prev)
                store.write_skill(prev_md)
                meta.current_version = prev
                store.write_meta(meta)
            # keep rejected version file for audit but don't advance best
            last_score = candidate_score if not accepted else last_score
            # still update last_score to candidate for evidence? better use best's score
            if meta.best_version:
                # re-load best score from disk if present
                last_score = last_score  # evidence from failed attempt is still useful next round
                # Use candidate_score as improve signal even on reject
                last_score = candidate_score

    meta = store.read_meta()
    meta.status = "scoring"
    store.write_meta(meta)
    # final score should reflect best version
    if meta.best_version:
        final = run_lab(
            store, client=client, version=meta.best_version, case_workers=case_workers
        )
    else:
        final = last_score
    return TuneResult(
        final_score=final,
        rounds=rounds,
        accepted_versions=accepted,
        stopped_reason=f"hit max rounds ({max_rounds}) without reaching {threshold}",
    )
