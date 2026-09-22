"""Global search for the Agent Office — permission-filtered (Phase 7)."""
from __future__ import annotations

from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.models.approval import Approval
from app.models.case import Case
from app.models.knowledge_change_proposal import KnowledgeChangeProposal
from app.models.lesson_candidate import LessonCandidate
from app.models.workflow import Workflow


class AgentOfficeSearchService:
    def search(self, db: Session, query: str, agent_code: str | None) -> list[dict]:
        q = f"%{query}%"
        results: list[dict] = []

        case_cond = [Case.deleted_at.is_(None), or_(Case.case_number.ilike(q), Case.title.ilike(q))]
        if agent_code and agent_code != "AGT-COO":
            case_cond.append(Case.assigned_agent == agent_code)
        for c in db.scalars(select(Case).where(*case_cond).limit(10)):
            results.append({"kind": "case", "id": c.id, "title": c.case_number, "subtitle": c.title})

        for a in db.scalars(select(Approval).where(Approval.deleted_at.is_(None), Approval.approval_number.ilike(q)).limit(10)):
            results.append({"kind": "approval", "id": a.id, "title": a.approval_number, "subtitle": a.title})

        for w in db.scalars(select(Workflow).where(Workflow.deleted_at.is_(None)).limit(10)):
            results.append({"kind": "workflow", "id": w.id, "title": f"Workflow #{w.id}", "subtitle": w.current_state.value})

        for l in db.scalars(select(LessonCandidate).where(
                LessonCandidate.deleted_at.is_(None), LessonCandidate.lesson_number.ilike(q)).limit(10)):
            results.append({"kind": "lesson", "id": l.id, "title": l.lesson_number, "subtitle": l.title})

        for p in db.scalars(select(KnowledgeChangeProposal).where(
                KnowledgeChangeProposal.deleted_at.is_(None), KnowledgeChangeProposal.proposal_number.ilike(q)).limit(10)):
            results.append({"kind": "proposal", "id": p.id, "title": p.proposal_number, "subtitle": p.title})

        return results
