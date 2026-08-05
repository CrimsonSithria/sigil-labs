"""Dataclasses for lab state, evals, scores, and versions."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any


@dataclass
class EvalCase:
    id: str
    prompt: str
    expected: str = ""
    assertions: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> EvalCase:
        return cls(
            id=str(data["id"]),
            prompt=str(data["prompt"]),
            expected=str(data.get("expected") or ""),
            assertions=[str(a) for a in (data.get("assertions") or [])],
        )


@dataclass
class AssertionResult:
    assertion: str
    passed: bool
    notes: str = ""

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> AssertionResult:
        return cls(
            assertion=str(data["assertion"]),
            passed=bool(data["passed"]),
            notes=str(data.get("notes") or ""),
        )


@dataclass
class SideScore:
    """Score for one side of a case (with_skill or without_skill)."""

    output: str
    assertion_results: list[AssertionResult] = field(default_factory=list)
    score: float = 0.0  # 0-100
    model: str = ""
    tokens_in: int = 0
    tokens_out: int = 0

    def to_dict(self) -> dict[str, Any]:
        return {
            "output": self.output,
            "assertion_results": [r.to_dict() for r in self.assertion_results],
            "score": self.score,
            "model": self.model,
            "tokens_in": self.tokens_in,
            "tokens_out": self.tokens_out,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> SideScore:
        return cls(
            output=str(data.get("output") or ""),
            assertion_results=[
                AssertionResult.from_dict(r)
                for r in (data.get("assertion_results") or [])
            ],
            score=float(data.get("score") or 0),
            model=str(data.get("model") or ""),
            tokens_in=int(data.get("tokens_in") or 0),
            tokens_out=int(data.get("tokens_out") or 0),
        )


@dataclass
class CaseResult:
    case_id: str
    with_skill: SideScore
    without_skill: SideScore

    def to_dict(self) -> dict[str, Any]:
        return {
            "case_id": self.case_id,
            "with_skill": self.with_skill.to_dict(),
            "without_skill": self.without_skill.to_dict(),
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> CaseResult:
        return cls(
            case_id=str(data["case_id"]),
            with_skill=SideScore.from_dict(data["with_skill"]),
            without_skill=SideScore.from_dict(data["without_skill"]),
        )


@dataclass
class RunScore:
    run_id: str
    version: int
    with_skill_mean: float
    without_skill_mean: float
    lift: float
    case_results: list[CaseResult] = field(default_factory=list)
    passed_cases: int = 0
    total_cases: int = 0
    ship_ready: bool = False

    def to_dict(self) -> dict[str, Any]:
        return {
            "run_id": self.run_id,
            "version": self.version,
            "with_skill_mean": self.with_skill_mean,
            "without_skill_mean": self.without_skill_mean,
            "lift": self.lift,
            "case_results": [c.to_dict() for c in self.case_results],
            "passed_cases": self.passed_cases,
            "total_cases": self.total_cases,
            "ship_ready": self.ship_ready,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> RunScore:
        return cls(
            run_id=str(data["run_id"]),
            version=int(data.get("version") or 0),
            with_skill_mean=float(data.get("with_skill_mean") or 0),
            without_skill_mean=float(data.get("without_skill_mean") or 0),
            lift=float(data.get("lift") or 0),
            case_results=[
                CaseResult.from_dict(c) for c in (data.get("case_results") or [])
            ],
            passed_cases=int(data.get("passed_cases") or 0),
            total_cases=int(data.get("total_cases") or 0),
            ship_ready=bool(data.get("ship_ready")),
        )


@dataclass
class LabMeta:
    name: str
    description: str = ""
    status: str = "draft"  # draft | evals_drafted | locked | scoring | shipping | shipped
    current_version: int = 0
    best_score: float = 0.0
    best_version: int = 0
    ship_threshold: float = 90.0
    evals_locked: bool = False
    created_at: str = ""
    updated_at: str = ""
    target_model: str = ""
    judge_model: str = ""
    last_run_id: str = ""
    history: list[dict[str, Any]] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> LabMeta:
        return cls(
            name=str(data["name"]),
            description=str(data.get("description") or ""),
            status=str(data.get("status") or "draft"),
            current_version=int(data.get("current_version") or 0),
            best_score=float(data.get("best_score") or 0),
            best_version=int(data.get("best_version") or 0),
            ship_threshold=float(data.get("ship_threshold") or 90.0),
            evals_locked=bool(data.get("evals_locked")),
            created_at=str(data.get("created_at") or ""),
            updated_at=str(data.get("updated_at") or ""),
            target_model=str(data.get("target_model") or ""),
            judge_model=str(data.get("judge_model") or ""),
            last_run_id=str(data.get("last_run_id") or ""),
            history=list(data.get("history") or []),
        )
