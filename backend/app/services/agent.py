"""Agent (AI employee) business logic — registry, status, assignment, audit."""
from __future__ import annotations

from sqlalchemy.orm import Session

from app.models.agent_timeline import AgentTimeline
from app.models.case import Case
from app.models.employee import Employee
from app.models.enums import AgentEventType, AgentStatus, CaseStatus
from app.models.permission import Permission
from app.repositories.agent import AgentRepository, SQLAlchemyAgentRepository
from app.repositories.kpi import KpiDefinitionRepository, SQLAlchemyKpiDefinitionRepository
from app.repositories.timeline import AgentTimelineRepository, SQLAlchemyAgentTimelineRepository
from app.services.assignment import AssignmentEngine
from app.services.audit import AuditService
from app.services.errors import NotFoundError
from app.services.serializers import model_to_dict


class AgentService:
    """Registry and business logic for AI employees."""

    def __init__(
        self,
        repository: AgentRepository | None = None,
        audit_service: AuditService | None = None,
        assignment_engine: AssignmentEngine | None = None,
        timeline_repository: AgentTimelineRepository | None = None,
        kpi_repository: KpiDefinitionRepository | None = None,
    ) -> None:
        self._repo = repository or SQLAlchemyAgentRepository()
        self._audit = audit_service or AuditService()
        self._engine = assignment_engine or AssignmentEngine()
        self._timeline = timeline_repository or SQLAlchemyAgentTimelineRepository()
        self._kpi = kpi_repository or SQLAlchemyKpiDefinitionRepository()

    def get(self, db: Session, agent_id: int) -> Employee:
        agent = self._repo.get(db, agent_id)
        if agent is None:
            raise NotFoundError("Agent", agent_id)
        return agent

    def list(
        self,
        db: Session,
        *,
        status: AgentStatus | None = None,
        department: str | None = None,
        skip: int = 0,
        limit: int = 50,
    ) -> tuple[list[Employee], int]:
        return self._repo.list(db, status=status, department=department, skip=skip, limit=limit)

    def update_status(self, db: Session, agent_id: int, status: AgentStatus) -> Employee:
        agent = self.get(db, agent_id)
        before = model_to_dict(agent)
        agent.status = status
        self._repo.update(db, agent)
        self._audit.record(
            db, entity_type="employee", entity_id=agent.id, action="STATUS_UPDATE",
            before=before, after=model_to_dict(agent),
        )
        self._timeline.create(
            db,
            AgentTimeline(
                employee_id=agent.id,
                event_type=AgentEventType.STATUS_CHANGE,
                description=f"Status changed to {status.value}",
                data={"status": status.value},
            ),
        )
        db.commit()
        db.refresh(agent)
        return agent

    def get_permissions(self, db: Session, agent_id: int) -> list[Permission]:
        self.get(db, agent_id)  # raise 404 if missing
        return self._repo.get_permissions(db, agent_id)

    def get_capabilities(self, db: Session, agent_id: int) -> dict:
        agent = self.get(db, agent_id)
        return {
            "responsibilities": agent.responsibilities or [],
            "restrictions": agent.restrictions or [],
        }

    def get_timeline(self, db: Session, agent_id: int) -> list[AgentTimeline]:
        self.get(db, agent_id)
        return self._timeline.list_by_agent(db, agent_id)

    def get_kpis(self, db: Session, agent_id: int):
        self.get(db, agent_id)
        return self._kpi.list_by_agent(db, agent_id)

    def assign_case(self, db: Session, case: Case) -> Case:
        """Assign a case to the responsible agent using the assignment engine."""
        code = self._engine.resolve(case.case_type)
        agent = self._repo.get_by_code(db, code)
        if agent is None:
            raise NotFoundError("Agent", code)

        before = model_to_dict(case)
        case.assigned_agent = agent.employee_code
        if case.status in (CaseStatus.NEW, CaseStatus.CLASSIFIED):
            case.status = CaseStatus.ASSIGNED
        db.add(case)

        self._audit.record(
            db, entity_type="case", entity_id=case.id, action="ASSIGN",
            before=before, after=model_to_dict(case), performed_by=agent.employee_code,
        )
        self._timeline.create(
            db,
            AgentTimeline(
                employee_id=agent.id,
                event_type=AgentEventType.CASE_ASSIGNMENT,
                description=f"Assigned case {case.case_number}",
                data={"case_id": case.id},
            ),
        )
        db.commit()
        db.refresh(case)
        return case
