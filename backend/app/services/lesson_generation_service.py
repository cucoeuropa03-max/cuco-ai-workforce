"""Lesson generation — turns a human decision into a PositiveExample or a
LessonCandidate, after validation, difference analysis and data minimization."""
from __future__ import annotations

from dataclasses import dataclass

from sqlalchemy.orm import Session

from app.core.learning_rules import LearningRules
from app.models.enums import (
    CaseType,
    HumanAction,
    KnowledgeGapType,
    LessonStatus,
    RiskLevel,
)
from app.models.lesson_candidate import LessonCandidate
from app.models.positive_example import PositiveExample
from app.repositories.workflow import WorkflowRepository, SQLAlchemyWorkflowRepository
from app.schemas.lesson_candidate import LessonGenerateRequest
from app.services.agent import AgentService
from app.services.audit import AuditService
from app.services.case import CaseService
from app.services.data_minimization_service import DataMinimizationService
from app.services.difference_analyzer import DifferenceAnalyzer, RuleBasedDifferenceAnalyzer
from app.services.errors import GovernanceViolationException, NotFoundError
from app.services.lesson_candidate import LessonCandidateService
from app.services.recommendation import RecommendationService


@dataclass
class GenerationOutcome:
    kind: str  # "lesson" | "positive_example"
    lesson: LessonCandidate | None = None
    example: PositiveExample | None = None
    difference: object | None = None


class LessonGenerationService:
    def __init__(
        self,
        analyzer: DifferenceAnalyzer | None = None,
        lesson_service: LessonCandidateService | None = None,
        recommendation_service: RecommendationService | None = None,
        agent_service: AgentService | None = None,
        case_service: CaseService | None = None,
        workflow_repo: WorkflowRepository | None = None,
        audit_service: AuditService | None = None,
        minimization: DataMinimizationService | None = None,
        rules: LearningRules | None = None,
    ) -> None:
        self._analyzer = analyzer or RuleBasedDifferenceAnalyzer()
        self._lessons = lesson_service or LessonCandidateService()
        self._recommendations = recommendation_service or RecommendationService()
        self._agents = agent_service or AgentService()
        self._cases = case_service or CaseService()
        self._workflow_repo = workflow_repo or SQLAlchemyWorkflowRepository()
        self._audit = audit_service or AuditService()
        self._minimization = minimization or DataMinimizationService()
        self._rules = rules or LearningRules()

    def generate(self, db: Session, case_id: int, req: LessonGenerateRequest) -> GenerationOutcome:
        case = self._cases.get(db, case_id)
        workflow = self._workflow_repo.get_by_case(db, case_id)
        rec = self._recommendations.latest_for_case(db, case_id)
        if rec is None:
            raise NotFoundError("Recommendation", case_id)

        agent_code = self._resolve_agent_code(db, rec.agent_id)
        requesting_code = self._resolve_agent_code(db, req.agent_id) if req.agent_id is not None else agent_code
        self._validate_agent_scope(requesting_code, case.case_type)

        difference = self._analyzer.analyze(
            ai_output=rec.recommendation,
            human_output=req.human_final_output,
            human_action=req.human_action,
            human_feedback=req.human_feedback,
            problem_type_hint=req.problem_type_hint,
        )

        if not difference.has_difference or req.human_action == HumanAction.APPROVED_UNCHANGED:
            example = self._record_positive_example(db, case, rec, agent_code)
            return GenerationOutcome(kind="positive_example", example=example, difference=difference)

        # De-duplicate: never create two lessons for the same case+recommendation+action.
        existing = [l for l in self._lessons.list_for_case(db, case_id)
                    if l.source_recommendation_id == rec.id and l.human_action == req.human_action]
        if existing:
            return GenerationOutcome(kind="lesson", lesson=existing[0], difference=difference)

        fields = self._build_lesson_fields(case, workflow, rec, req, difference, agent_code)
        minimized, ok = self._minimization.minimize_lesson_fields(fields)
        if not ok:
            fields["status"] = LessonStatus.NEED_INFORMATION
        else:
            fields = minimized
            # Without a human reason we cannot turn this into formal policy.
            if not (req.human_feedback or req.correction_reason):
                fields["status"] = LessonStatus.NEED_INFORMATION
        lesson = self._lessons.create(db, **fields)
        self._audit.record(
            db, entity_type="lesson_candidate", entity_id=lesson.id,
            action="LESSON_CANDIDATE_CREATED",
            after={"lesson_number": lesson.lesson_number, "status": lesson.status.value,
                   "problem_type": (difference.problem_type.value if difference.problem_type else None)},
            performed_by=agent_code,
        )
        db.commit()
        db.refresh(lesson)
        return GenerationOutcome(kind="lesson", lesson=lesson, difference=difference)

    def _record_positive_example(self, db, case, rec, agent_code) -> PositiveExample:
        example = PositiveExample(
            case_id=case.id,
            recommendation_id=rec.id,
            agent_id=rec.agent_id,
            platform=case.platform,
            case_type=case.case_type,
            sop_code=None,
            knowledge_refs=rec.knowledge_refs,
            risk_level=rec.risk_level,
            approval_result="APPROVED_UNCHANGED",
            final_case_result=case.status.value,
        )
        db.add(example)
        db.flush()
        self._audit.record(
            db, entity_type="positive_example", entity_id=example.id,
            action="POSITIVE_EXAMPLE_RECORDED",
            after={"case_id": case.id, "agent": agent_code},
            performed_by=agent_code,
        )
        db.commit()
        db.refresh(example)
        return example

    def _build_lesson_fields(self, case, workflow, rec, req, difference, agent_code) -> dict:
        return {
            "source_case_id": case.id,
            "source_workflow_id": workflow.id if workflow else None,
            "source_recommendation_id": rec.id,
            "source_approval_id": None,
            "agent_id": rec.agent_id,
            "platform": case.platform,
            "case_type": case.case_type,
            "sop_code": req.sop_code,
            "title": difference.suggested_title or f"Lesson for case {case.case_number}",
            "summary": difference.difference_summary,
            "original_ai_output": rec.recommendation,
            "human_final_output": req.human_final_output,
            "human_action": req.human_action,
            "human_feedback": req.human_feedback,
            "correction_reason": req.correction_reason,
            "difference_summary": difference.difference_summary,
            "detected_problem_type": difference.problem_type,
            "root_cause_category": difference.root_cause,
            "knowledge_gap_type": difference.knowledge_gap,
            "proposed_change_type": difference.proposed_change_type,
            "proposed_change_summary": req.human_feedback or difference.difference_summary,
            "proposed_content": req.human_final_output,
            "target_knowledge_scope": req.target_scope,
            "knowledge_references": rec.knowledge_refs,
            "risk_level": difference.risk_level,
            "confidence": difference.confidence,
            "status": LessonStatus.PROPOSED,
            "review_owner": agent_code if agent_code == "AGT-COO" else None,
        }

    def _resolve_agent_code(self, db, agent_id) -> str | None:
        if agent_id is None:
            return None
        return self._agents.get(db, agent_id).employee_code

    def _validate_agent_scope(self, agent_code: str | None, case_type: CaseType) -> None:
        if agent_code is None:
            return
        scope = self._rules.agent_scope(agent_code)
        if scope is None:
            return
        allowed_case_types = scope.get("case_types") or []
        if case_type.value not in allowed_case_types:
            raise GovernanceViolationException("lesson_creation_out_of_scope")
