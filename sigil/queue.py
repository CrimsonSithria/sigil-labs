"""Small filesystem job queue for parallel Sigil lab work."""

from __future__ import annotations

import json
import os
import threading
import uuid
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable

from sigil.store import home_dir, slugify


def _utc() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def queue_dir() -> Path:
    d = home_dir() / "queue"
    d.mkdir(parents=True, exist_ok=True)
    return d


def jobs_path() -> Path:
    return queue_dir() / "jobs.json"


@dataclass
class Job:
    id: str
    lab: str
    kind: str  # run | tune | full
    status: str = "pending"  # pending | running | done | failed
    priority: int = 0
    mock: bool = False
    max_rounds: int | None = None
    case_workers: int = 1
    created_at: str = ""
    started_at: str = ""
    finished_at: str = ""
    error: str = ""
    result: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> Job:
        return cls(
            id=str(data["id"]),
            lab=slugify(str(data["lab"])),
            kind=str(data.get("kind") or "run"),
            status=str(data.get("status") or "pending"),
            priority=int(data.get("priority") or 0),
            mock=bool(data.get("mock")),
            max_rounds=data.get("max_rounds"),
            case_workers=int(data.get("case_workers") or 1),
            created_at=str(data.get("created_at") or ""),
            started_at=str(data.get("started_at") or ""),
            finished_at=str(data.get("finished_at") or ""),
            error=str(data.get("error") or ""),
            result=dict(data.get("result") or {}),
        )


class JobQueue:
    """JSON job list with a process-local lock (good enough for one machine)."""

    def __init__(self, path: Path | None = None):
        self.path = path or jobs_path()
        self._lock = threading.Lock()
        if not self.path.is_file():
            self._write([])

    def _read(self) -> list[Job]:
        try:
            raw = json.loads(self.path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            raw = []
        if not isinstance(raw, list):
            raw = []
        return [Job.from_dict(x) for x in raw if isinstance(x, dict)]

    def _write(self, jobs: list[Job]) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.path.with_suffix(".tmp")
        tmp.write_text(
            json.dumps([j.to_dict() for j in jobs], indent=2) + "\n",
            encoding="utf-8",
        )
        tmp.replace(self.path)

    def list(self) -> list[Job]:
        with self._lock:
            return self._read()

    def add(
        self,
        lab: str,
        kind: str = "run",
        *,
        priority: int = 0,
        mock: bool = False,
        max_rounds: int | None = None,
        case_workers: int = 1,
    ) -> Job:
        kind = kind if kind in {"run", "tune", "full"} else "run"
        job = Job(
            id=uuid.uuid4().hex[:10],
            lab=slugify(lab),
            kind=kind,
            priority=priority,
            mock=mock,
            max_rounds=max_rounds,
            case_workers=max(1, case_workers),
            created_at=_utc(),
        )
        with self._lock:
            jobs = self._read()
            jobs.append(job)
            self._write(jobs)
        return job

    def add_many(
        self,
        labs: list[str],
        kind: str = "run",
        *,
        priority: int = 0,
        mock: bool = False,
        max_rounds: int | None = None,
        case_workers: int = 1,
    ) -> list[Job]:
        return [
            self.add(
                lab,
                kind,
                priority=priority,
                mock=mock,
                max_rounds=max_rounds,
                case_workers=case_workers,
            )
            for lab in labs
        ]

    def get(self, job_id: str) -> Job | None:
        for j in self.list():
            if j.id == job_id:
                return j
        return None

    def update(self, job: Job) -> None:
        with self._lock:
            jobs = self._read()
            out: list[Job] = []
            found = False
            for j in jobs:
                if j.id == job.id:
                    out.append(job)
                    found = True
                else:
                    out.append(j)
            if not found:
                out.append(job)
            self._write(out)

    def claim_next(self) -> Job | None:
        """Atomically mark highest-priority pending job as running."""
        with self._lock:
            jobs = self._read()
            pending = [j for j in jobs if j.status == "pending"]
            if not pending:
                return None
            pending.sort(key=lambda j: (-j.priority, j.created_at, j.id))
            job = pending[0]
            job.status = "running"
            job.started_at = _utc()
            for i, j in enumerate(jobs):
                if j.id == job.id:
                    jobs[i] = job
                    break
            self._write(jobs)
            return job

    def clear(self, *, status: str | None = None) -> int:
        with self._lock:
            jobs = self._read()
            if status is None:
                n = len(jobs)
                self._write([])
                return n
            keep = [j for j in jobs if j.status != status]
            n = len(jobs) - len(keep)
            self._write(keep)
            return n


def execute_job(job: Job) -> Job:
    """Run one queue job (blocking). Safe to call from a worker thread."""
    from sigil.evals import generate_cases
    from sigil.llm import LLMClient
    from sigil.loop import tune_lab
    from sigil.report import write_report
    from sigil.runner import run_lab
    from sigil.store import LabStore

    client = LLMClient(mock=job.mock)
    store = LabStore(job.lab)
    try:
        if job.kind == "full":
            if not store.exists():
                raise FileNotFoundError(f"lab not found: {job.lab}")
            meta = store.read_meta()
            if not meta.evals_locked:
                cases = generate_cases(store.read_skill(), n=3, client=client)
                store.write_cases(cases)
                store.lock_evals()
            score = run_lab(store, client=client, case_workers=job.case_workers)
            write_report(store, score=score)
            job.result = {
                "with_skill_mean": score.with_skill_mean,
                "without_skill_mean": score.without_skill_mean,
                "lift": score.lift,
                "ship_ready": score.ship_ready,
                "run_id": score.run_id,
            }
        elif job.kind == "tune":
            result = tune_lab(
                store,
                client=client,
                max_rounds=job.max_rounds,
                case_workers=job.case_workers,
            )
            write_report(store, score=result.final_score)
            job.result = {
                "with_skill_mean": result.final_score.with_skill_mean,
                "without_skill_mean": result.final_score.without_skill_mean,
                "lift": result.final_score.lift,
                "ship_ready": result.final_score.ship_ready,
                "rounds": result.rounds,
                "stopped_reason": result.stopped_reason,
            }
        else:  # run
            score = run_lab(store, client=client, case_workers=job.case_workers)
            write_report(store, score=score)
            job.result = {
                "with_skill_mean": score.with_skill_mean,
                "without_skill_mean": score.without_skill_mean,
                "lift": score.lift,
                "ship_ready": score.ship_ready,
                "run_id": score.run_id,
            }
        job.status = "done"
        job.error = ""
    except Exception as e:
        job.status = "failed"
        job.error = str(e)
    job.finished_at = _utc()
    return job


def drain(
    q: JobQueue | None = None,
    *,
    workers: int | None = None,
    on_job: Callable[[Job], None] | None = None,
) -> list[Job]:
    """Process all pending jobs with a thread pool. Returns finished jobs this drain."""
    q = q or JobQueue()
    if workers is None:
        workers = int(os.environ.get("SIGIL_QUEUE_WORKERS") or 4)
    workers = max(1, workers)

    finished: list[Job] = []
    # claim-and-submit loop so we don't over-claim
    with ThreadPoolExecutor(max_workers=workers) as pool:
        futures = {}
        while True:
            # fill pool
            while len(futures) < workers:
                job = q.claim_next()
                if job is None:
                    break
                fut = pool.submit(execute_job, job)
                futures[fut] = job.id
            if not futures:
                break
            # wait for at least one
            done_set, _ = __import__("concurrent.futures").wait(
                futures.keys(),
                return_when=__import__("concurrent.futures").FIRST_COMPLETED,
            )
            for fut in done_set:
                job = fut.result()
                q.update(job)
                finished.append(job)
                if on_job:
                    on_job(job)
                del futures[fut]
    return finished


def default_workers() -> int:
    return max(1, int(os.environ.get("SIGIL_QUEUE_WORKERS") or 4))


def default_case_workers() -> int:
    return max(1, int(os.environ.get("SIGIL_CASE_WORKERS") or 2))
