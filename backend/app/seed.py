"""Deterministic demo-data seeder.

Run from the backend directory (migrations must already be applied):

    python -m app.seed

Produces exactly: 20 cases (10 return, 5 refund, 5 dispute), 40 tasks and
100 audit logs. The data is fixed — no randomness — and the script is
idempotent (it skips when cases already exist).
"""
from datetime import datetime, timedelta, timezone

from sqlalchemy import func, select
from sqlalchemy.orm import Session

import app.models  # noqa: F401  (register models)
from app.database.session import SessionLocal
from app.models.audit_log import AuditLog
from app.models.case import Case
from app.models.enums import (
    CasePriority,
    CaseStatus,
    CaseType,
    RiskLevel,
    TaskStatus,
)
from app.models.task import Task

_STATUSES = list(CaseStatus)
_PRIORITIES = list(CasePriority)
_RISKS = list(RiskLevel)
_TASK_STATUSES = list(TaskStatus)


def _status(i: int) -> CaseStatus:
    return _STATUSES[i % len(_STATUSES)]


def _priority(i: int) -> CasePriority:
    return _PRIORITIES[i % len(_PRIORITIES)]


def _risk(i: int) -> RiskLevel:
    return _RISKS[i % len(_RISKS)]


def _seed_cases(db: Session, now: datetime) -> list[Case]:
    specs: list[tuple[str, str, CaseType, int]] = []
    for i in range(10):
        specs.append(
            (f"Return request — order R-{1000 + i}", "Miravia" if i % 2 == 0 else "AliExpress", CaseType.RETURN, i)
        )
    for i in range(5):
        specs.append(
            (f"Refund request — order RF-{2000 + i}", "AliExpress" if i % 2 == 0 else "Miravia", CaseType.REFUND, 10 + i)
        )
    for i in range(5):
        specs.append(
            (f"Dispute — transaction D-{3000 + i}", "Odoo" if i % 2 == 0 else "Manual", CaseType.DISPUTE, 15 + i)
        )

    cases: list[Case] = []
    for title, platform, case_type, idx in specs:
        status = _status(idx)
        case = Case(
            case_number=f"TMP-{idx}",
            title=title,
            description=f"Auto-generated demo case #{idx + 1}.",
            platform=platform,
            case_type=case_type,
            risk_level=_risk(idx),
            status=status,
            priority=_priority(idx),
            owner=f"owner{idx % 5 + 1}",
            assigned_agent=(
                f"agent-{idx % 4 + 1}"
                if status not in (CaseStatus.NEW, CaseStatus.CLASSIFIED)
                else None
            ),
            created_by="seed",
            closed_at=now if status == CaseStatus.CLOSED else None,
            created_at=now - timedelta(days=idx),
        )
        db.add(case)
        cases.append(case)

    db.flush()
    for case in cases:
        case.case_number = f"CASE-{now.year}-{case.id:04d}"
    return cases


def _seed_tasks(db: Session, cases: list[Case], now: datetime) -> None:
    tasks: list[Task] = []
    for case in cases:
        for j in range(2):
            idx = len(tasks)
            status = _TASK_STATUSES[idx % len(_TASK_STATUSES)]
            task = Task(
                task_number=f"TMP-TASK-{idx}",
                case_id=case.id,
                title=f"Task {j + 1} for {case.case_number}",
                description=f"Demo task for case {case.case_number}.",
                status=status,
                priority=_priority(idx),
                owner=f"owner{idx % 5 + 1}",
                assigned_to=f"agent-{idx % 4 + 1}",
                completed_at=now if status == TaskStatus.DONE else None,
                created_at=now - timedelta(days=idx % 20),
            )
            db.add(task)
            tasks.append(task)

    db.flush()
    for task in tasks:
        task.task_number = f"TASK-{now.year}-{task.id:04d}"


def _seed_audit(db: Session, cases: list[Case], now: datetime) -> None:
    for c_idx, case in enumerate(cases):
        history: list[tuple[str, dict | None, dict]] = [
            ("CREATE", None, {"status": CaseStatus.NEW.value}),
            ("UPDATE", {"status": CaseStatus.NEW.value}, {"status": CaseStatus.CLASSIFIED.value}),
            ("ASSIGN", {"status": CaseStatus.CLASSIFIED.value}, {"status": CaseStatus.ASSIGNED.value}),
            ("UPDATE", {"status": CaseStatus.ASSIGNED.value}, {"status": CaseStatus.REVIEW.value}),
        ]
        if case.status == CaseStatus.CLOSED:
            history.append(("CLOSE", {"status": CaseStatus.REVIEW.value}, {"status": CaseStatus.CLOSED.value}))
        else:
            history.append(("UPDATE", {"status": CaseStatus.REVIEW.value}, {"status": case.status.value}))

        for k, (action, before, after) in enumerate(history):
            db.add(
                AuditLog(
                    entity_type="case",
                    entity_id=case.id,
                    action=action,
                    before_data=before,
                    after_data=after,
                    performed_by="seed" if action == "CREATE" else f"agent-{c_idx % 4 + 1}",
                    request_id=f"seed-{c_idx}-{k}",
                    timestamp=now - timedelta(minutes=(20 - c_idx) * 30 + k * 5),
                )
            )


def seed() -> None:
    now = datetime.now(timezone.utc)
    with SessionLocal() as db:
        existing = db.scalar(select(func.count()).select_from(Case)) or 0
        if existing > 0:
            print(f"Demo data already present ({existing} cases) — skipping.")
            return

        cases = _seed_cases(db, now)
        _seed_tasks(db, cases, now)
        _seed_audit(db, cases, now)
        db.commit()
        print("Seeded 20 cases, 40 tasks, 100 audit logs.")


if __name__ == "__main__":
    seed()
