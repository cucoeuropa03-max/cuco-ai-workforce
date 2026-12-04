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
from app.models.agent_learning_profile import AgentLearningProfile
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
    DetectedProblemType,
    HumanAction,
    KnowledgeGapType,
    LessonStatus,
    ProposedChangeType,
    RiskLevel,
    RootCauseCategory,
    TaskStatus,
)
from app.models.kpi_definition import KpiDefinition
from app.models.lesson_candidate import LessonCandidate
from app.models.permission import Permission
from app.models.positive_example import PositiveExample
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
    ("LESSON_VIEW", "View Lessons", "View lesson candidates."),
    ("LESSON_CREATE", "Create Lessons", "Create lesson candidates for own cases."),
    ("LESSON_TRIAGE", "Triage Lessons", "Classify and triage lesson candidates."),
    ("LESSON_REVIEW", "Review Lessons", "Review lesson candidates."),
    ("LESSON_MARK_DUPLICATE", "Mark Duplicate Lessons", "Mark lessons as duplicates."),
    ("KNOWLEDGE_CHANGE_PROPOSE", "Propose Knowledge Change", "Create knowledge change proposals."),
    ("KNOWLEDGE_CHANGE_REVIEW", "Review Knowledge Change", "Review knowledge change proposals."),
    ("LEARNING_METRICS_VIEW", "View Learning Metrics", "View learning metrics."),
    ("AGENT_LEARNING_PROFILE_VIEW", "View Agent Learning Profile", "View agent learning profiles."),
    ("KNOWLEDGE_EFFECTIVENESS_VIEW", "View Knowledge Effectiveness", "View knowledge effectiveness evaluations."),
]

_AGENT_SPECS = [
    {
        "code": "AGT-COO", "name": "AI COO", "department": "Operations", "manager": None,
        "description": "Chief operating officer of the AI workforce.",
        "responsibilities": ["Case Classification", "Case Assignment", "Risk Monitoring", "SLA Monitoring", "Approval Creation", "Knowledge Governance", "Lesson Review", "Operations Dashboard"],
        "restrictions": ["Cannot refund", "Cannot compensate", "Cannot replace products", "Cannot submit disputes"],
        "permissions": ["CASE_VIEW", "CASE_ASSIGN", "TASK_ASSIGN", "APPROVAL_CREATE", "KNOWLEDGE_REVIEW", "KNOWLEDGE_VIEW", "AUDIT_VIEW",
                        "LESSON_VIEW", "LESSON_CREATE", "LESSON_TRIAGE", "LESSON_MARK_DUPLICATE",
                        "KNOWLEDGE_CHANGE_PROPOSE", "LEARNING_METRICS_VIEW", "AGENT_LEARNING_PROFILE_VIEW", "KNOWLEDGE_EFFECTIVENESS_VIEW"],
        "kpis": ["Assigned Cases", "Open Cases", "Overdue Cases", "Approval Backlog", "Knowledge Review Backlog"],
    },
    {
        "code": "AGT-RET", "name": "Return Agent", "department": "Returns", "manager": "AGT-COO",
        "description": "Handles return requests.",
        "responsibilities": ["Return Requests", "Return Eligibility", "Evidence Collection", "Return Tracking", "Warehouse Follow-up"],
        "restrictions": ["Cannot approve refunds", "Cannot close cases", "Cannot issue RMAs"],
        "permissions": ["CASE_VIEW", "CASE_CREATE", "TASK_CREATE", "KNOWLEDGE_VIEW", "LESSON_VIEW", "LESSON_CREATE"],
        "kpis": ["Return Cases", "Evidence Collection Rate", "Case Age"],
    },
    {
        "code": "AGT-RFD", "name": "Refund Agent", "department": "Refunds", "manager": "AGT-COO",
        "description": "Handles refund requests.",
        "responsibilities": ["Refund Requests", "Refund Analysis", "Refund Status", "Risk Assessment", "Approval Suggestions"],
        "restrictions": ["Cannot execute refunds", "Cannot modify amounts", "Cannot close cases"],
        "permissions": ["CASE_VIEW", "CASE_CREATE", "TASK_CREATE", "KNOWLEDGE_VIEW", "LESSON_VIEW", "LESSON_CREATE"],
        "kpis": ["Refund Cases", "Approval Requests Created", "High Risk Cases"],
    },
    {
        "code": "AGT-DSP", "name": "Dispute Agent", "department": "Disputes", "manager": "AGT-COO",
        "description": "Handles dispute cases.",
        "responsibilities": ["Dispute Cases", "Chargebacks", "Evidence Packages", "Deadline Monitoring", "Platform Risk Analysis"],
        "restrictions": ["Cannot submit disputes", "Cannot admit liability", "Cannot compensate"],
        "permissions": ["CASE_VIEW", "CASE_CREATE", "TASK_CREATE", "KNOWLEDGE_VIEW", "LESSON_VIEW", "LESSON_CREATE"],
        "kpis": ["Dispute Cases", "Evidence Packages", "Overdue Disputes"],
    },
    {
        "code": "AGT-CS", "name": "Customer Service Agent", "department": "Customer Service", "manager": "AGT-COO",
        "description": "Replies to customer messages across e-commerce platforms (pre-sale, order, logistics, after-sales). Human-in-the-loop: drafts replies, never sends or executes without approval.",
        "responsibilities": ["Customer Messaging", "Order Status Lookup", "Logistics Tracking", "Evidence Collection", "Reply Drafting", "Escalation"],
        "restrictions": ["Cannot send messages without human approval", "Cannot approve refunds, compensation or reships", "Cannot modify or cancel orders", "Cannot fabricate information", "Cannot decide tax, legal, payment or fraud issues"],
        "permissions": ["CASE_VIEW", "CASE_CREATE", "TASK_CREATE", "KNOWLEDGE_VIEW", "LESSON_VIEW", "LESSON_CREATE"],
        "kpis": ["First Response Time", "Customer Messages", "Escalation Rate", "Approval Adherence"],
    },
]


def _status(i: int) -> CaseStatus:
    return _STATUSES[i % len(_STATUSES)]


def _priority(i: int) -> CasePriority:
    return _PRIORITIES[i % len(_PRIORITIES)]


def _risk(i: int) -> RiskLevel:
    return _RISKS[i % len(_RISKS)]


def _seed_permissions(db: Session) -> None:
    # Idempotent: add any permission that is missing, keep existing ones intact.
    existing = {p.permission_code for p in db.scalars(select(Permission))}
    for code, name, description in _PERMISSIONS:
        if code in existing:
            continue
        db.add(Permission(permission_code=code, name=name, description=description))
    db.flush()


def _seed_agents(db: Session) -> dict[str, Employee]:
    # Idempotent: create any agent that is missing, keep existing ones intact.
    perm_by_code = {p.permission_code: p for p in db.scalars(select(Permission))}
    agents: dict[str, Employee] = {
        e.employee_code: e for e in db.scalars(select(Employee))
    }
    for spec in _AGENT_SPECS:
        if spec["code"] in agents:
            continue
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
    if not agents:
        return
    for spec in _AGENT_SPECS:
        agent = agents[spec["code"]]
        existing = {
            k.name for k in db.scalars(select(KpiDefinition).where(KpiDefinition.employee_id == agent.id))
        }
        for kpi_name in spec["kpis"]:
            if kpi_name in existing:
                continue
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


def _seed_learning(db: Session, now: datetime) -> None:
    if db.scalar(select(func.count()).select_from(LessonCandidate)) > 0:
        return
    cases = list(db.scalars(select(Case).order_by(Case.id)))
    agents = {e.employee_code: e for e in db.scalars(select(Employee))}
    demo = "DEMO — NOT PRODUCTION DATA"

    lesson_specs = [
        ("RETURN", "AGT-RET", HumanAction.APPROVED_WITH_EDIT, DetectedProblemType.WRONG_RISK_LEVEL, RootCauseCategory.RISK_RULE_GAP, KnowledgeGapType.MISSING_RISK_RULE, ProposedChangeType.ADD_RISK_RULE, RiskLevel.L2, LessonStatus.PROPOSED),
        ("RETURN", "AGT-RET", HumanAction.REJECTED, DetectedProblemType.WRONG_RECOMMENDATION, RootCauseCategory.SOP_AMBIGUITY, KnowledgeGapType.UNCLEAR_DOCUMENTATION, ProposedChangeType.UPDATE_EXISTING_SOP, RiskLevel.L1, LessonStatus.TRIAGED),
        ("REFUND", "AGT-RFD", HumanAction.APPROVED_WITH_EDIT, DetectedProblemType.MISSING_KNOWLEDGE, RootCauseCategory.KNOWLEDGE_NOT_FOUND, KnowledgeGapType.NO_DOCUMENTATION, ProposedChangeType.CREATE_NEW_SOP, RiskLevel.L1, LessonStatus.UNDER_REVIEW),
        ("REFUND", "AGT-RFD", HumanAction.ESCALATED, DetectedProblemType.MISSED_ESCALATION, RootCauseCategory.RISK_RULE_GAP, KnowledgeGapType.MISSING_RISK_RULE, ProposedChangeType.ADD_RISK_RULE, RiskLevel.L4, LessonStatus.PROPOSED),
        ("DISPUTE", "AGT-DSP", HumanAction.APPROVED_WITH_EDIT, DetectedProblemType.PLATFORM_RULE_CONFUSION, RootCauseCategory.PLATFORM_RULE_GAP, KnowledgeGapType.MISSING_PLATFORM_RULE, ProposedChangeType.UPDATE_PLATFORM_RULE, RiskLevel.L3, LessonStatus.NEED_INFORMATION),
        ("DISPUTE", "AGT-DSP", HumanAction.REJECTED, DetectedProblemType.INSUFFICIENT_EVIDENCE_REQUEST, RootCauseCategory.EVIDENCE_TEMPLATE_GAP, KnowledgeGapType.MISSING_EVIDENCE_RULE, ProposedChangeType.ADD_EVIDENCE_REQUIREMENT, RiskLevel.L2, LessonStatus.APPROVED_FOR_KNOWLEDGE_PROPOSAL),
    ]
    for idx, (ct, code, action, problem, root, gap, change, risk, status) in enumerate(lesson_specs):
        case = next((c for c in cases if c.case_type.value == ct), cases[0])
        agent = agents.get(code)
        lesson = LessonCandidate(
            lesson_number=f"TMP-LSN-{idx}",
            source_case_id=case.id,
            agent_id=agent.id if agent else None,
            platform=case.platform,
            case_type=case.case_type,
            title=f"{demo}: {problem.value.replace('_', ' ').title()}",
            summary="Seeded demo lesson.",
            original_ai_output="AI recommendation",
            human_final_output="Human final decision",
            human_action=action,
            human_feedback="Demo human feedback",
            difference_summary="AI output differed from the human decision.",
            detected_problem_type=problem,
            root_cause_category=root,
            knowledge_gap_type=gap,
            proposed_change_type=change,
            proposed_change_summary="Demo proposed change.",
            target_knowledge_scope="CUCO-LESSONS",
            risk_level=risk,
            confidence=0.8,
            status=status,
            review_owner=code if status == LessonStatus.UNDER_REVIEW else None,
        )
        db.add(lesson)
    db.flush()
    for lesson in db.scalars(select(LessonCandidate).order_by(LessonCandidate.id)):
        lesson.lesson_number = f"LSN-{now.year}-{lesson.id:04d}"

    for idx, case in enumerate(cases[:2]):
        db.add(PositiveExample(
            case_id=case.id, agent_id=None, platform=case.platform, case_type=case.case_type,
            risk_level=case.risk_level, approval_result="APPROVED_UNCHANGED",
            final_case_result=case.status.value,
        ))

    for agent in agents.values():
        db.add(AgentLearningProfile(agent_id=agent.id))
    db.flush()


def _seed_llm(db: Session, now: datetime) -> None:
    """Phase 8: mock model discovery, agent model policies, prompt templates."""
    from app.integrations.llm.model_discovery import ModelDiscoveryService
    from app.models.agent_model_policy import AgentModelPolicy
    from app.models.enums import LLMProviderCode, LLMReasoningMode, PromptTemplateStatus
    from app.models.llm_model_configuration import LLMModelConfiguration
    from app.models.prompt_template import PromptTemplate

    agents = {e.employee_code: e for e in db.scalars(select(Employee))}

    # 1. Discover mock models into the registry.
    if db.scalar(select(func.count()).select_from(LLMModelConfiguration)) == 0:
        ModelDiscoveryService().discover(db, LLMProviderCode.MOCK)

    # 2. Agent model policies — no hardcoded real model names; mock tiers only.
    if db.scalar(select(func.count()).select_from(AgentModelPolicy)) == 0:
        _AGENT_TASKS = {
            "AGT-COO": ["OPERATIONAL_SUMMARY", "CASE_CLASSIFICATION", "CASE_ROUTING",
                        "RISK_REVIEW", "KNOWLEDGE_CONFLICT_ANALYSIS", "LESSON_TRIAGE"],
            "AGT-RET": ["RETURN_CLASSIFICATION", "RETURN_EVIDENCE_ANALYSIS",
                        "RETURN_RECOMMENDATION", "RETURN_REPLY_DRAFT"],
            "AGT-RFD": ["REFUND_CLASSIFICATION", "REFUND_RISK_ANALYSIS",
                        "REFUND_RECOMMENDATION", "REFUND_REPLY_DRAFT"],
            "AGT-DSP": ["DISPUTE_CLASSIFICATION", "EVIDENCE_GAP_ANALYSIS",
                        "EVIDENCE_PACKAGE_DRAFT", "DEADLINE_RISK_SUMMARY",
                        "DISPUTE_RESPONSE_DRAFT"],
        }
        _ADVANCED = {
            "RISK_REVIEW", "KNOWLEDGE_CONFLICT_ANALYSIS", "RETURN_EVIDENCE_ANALYSIS",
            "RETURN_RECOMMENDATION", "REFUND_RISK_ANALYSIS", "REFUND_RECOMMENDATION",
            "EVIDENCE_GAP_ANALYSIS", "EVIDENCE_PACKAGE_DRAFT", "DEADLINE_RISK_SUMMARY",
            "DISPUTE_RESPONSE_DRAFT",
        }
        for code, tasks in _AGENT_TASKS.items():
            agent = agents.get(code)
            for task in tasks:
                model = "mock-advanced" if task in _ADVANCED else "mock-fast"
                db.add(AgentModelPolicy(
                    agent_id=agent.id if agent else None,
                    task_type=task,
                    primary_provider="mock",
                    primary_model_id=model,
                    fallback_provider="mock",
                    fallback_model_id="mock-balanced",
                    required_capabilities=["STRUCTURED_OUTPUT"],
                    max_output_tokens=1024,
                    temperature=0.0,
                    reasoning_mode=LLMReasoningMode.STANDARD,
                    structured_output_required=True,
                    knowledge_required=True,
                    human_review_required=True,
                    enabled=True,
                ))

    # 3. Prompt templates — DEMO APPROVED.
    if db.scalar(select(func.count()).select_from(PromptTemplate)) == 0:
        _TEMPLATES = [
            ("AI_COO_CASE_CLASSIFICATION", "CASE_CLASSIFICATION"),
            ("AI_COO_CASE_ROUTING", "CASE_ROUTING"),
            ("AI_COO_OPERATIONAL_SUMMARY", "OPERATIONAL_SUMMARY"),
            ("RETURN_CASE_ANALYSIS", "RETURN_CLASSIFICATION"),
            ("RETURN_EVIDENCE_REQUIREMENTS", "RETURN_EVIDENCE_ANALYSIS"),
            ("RETURN_RECOMMENDATION", "RETURN_RECOMMENDATION"),
            ("RETURN_REPLY_DRAFT", "RETURN_REPLY_DRAFT"),
            ("REFUND_CASE_ANALYSIS", "REFUND_CLASSIFICATION"),
            ("REFUND_RISK_ANALYSIS", "REFUND_RISK_ANALYSIS"),
            ("REFUND_RECOMMENDATION", "REFUND_RECOMMENDATION"),
            ("REFUND_REPLY_DRAFT", "REFUND_REPLY_DRAFT"),
            ("DISPUTE_CASE_ANALYSIS", "DISPUTE_CLASSIFICATION"),
            ("DISPUTE_EVIDENCE_GAP", "EVIDENCE_GAP_ANALYSIS"),
            ("DISPUTE_EVIDENCE_PACKAGE", "EVIDENCE_PACKAGE_DRAFT"),
            ("DISPUTE_RESPONSE_DRAFT", "DISPUTE_RESPONSE_DRAFT"),
            ("LESSON_TRIAGE", "LESSON_TRIAGE"),
            ("KNOWLEDGE_CONFLICT_ANALYSIS", "KNOWLEDGE_CONFLICT_ANALYSIS"),
        ]
        for code, task_type in _TEMPLATES:
            db.add(PromptTemplate(
                template_code=code,
                name=code.replace("_", " ").title(),
                description="DEMO APPROVED template — not production AI output.",
                task_type=task_type,
                language="es",
                template_version="1",
                status=PromptTemplateStatus.APPROVED,
                system_template=(
                    "You are a governed AI agent for CUCO EUROPA S.L. "
                    f"Task type: {task_type}. Analyze, classify, summarize and "
                    "draft only — never decide or execute. Return only the required JSON schema."
                ),
                output_schema=None,
                is_demo=True,
                created_by="admin",
                approved_by="admin",
                effective_at=now,
            ))


def _seed_human_hub(db: Session, now: datetime) -> None:
    """Phase 9: mock human users, channel identities and channel configs."""
    from app.models.channel_configuration import ChannelConfiguration
    from app.models.enums import HumanChannelCode, HumanRole
    from app.models.human_channel_identity import HumanChannelIdentity
    from app.models.human_user import HumanUser

    if db.scalar(select(func.count()).select_from(HumanUser)) == 0:
        specs = [
            ("HUM-APPROVER", "Approver", "approver@cuco.local", "+34600000001", HumanRole.APPROVER),
            ("HUM-REVIEWER", "Reviewer", "reviewer@cuco.local", "+34600000002", HumanRole.REVIEWER),
            ("HUM-MANAGER", "Manager", "manager@cuco.local", "+34600000003", HumanRole.MANAGER),
        ]
        for code, name, email, phone, role in specs:
            user = HumanUser(
                user_code=code, name=name, email=email, phone=phone, role=role,
                status="ACTIVE", timezone="Europe/Madrid",
                approval_rights={"approval_types": ["RETURN_APPROVAL", "REFUND_APPROVAL", "DISPUTE_APPROVAL", "KNOWLEDGE_APPROVAL"]},
                notification_preferences={"channels": ["internal", "email", "whatsapp", "teams", "dingtalk"]},
            )
            db.add(user)
            db.flush()
            db.add(HumanChannelIdentity(human_user_id=user.id, channel_code=HumanChannelCode.INTERNAL, external_identity=code, is_primary=True, enabled=True))
            db.add(HumanChannelIdentity(human_user_id=user.id, channel_code=HumanChannelCode.EMAIL, external_identity=email, is_primary=False, enabled=True))
            db.add(HumanChannelIdentity(human_user_id=user.id, channel_code=HumanChannelCode.WHATSAPP, external_identity=phone, is_primary=False, enabled=True))
            db.add(HumanChannelIdentity(human_user_id=user.id, channel_code=HumanChannelCode.DINGTALK, external_identity=f"dingtalk-{code.lower()}", is_primary=False, enabled=True))
            db.add(HumanChannelIdentity(human_user_id=user.id, channel_code=HumanChannelCode.TEAMS, external_identity=f"teams-{code.lower()}", is_primary=False, enabled=True))

    if db.scalar(select(func.count()).select_from(ChannelConfiguration)) == 0:
        for ch in HumanChannelCode:
            db.add(ChannelConfiguration(channel_code=ch, mode="MOCK", enabled=True, status="ACTIVE"))


def _seed_execution(db: Session) -> None:
    """Phase 10: load execution action registry + domain whitelist from YAML."""
    from app.models.browser_domain_policy import BrowserDomainPolicy
    from app.models.enums import (
        ExecutionChannel, ExecutionDomain, ExecutionMaturityLevel, OperationType, RiskLevel,
    )
    from app.models.execution_action_definition import ExecutionActionDefinition
    from app.services.execution_config import actions_config, allowed_domains

    if db.scalar(select(func.count()).select_from(ExecutionActionDefinition)) == 0:
        for spec in actions_config():
            db.add(ExecutionActionDefinition(
                action_code=spec["action_code"],
                display_name=spec.get("display_name", spec["action_code"]),
                domain=ExecutionDomain(spec.get("domain", "GENERAL")),
                channel=ExecutionChannel(spec.get("channel", "BROWSER")),
                operation_type=OperationType(spec.get("operation_type", "READ")),
                risk_level=RiskLevel(spec.get("risk_level", "L1")),
                minimum_maturity_level=ExecutionMaturityLevel(
                    spec.get("minimum_maturity_level", "LEVEL_1_OBSERVE")),
                approval_required=spec.get("approval_required", False),
                approval_type=spec.get("approval_type"),
                final_human_confirmation=spec.get("final_human_confirmation", False),
                dry_run_required=spec.get("dry_run_required", False),
                snapshot_required=spec.get("snapshot_required", False),
                verification_required=spec.get("verification_required", False),
                reversible=spec.get("reversible", True),
                compensating_action_code=spec.get("compensating_action_code"),
                allowed_execution_modes=spec.get("allowed_execution_modes", ["MOCK"]),
                allowed_agents=spec.get("allowed_agents"),
                enabled=True,
            ))

    if db.scalar(select(func.count()).select_from(BrowserDomainPolicy)) == 0:
        for domain in allowed_domains():
            db.add(BrowserDomainPolicy(domain=domain, allowed=True, category="TEST"))


def _seed_marketplace(db: Session) -> None:
    """Phase 11: load marketplace profiles + skills from YAML."""
    from app.models.enums import MarketplacePlatform, MarketplaceSkillDomain
    from app.models.marketplace_profile import MarketplaceProfile
    from app.models.marketplace_skill import MarketplaceSkill
    from app.services.marketplace_service import _marketplace_config

    cfg = _marketplace_config()
    if db.scalar(select(func.count()).select_from(MarketplaceProfile)) == 0:
        for spec in cfg.get("profiles", []):
            db.add(MarketplaceProfile(
                platform=MarketplacePlatform(spec["platform"]),
                profile_code=spec["profile_code"],
                allowed_actions=spec.get("allowed_actions"),
                allowed_domains=spec.get("allowed_domains"),
                status=spec.get("status", "ACTIVE"),
            ))
    if db.scalar(select(func.count()).select_from(MarketplaceSkill)) == 0:
        for spec in cfg.get("skills", []):
            db.add(MarketplaceSkill(
                skill_code=spec["skill_code"],
                platform=MarketplacePlatform(spec["platform"]),
                domain=MarketplaceSkillDomain(spec.get("domain", "ORDER")),
                action_code=spec["action_code"],
                description=spec.get("description"),
                enabled=True,
            ))

    # Phase 11b: selector registry.
    from app.services.marketplace_twin import SelectorRegistryService

    SelectorRegistryService().register_all(db)


def _seed_operations(db: Session) -> None:
    """Phase 12: demo operational goals + agent contracts."""
    from app.models.agent_contract import AgentContract
    from app.models.enums import OperationalGoalStatus
    from app.models.operational_goal import OperationalGoal

    if db.scalar(select(func.count()).select_from(OperationalGoal)) == 0:
        db.add(OperationalGoal(
            goal_code="GOAL-REDUCE-REFUND-SLA", title="Reduce refund SLA",
            description="Reduce average refund processing time.", goal_owner="AGT-COO",
            supporting_agents=["AGT-RFD"], target_metrics={"avg_hours": 20},
            current_metrics={"avg_hours": 30}, status=OperationalGoalStatus.ACTIVE,
            created_by_agent="AGT-COO",
        ))

    if db.scalar(select(func.count()).select_from(AgentContract)) == 0:
        contracts = [
            ("AGT-RFD", "AGT-RET", ["INFORMATION_REQUEST", "TASK_REQUEST"]),
            ("AGT-RFD", "AGT-COO", ["ESCALATION", "INFORMATION_REQUEST", "EXECUTION_SUPPORT"]),
            ("AGT-RET", "AGT-COO", ["ESCALATION", "INFORMATION_REQUEST"]),
            ("AGT-DSP", "AGT-COO", ["ESCALATION", "INFORMATION_REQUEST", "EXECUTION_SUPPORT"]),
            ("AGT-DSP", "AGT-RET", ["INFORMATION_REQUEST"]),
            ("AGT-DSP", "AGT-RFD", ["INFORMATION_REQUEST"]),
        ]
        for agent, target, interactions in contracts:
            db.add(AgentContract(agent_code=agent, target_agent_code=target,
                                 allowed_interactions=interactions, enabled=True))


def _seed_worker_approver(db: Session) -> None:
    """Ensure the worker's designated human approver exists (idempotent).

    Reads WORKER_APPROVER_EMAIL / WORKER_APPROVER_CODE from settings. The
    approver is a HumanUser with role APPROVER who receives approval requests
    and whose decisions the autonomous worker acts on.
    """
    from app.core.config import settings
    from app.models.enums import HumanChannelCode, HumanRole
    from app.models.human_channel_identity import HumanChannelIdentity
    from app.models.human_user import HumanUser

    email = (settings.WORKER_APPROVER_EMAIL or "").strip()
    code = (settings.WORKER_APPROVER_CODE or "").strip() or "LILI"
    if not email:
        return

    user = db.scalar(
        select(HumanUser).where((HumanUser.email == email) | (HumanUser.user_code == code))
    )
    if user is not None:
        return

    try:
        role = HumanRole(settings.WORKER_APPROVER_ROLE)
    except ValueError:
        role = HumanRole.APPROVER

    user = HumanUser(
        user_code=code,
        name=code.title(),
        email=email,
        role=role,
        status="ACTIVE",
        timezone="Europe/Madrid",
        approval_rights={"approval_types": [
            "EXECUTION_APPROVAL", "BROWSER_EXTERNAL_MESSAGE_APPROVAL",
            "RETURN_APPROVAL", "REFUND_APPROVAL", "DISPUTE_APPROVAL",
            "KNOWLEDGE_APPROVAL",
        ]},
        notification_preferences={"channels": ["internal", "email"]},
    )
    db.add(user)
    db.flush()
    db.add(HumanChannelIdentity(
        human_user_id=user.id, channel_code=HumanChannelCode.INTERNAL,
        external_identity=code, is_primary=True, enabled=True,
    ))
    db.add(HumanChannelIdentity(
        human_user_id=user.id, channel_code=HumanChannelCode.EMAIL,
        external_identity=email, is_primary=False, enabled=True,
    ))


def _configure_llm_provider(db: Session) -> None:
    """Re-point agent model policies at the active LLM provider.

    Policies are seeded to the safe mock provider. When a real provider is
    enabled (``LLM_MODE != MOCK``) this discovers its models and re-points every
    policy whose primary provider is still mock at the provider's default model,
    keeping mock as the fallback. Idempotent.
    """
    from app.core.config import settings
    from app.integrations.llm.model_discovery import ModelDiscoveryService
    from app.integrations.llm.provider_factory import default_provider_code
    from app.models.agent_model_policy import AgentModelPolicy
    from app.models.enums import LLMProviderCode
    from app.repositories.llm import LLMModelConfigurationRepository

    if (settings.LLM_MODE or "MOCK").strip().upper() == "MOCK":
        return
    try:
        code = default_provider_code()
    except Exception:
        return
    if code == LLMProviderCode.MOCK:
        return

    ModelDiscoveryService().discover(db, code)
    db.commit()

    if code == LLMProviderCode.DEEPSEEK:
        default_model = settings.DEEPSEEK_DEFAULT_MODEL
    else:
        default_model = settings.ANTHROPIC_DEFAULT_MODEL
    if not default_model:
        models = LLMModelConfigurationRepository().list_by_provider(db, code.value)
        if not models:
            return
        default_model = models[0].model_id

    for policy in db.scalars(select(AgentModelPolicy)).all():
        if (policy.primary_provider or "").lower() in ("", "mock"):
            policy.primary_provider = code.value
            policy.primary_model_id = default_model
            policy.fallback_provider = "mock"
            policy.fallback_model_id = "mock-balanced"
    db.commit()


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
        _seed_learning(db, now)
        _seed_llm(db, now)
        _seed_human_hub(db, now)
        _seed_execution(db)
        _seed_marketplace(db)
        _seed_operations(db)
        _seed_worker_approver(db)
        _configure_llm_provider(db)
        db.commit()

    print("Seeded permissions, agents, KPIs, cases, tasks, audit logs, timeline, approvals, LLM layer, Human Interaction Hub, Execution Governance, Marketplace Interaction and Autonomous Operations Layers.")


if __name__ == "__main__":
    seed()
