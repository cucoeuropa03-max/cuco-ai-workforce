"""Deterministic demo-data seeder.

Run from the backend directory (migrations must already be applied):

    python -m app.seed

Produces: 9 permissions, 4 AI employees, 14 KPI definitions, 20 cases,
40 tasks, 100 audit logs and agent timeline records. Data is fixed — no
randomness — and every section is idempotent.
"""
from datetime import datetime, timedelta, timezone

from sqlalchemy import func, select
from sqlalchemy.orm import Session

import app.models  # noqa: F401  (register models)
from app.database.session import SessionLocal
from app.models.agent_timeline import AgentTimeline
from app.models.approval import Approval
from app.models.audit_log import AuditLog
from app.models.case import Case
from app.models.employee import Employee
from app.models.enums import (
    AgentEventType,
    AgentMode,
    AgentStatus,
    ApprovalEvent,
    ApprovalStatus,
    ApprovalType,
    CasePriority,
    CaseStatus,
    CaseType,
    RiskLevel,
    TaskStatus,
)
from app.models.kpi_definition import KpiDefinition
from app.models.permission import Permission
from app.models.task import Task

_STATUSES = list(CaseStatus)
_PRIORITIES = list(CasePriority)
_RISKS = list(RiskLevel)
_TASK_STATUSES = list(TaskStatus)

_PERMISSIONS = [
    ("CASE_VIEW", "View Cases", "View case details."),
    ("CASE_CREATE", "Create Cases", "Create new cases."),
    ("CASE_ASSIGN", "Assign Cases", "Assign cases to agents."),
    ("TASK_CREATE", "Create Tasks", "Create tasks."),
    ("TASK_ASSIGN", "Assign Tasks", "Assign tasks to agents."),
    ("APPROVAL_CREATE", "Create Approvals", "Create approval requests."),
    ("KNOWLEDGE_VIEW", "View Knowledge", "View the knowledge base."),
    ("KNOWLEDGE_REVIEW", "Review Knowledge", "Review knowledge content."),
    ("AUDIT_VIEW", "View Audit", "View audit logs."),
]

_AGENT_SPECS = [
    {
        "code": "AGT-COO", "name": "AI COO", "department": "Operations", "manager": None,
        "description": "Chief operating officer of the AI workforce.",
        "responsibilities": ["Case Classification", "Case Assignment", "Risk Monitoring", "SLA Monitoring", "Approval Creation", "Knowledge Governance", "Lesson Review", "Operations Dashboard"],
        "restrictions": ["Cannot refund", "Cannot compensate", "Cannot replace products", "Cannot submit disputes"],
        "permissions": ["CASE_VIEW", "CASE_ASSIGN", "TASK_ASSIGN", "APPROVAL_CREATE", "KNOWLEDGE_REVIEW", "KNOWLEDGE_VIEW", "AUDIT_VIEW"],
        "kpis": ["Assigned Cases", "Open Cases", "Overdue Cases", "Approval Backlog", "Knowledge Review Backlog"],
    },
    {
        "code": "AGT-RET", "name": "Return Agent", "department": "Returns", "manager": "AGT-COO",
        "description": "Handles return requests.",
        "responsibilities": ["Return Requests", "Return Eligibility", "Evidence Collection", "Return Tracking", "Warehouse Follow-up"],
        "restrictions": ["Cannot approve refunds", "Cannot close cases", "Cannot issue RMAs"],
        "permissions": ["CASE_VIEW", "CASE_CREATE", "TASK_CREATE", "KNOWLEDGE_VIEW"],
        "kpis": ["Return Cases", "Evidence Collection Rate", "Case Age"],
    },
    {
        "code": "AGT-RFD", "name": "Refund Agent", "department": "Refunds", "manager": "AGT-COO",
        "description": "Handles refund requests.",
        "responsibilities": ["Refund Requests", "Refund Analysis", "Refund Status", "Risk Assessment", "Approval Suggestions"],
        "restrictions": ["Cannot execute refunds", "Cannot modify amounts", "Cannot close cases"],
        "permissions": ["CASE_VIEW", "CASE_CREATE", "TASK_CREATE", "KNOWLEDGE_VIEW"],
        "kpis": ["Refund Cases", "Approval Requests Created", "High Risk Cases"],
    },
    {
        "code": "AGT-DSP", "name": "Dispute Agent", "department": "Disputes", "manager": "AGT-COO",
        "description": "Handles dispute cases.",
        "responsibilities": ["Dispute Cases", "Chargebacks", "Evidence Packages", "Deadline Monitoring", "Platform Risk Analysis"],
        "restrictions": ["Cannot submit disputes", "Cannot admit liability", "Cannot compensate"],
        "permissions": ["CASE_VIEW", "CASE_CREATE", "TASK_CREATE", "KNOWLEDGE_VIEW"],
        "kpis": ["Dispute Cases", "Evidence Packages", "Overdue Disputes"],
    },
]


def _status(i: int) -> CaseStatus:
    return _STATUSES[i % len(_STATUSES)]


def _priority(i: int) -> CasePriority:
    return _PRIORITIES[i % len(_PRIORITIES)]


def _risk(i: int) -> RiskLevel:
    return _RISKS[i % len(_RISKS)]


def _seed_permissions(db: Session) -> None:
    if db.scalar(select(func.count()).select_from(Permission)) > 0:
        return
    for code, name, description in _PERMISSIONS:
        db.add(Permission(permission_code=code, name=name, description=description))
    db.flush()


def _seed_agents(db: Session) -> dict[str, Employee]:
    if db.scalar(select(func.count()).select_from(Employee)) > 0:
        return {}
    perm_by_code = {p.permission_code: p for p in db.scalars(select(Permission))}
    agents: dict[str, Employee] = {}
    for spec in _AGENT_SPECS:
        agent = Employee(
            employee_code=spec["code"],
            name=spec["name"],
            department=spec["department"],
            description=spec["description"],
            status=AgentStatus.ACTIVE,
            mode=AgentMode.HUMAN_CONTROLLED,
            responsibilities=spec["responsibilities"],
            restrictions=spec["restrictions"],
        )
        db.add(agent)
        agent.permissions = [perm_by_code[c] for c in spec["permissions"]]
        agents[spec["code"]] = agent
    db.flush()
    for spec in _AGENT_SPECS:
        if spec["manager"]:
            agents[spec["code"]].manager = agents[spec["manager"]]
    db.flush()
    return agents


def _seed_kpis(db: Session, agents: dict[str, Employee]) -> None:
    if not agents or db.scalar(select(func.count()).select_from(KpiDefinition)) > 0:
        return
    for spec in _AGENT_SPECS:
        agent = agents[spec["code"]]
        for kpi_name in spec["kpis"]:
            db.add(
                KpiDefinition(
                    employee_id=agent.id, name=kpi_name, description=f"KPI: {kpi_name}"
                )
            )


def _seed_agent_timeline(
    db: Session, agents: dict[str, Employee], cases: list[Case], now: datetime
) -> None:
    if not agents or db.scalar(select(func.count()).select_from(AgentTimeline)) > 0:
        return
    for spec in _AGENT_SPECS:
        agent = agents[spec["code"]]
        db.add(AgentTimeline(
            employee_id=agent.id, event_type=AgentEventType.STATUS_CHANGE,
            description="Registered as ACTIVE (HUMAN_CONTROLLED)",
            data={"status": "ACTIVE", "mode": "HUMAN_CONTROLLED"},
            timestamp=now - timedelta(days=30),
        ))
        db.add(AgentTimeline(
            employee_id=agent.id, event_type=AgentEventType.PERMISSION_CHANGE,
            description=f"Granted {len(spec['permissions'])} permissions",
            data={"permissions": spec["permissions"]},
            timestamp=now - timedelta(days=29),
        ))
        if spec["manager"]:
            db.add(AgentTimeline(
                employee_id=agent.id, event_type=AgentEventType.ASSIGNMENT,
                description=f"Reports to {spec['manager']}",
                data={"manager": spec["manager"]},
                timestamp=now - timedelta(days=28),
            ))

    sample_map = {CaseType.RETURN: "AGT-RET", CaseType.REFUND: "AGT-RFD", CaseType.DISPUTE: "AGT-DSP"}
    done: set[str] = set()
    for case in cases:
        code = sample_map.get(case.case_type)
        if code and code not in done:
            done.add(code)
            db.add(AgentTimeline(
                employee_id=agents[code].id,
                event_type=AgentEventType.CASE_ASSIGNMENT,
                description=f"Assigned case {case.case_number}",
                data={"case_id": case.id, "case_number": case.case_number},
                timestamp=now - timedelta(days=case.id % 20),
            ))


def _seed_cases(db: Session, now: datetime) -> list[Case]:
    specs: list[tuple[str, str, CaseType, int]] = []
    for i in range(10):
        specs.append((
            f"Return request — order R-{1000 + i}",
            "Miravia" if i % 2 == 0 else "AliExpress",
            CaseType.RETURN, i,
        ))
    for i in range(5):
        specs.append((
            f"Refund request — order RF-{2000 + i}",
            "AliExpress" if i % 2 == 0 else "Miravia",
            CaseType.REFUND, 10 + i,
        ))
    for i in range(5):
        specs.append((
            f"Dispute — transaction D-{3000 + i}",
            "Odoo" if i % 2 == 0 else "Manual",
            CaseType.DISPUTE, 15 + i,
        ))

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
                _AGENT_BY_CASE_TYPE.get(case_type)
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
                assigned_to=_AGENT_BY_CASE_TYPE.get(case.case_type, "AGT-COO"),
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
            db.add(AuditLog(
                entity_type="case",
                entity_id=case.id,
                action=action,
                before_data=before,
                after_data=after,
                performed_by={
                    "CREATE": "seed",
                    "ASSIGN": "AGT-COO",
                    "CLOSE": "human-reviewer",
                }.get(action, _AGENT_BY_CASE_TYPE.get(case.case_type, "AGT-COO")),
                request_id=f"seed-{c_idx}-{k}",
                timestamp=now - timedelta(minutes=(20 - c_idx) * 30 + k * 5),
            ))


_APPROVAL_STATUSES = [
    ApprovalStatus.PENDING,
    ApprovalStatus.APPROVED,
    ApprovalStatus.REJECTED,
    ApprovalStatus.NEED_INFORMATION,
]


_AGENT_BY_CASE_TYPE = {
    CaseType.RETURN: "AGT-RET",
    CaseType.REFUND: "AGT-RFD",
    CaseType.DISPUTE: "AGT-DSP",
    CaseType.KNOWLEDGE: "AGT-COO",
    CaseType.OTHER: "AGT-COO",
}

_AGENT_BY_APPROVAL_TYPE = {
    ApprovalType.RETURN_APPROVAL: "AGT-RET",
    ApprovalType.REFUND_APPROVAL: "AGT-RFD",
    ApprovalType.DISPUTE_APPROVAL: "AGT-DSP",
    ApprovalType.KNOWLEDGE_APPROVAL: "AGT-COO",
}


def _approval_status(i: int) -> ApprovalStatus:
    return _APPROVAL_STATUSES[i % len(_APPROVAL_STATUSES)]


def _approval_decision(status: ApprovalStatus) -> str | None:
    return None if status == ApprovalStatus.PENDING else status.value


def _seed_approvals(db: Session, now: datetime) -> None:
    if db.scalar(select(func.count()).select_from(Approval)) > 0:
        return
    cases = list(db.scalars(select(Case).order_by(Case.id)))

    specs: list[dict] = []
    for i in range(5):
        specs.append({
            "approval_type": ApprovalType.RETURN_APPROVAL,
            "title": f"Return approval #{i + 1}",
            "amount": None,
            "payload": {
                "platform": "Miravia" if i % 2 == 0 else "AliExpress",
                "order_reference": f"R-{1000 + i}",
                "sku": f"SKU-{i}",
                "reason": "Damaged packaging",
                "evidence": ["photo1.jpg", "photo2.jpg"],
                "ai_recommendation": "Approve return",
            },
        })
    refund_amounts = [15.0, 45.0, 120.0, 350.0, 25.0]
    for i in range(5):
        specs.append({
            "approval_type": ApprovalType.REFUND_APPROVAL,
            "title": f"Refund approval #{i + 1}",
            "amount": refund_amounts[i],
            "payload": {
                "platform": "Miravia",
                "order_reference": f"RF-{2000 + i}",
                "refund_type": "full",
                "refund_amount": refund_amounts[i],
                "currency": "EUR",
                "risk_level": _risk(i + 5).value,
                "ai_recommendation": "Approve refund",
            },
        })
    dispute_reasons = ["Chargeback", "Miravia Dispute", "Legal Threat"]
    for i in range(3):
        specs.append({
            "approval_type": ApprovalType.DISPUTE_APPROVAL,
            "title": f"Dispute approval #{i + 1}",
            "amount": None,
            "payload": {
                "platform": "Miravia",
                "case_reference": f"D-{3000 + i}",
                "deadline": "2026-10-15",
                "evidence_package": ["evidence1.pdf"],
                "risk_level": RiskLevel.L5.value,
                "ai_recommendation": f"Escalate: {dispute_reasons[i]}",
            },
        })
    for i in range(2):
        specs.append({
            "approval_type": ApprovalType.KNOWLEDGE_APPROVAL,
            "title": f"Knowledge approval #{i + 1}",
            "amount": None,
            "payload": {
                "lesson_reference": f"LESSON-{i + 1}",
                "affected_knowledge": "Returns policy",
                "change_summary": "Updated return window to 30 days",
                "risk_level": _risk(i + 13).value,
            },
        })

    approvals: list[Approval] = []
    for idx, spec in enumerate(specs):
        status = _approval_status(idx)
        approval = Approval(
            approval_number=f"TMP-APR-{idx}",
            approval_type=spec["approval_type"],
            title=spec["title"],
            summary=f"Demo approval #{idx + 1}",
            description="Seeded demo approval.",
            case_id=cases[idx % len(cases)].id if cases else None,
            created_by="human-1",
            created_by_agent=_AGENT_BY_APPROVAL_TYPE.get(spec["approval_type"], "AGT-COO"),
            assigned_reviewer="human-reviewer",
            status=status,
            risk_level=RiskLevel.L5 if spec["approval_type"] == ApprovalType.DISPUTE_APPROVAL else _risk(idx),
            priority=_priority(idx),
            amount=spec["amount"],
            currency="EUR",
            decision=_approval_decision(status),
            requested_at=now - timedelta(days=idx),
            approved_at=now - timedelta(days=idx - 1) if status == ApprovalStatus.APPROVED else None,
            rejected_at=now - timedelta(days=idx - 1) if status == ApprovalStatus.REJECTED else None,
            expires_at=now + timedelta(days=3) if status == ApprovalStatus.PENDING else None,
            payload=spec["payload"],
        )
        db.add(approval)
        approvals.append(approval)

    db.flush()
    for approval in approvals:
        approval.approval_number = f"APR-{now.year}-{approval.id:04d}"

    decision_events = {
        ApprovalStatus.APPROVED: ApprovalEvent.APPROVAL_APPROVED.value,
        ApprovalStatus.REJECTED: ApprovalEvent.APPROVAL_REJECTED.value,
        ApprovalStatus.NEED_INFORMATION: ApprovalEvent.APPROVAL_MORE_INFO.value,
    }
    for idx, approval in enumerate(approvals):
        db.add(AuditLog(
            entity_type="approval", entity_id=approval.id,
            action=ApprovalEvent.APPROVAL_CREATED.value,
            before_data=None, after_data={"status": "PENDING"},
            performed_by="human-1", request_id=f"seed-apr-{idx}-0",
            timestamp=approval.requested_at,
        ))
        event = decision_events.get(approval.status)
        if event:
            db.add(AuditLog(
                entity_type="approval", entity_id=approval.id,
                action=event,
                before_data={"status": "PENDING"},
                after_data={"status": approval.status.value},
                performed_by="human-reviewer", request_id=f"seed-apr-{idx}-1",
                timestamp=now - timedelta(days=idx - 1),
            ))


def seed() -> None:
    now = datetime.now(timezone.utc)
    with SessionLocal() as db:
        _seed_permissions(db)
        agents = _seed_agents(db)
        _seed_kpis(db, agents)

        if db.scalar(select(func.count()).select_from(Case)) > 0:
            print("Cases already present — skipping case/task/audit seed.")
            cases = list(db.scalars(select(Case)))
        else:
            cases = _seed_cases(db, now)
            _seed_tasks(db, cases, now)
            _seed_audit(db, cases, now)

        _seed_agent_timeline(db, agents, cases, now)
        _seed_approvals(db, now)
        db.commit()

    print("Seeded permissions, agents, KPIs, cases, tasks, audit logs, timeline and approvals.")


if __name__ == "__main__":
    seed()
