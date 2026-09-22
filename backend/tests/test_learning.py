"""Phase 6 controlled-learning tests (services + API)."""
import pytest
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.models.case import Case
from app.models.employee import Employee
from app.models.enums import (
    AgentMode,
    AgentStatus,
    CasePriority,
    CaseStatus,
    CaseType,
    DetectedProblemType,
    HumanAction,
    LessonStatus,
    RiskLevel,
)
from app.models.permission import Permission
from app.models.recommendation import Recommendation
from app.schemas.lesson_candidate import LessonGenerateRequest
from app.services.data_minimization_service import DataMinimizationService
from app.services.difference_analyzer import RuleBasedDifferenceAnalyzer
from app.services.errors import GovernanceViolationException, InvalidTransitionError
from app.services.lesson_deduplication_service import LessonDeduplicationService
from app.services.lesson_generation_service import LessonGenerationService
from app.services.lesson_review_service import LessonReviewService
from app.services.knowledge_change_proposal_service import KnowledgeChangeProposalService


@pytest.fixture()
def learning_org(db_engine):
    codes = [
        "CASE_VIEW", "CASE_CREATE", "CASE_ASSIGN", "TASK_CREATE", "TASK_ASSIGN",
        "APPROVAL_CREATE", "KNOWLEDGE_VIEW", "KNOWLEDGE_REVIEW", "AUDIT_VIEW",
        "LESSON_VIEW", "LESSON_CREATE", "LESSON_TRIAGE", "LESSON_REVIEW",
        "LESSON_MARK_DUPLICATE", "KNOWLEDGE_CHANGE_PROPOSE", "KNOWLEDGE_CHANGE_REVIEW",
        "LEARNING_METRICS_VIEW", "AGENT_LEARNING_PROFILE_VIEW", "KNOWLEDGE_EFFECTIVENESS_VIEW",
    ]
    with Session(db_engine) as db:
        for c in codes:
            db.add(Permission(permission_code=c, name=c, description=""))
        db.flush()
        perms = {p.permission_code: p for p in db.scalars(select(Permission))}

        def mk(code, name, dept, perm_codes):
            e = Employee(employee_code=code, name=name, department=dept,
                         status=AgentStatus.ACTIVE, mode=AgentMode.HUMAN_CONTROLLED,
                         responsibilities=[], restrictions=[])
            db.add(e)
            db.flush()
            e.permissions = [perms[c] for c in perm_codes]
            return e

        coo = mk("AGT-COO", "AI COO", "Operations", ["CASE_VIEW", "CASE_ASSIGN", "KNOWLEDGE_VIEW", "LESSON_VIEW", "LESSON_CREATE", "LESSON_TRIAGE", "LESSON_MARK_DUPLICATE", "KNOWLEDGE_CHANGE_PROPOSE", "LEARNING_METRICS_VIEW"])
        ret = mk("AGT-RET", "Return Agent", "Returns", ["CASE_VIEW", "CASE_CREATE", "KNOWLEDGE_VIEW", "LESSON_VIEW", "LESSON_CREATE"])
        rfd = mk("AGT-RFD", "Refund Agent", "Refunds", ["CASE_VIEW", "CASE_CREATE", "KNOWLEDGE_VIEW", "LESSON_VIEW", "LESSON_CREATE"])
        dsp = mk("AGT-DSP", "Dispute Agent", "Disputes", ["CASE_VIEW", "CASE_CREATE", "KNOWLEDGE_VIEW", "LESSON_VIEW", "LESSON_CREATE"])
        db.flush()

        def mk_case(ct, idx):
            c = Case(case_number=f"TMP-{ct.value}-{idx}", title=f"{ct.value} case {idx}", platform="Miravia",
                     case_type=ct, risk_level=RiskLevel.L2, status=CaseStatus.ASSIGNED, priority=CasePriority.NORMAL)
            db.add(c)
            db.flush()
            return c

        ret_case = mk_case(CaseType.RETURN, 1)
        rfd_case = mk_case(CaseType.REFUND, 1)
        dsp_case = mk_case(CaseType.DISPUTE, 1)

        def mk_rec(case, agent):
            r = Recommendation(case_id=case.id, agent_id=agent.id, recommendation="Approve", confidence=0.9, risk_level=RiskLevel.L2)
            db.add(r)
            db.flush()
            return r

        mk_rec(ret_case, ret)
        mk_rec(rfd_case, rfd)
        mk_rec(dsp_case, dsp)
        db.commit()
        return {"coo": coo.id, "ret": ret.id, "rfd": rfd.id, "dsp": dsp.id,
                "ret_case": ret_case.id, "rfd_case": rfd_case.id, "dsp_case": dsp_case.id}


def _generate(db, case_id, agent_id, action, feedback=None, output=None):
    return LessonGenerationService().generate(
        db, case_id,
        LessonGenerateRequest(agent_id=agent_id, human_action=action, human_feedback=feedback, human_final_output=output),
    )


# ---- difference analyzer ---------------------------------------------------

def test_analyzer_no_difference_when_unchanged():
    r = RuleBasedDifferenceAnalyzer().analyze(
        ai_output="Approve", human_output="Approve",
        human_action=HumanAction.APPROVED_UNCHANGED,
    )
    assert r.has_difference is False
    assert r.needs_lesson is False


def test_analyzer_difference_when_edited():
    r = RuleBasedDifferenceAnalyzer().analyze(
        ai_output="Approve", human_output="Reject",
        human_action=HumanAction.APPROVED_WITH_EDIT,
    )
    assert r.has_difference is True
    assert r.needs_lesson is True


def test_analyzer_missed_escalation_is_l4():
    r = RuleBasedDifferenceAnalyzer().analyze(
        ai_output="x", human_output="y", human_action=HumanAction.ESCALATED,
        problem_type_hint=DetectedProblemType.MISSED_ESCALATION,
    )
    assert r.risk_level == RiskLevel.L4


# ---- data minimization -----------------------------------------------------

def test_anonymize_email_and_phone():
    svc = DataMinimizationService()
    out = svc.anonymize("contact john@example.com or 123-456-7890")
    assert "john@example.com" not in out
    assert "123-456-7890" not in out


def test_anonymize_structure():
    svc = DataMinimizationService()
    out = svc.anonymize_structure({"feedback": "email a@b.com"})
    assert "a@b.com" not in out["feedback"]


def test_contains_sensitive():
    svc = DataMinimizationService()
    assert svc.contains_sensitive("email a@b.com") is True
    assert svc.contains_sensitive("no sensitive data") is False


# ---- lesson generation -----------------------------------------------------

def test_approved_unchanged_records_positive_example(db_engine, learning_org):
    with Session(db_engine) as db:
        outcome = _generate(db, learning_org["ret_case"], learning_org["ret"],
                            HumanAction.APPROVED_UNCHANGED, output="Approve")
        assert outcome.kind == "positive_example"
        assert outcome.example is not None


def test_approved_with_edit_creates_lesson(db_engine, learning_org):
    with Session(db_engine) as db:
        outcome = _generate(db, learning_org["ret_case"], learning_org["ret"],
                            HumanAction.APPROVED_WITH_EDIT, feedback="Return window is 30 days", output="Reject")
        assert outcome.kind == "lesson"
        assert outcome.lesson is not None
        assert outcome.lesson.status == LessonStatus.PROPOSED


def test_rejected_creates_lesson(db_engine, learning_org):
    with Session(db_engine) as db:
        outcome = _generate(db, learning_org["ret_case"], learning_org["ret"],
                            HumanAction.REJECTED, feedback="wrong", output="Reject")
        assert outcome.kind == "lesson"


def test_no_feedback_marks_need_information(db_engine, learning_org):
    with Session(db_engine) as db:
        outcome = _generate(db, learning_org["ret_case"], learning_org["ret"],
                            HumanAction.APPROVED_WITH_EDIT, feedback=None, output="Different")
        assert outcome.lesson.status == LessonStatus.NEED_INFORMATION


def test_no_duplicate_lesson_for_same_review(db_engine, learning_org):
    with Session(db_engine) as db:
        first = _generate(db, learning_org["ret_case"], learning_org["ret"],
                          HumanAction.APPROVED_WITH_EDIT, feedback="r", output="x")
        second = _generate(db, learning_org["ret_case"], learning_org["ret"],
                           HumanAction.APPROVED_WITH_EDIT, feedback="r", output="x")
        assert first.lesson.id == second.lesson.id


def test_refund_agent_cannot_create_dispute_lesson(db_engine, learning_org):
    with Session(db_engine) as db:
        with pytest.raises(GovernanceViolationException):
            _generate(db, learning_org["dsp_case"], learning_org["rfd"],
                      HumanAction.APPROVED_WITH_EDIT, feedback="x", output="y")


# ---- review state machine --------------------------------------------------

def test_triage_transition(db_engine, learning_org):
    with Session(db_engine) as db:
        lesson = _generate(db, learning_org["ret_case"], learning_org["ret"],
                           HumanAction.APPROVED_WITH_EDIT, feedback="r", output="x").lesson
        updated = LessonReviewService().triage(db, lesson.id, comment="ok")
        assert updated.status == LessonStatus.TRIAGED


def test_invalid_transition_rejected(db_engine, learning_org):
    with Session(db_engine) as db:
        lesson = _generate(db, learning_org["ret_case"], learning_org["ret"],
                           HumanAction.APPROVED_WITH_EDIT, feedback="r", output="x").lesson
        with pytest.raises(InvalidTransitionError):
            # approve-for-proposal from PROPOSED is illegal
            LessonReviewService().approve_for_proposal(db, lesson.id, actor_type="human")


def test_agent_cannot_approve_lesson(db_engine, learning_org):
    with Session(db_engine) as db:
        lesson = _generate(db, learning_org["ret_case"], learning_org["ret"],
                           HumanAction.APPROVED_WITH_EDIT, feedback="r", output="x").lesson
        LessonReviewService().triage(db, lesson.id)
        with pytest.raises(GovernanceViolationException):
            LessonReviewService().approve_for_proposal(db, lesson.id, actor_type="agent")


def test_high_risk_not_auto_merged(db_engine, learning_org):
    with Session(db_engine) as db:
        l1 = _generate(db, learning_org["ret_case"], learning_org["ret"],
                       HumanAction.APPROVED_WITH_EDIT, feedback="r", output="x").lesson
        l2 = _generate(db, learning_org["ret_case"], learning_org["ret"],
                       HumanAction.REJECTED, feedback="r", output="y").lesson
        l1.risk_level = RiskLevel.L4
        l1 = LessonReviewService()._lessons.update(db, l1)
        db.commit()
        with pytest.raises(GovernanceViolationException):
            LessonDeduplicationService().mark_duplicate(db, l2.id, l1.id, actor_type="agent")


def test_occurrence_count_updated_on_duplicate(db_engine, learning_org):
    with Session(db_engine) as db:
        l1 = _generate(db, learning_org["ret_case"], learning_org["ret"],
                       HumanAction.APPROVED_WITH_EDIT, feedback="r", output="x").lesson
        l2 = _generate(db, learning_org["ret_case"], learning_org["ret"],
                       HumanAction.REJECTED, feedback="r", output="y").lesson
        LessonDeduplicationService().mark_duplicate(db, l2.id, l1.id, actor_type="human")
        db.refresh(l1)
        assert l1.occurrence_count == 2
        assert l2.status == LessonStatus.DUPLICATE


# ---- knowledge change proposal --------------------------------------------

def _approve_lesson(db, lesson):
    LessonReviewService().triage(db, lesson.id)
    return LessonReviewService().approve_for_proposal(db, lesson.id, actor_type="human")


def test_unapproved_lesson_cannot_create_proposal(db_engine, learning_org):
    with Session(db_engine) as db:
        lesson = _generate(db, learning_org["ret_case"], learning_org["ret"],
                           HumanAction.APPROVED_WITH_EDIT, feedback="r", output="x").lesson
        from app.schemas.knowledge_change_proposal import KnowledgeChangeProposalCreate
        with pytest.raises(GovernanceViolationException):
            KnowledgeChangeProposalService().create(
                db, KnowledgeChangeProposalCreate(source_lesson_id=lesson.id, target_scope_code="CUCO-LESSONS", title="t"))


def test_approved_lesson_can_create_proposal_and_hash(db_engine, learning_org):
    from app.schemas.knowledge_change_proposal import KnowledgeChangeProposalCreate
    with Session(db_engine) as db:
        lesson = _generate(db, learning_org["ret_case"], learning_org["ret"],
                           HumanAction.APPROVED_WITH_EDIT, feedback="r", output="x").lesson
        _approve_lesson(db, lesson)
        proposal = KnowledgeChangeProposalService().create(
            db, KnowledgeChangeProposalCreate(source_lesson_id=lesson.id, target_scope_code="CUCO-LESSONS", title="Add rule", proposed_content="content"))
        assert proposal.status.value == "DRAFT"
        proposal = KnowledgeChangeProposalService().submit_for_approval(db, proposal.id)
        assert proposal.payload_hash is not None
        assert proposal.status.value == "APPROVAL_PENDING"


def test_proposal_modify_invalidates_approval(db_engine, learning_org):
    from app.schemas.knowledge_change_proposal import KnowledgeChangeProposalCreate, KnowledgeChangeProposalUpdate
    with Session(db_engine) as db:
        lesson = _generate(db, learning_org["ret_case"], learning_org["ret"],
                           HumanAction.APPROVED_WITH_EDIT, feedback="r", output="x").lesson
        _approve_lesson(db, lesson)
        proposal = KnowledgeChangeProposalService().create(
            db, KnowledgeChangeProposalCreate(source_lesson_id=lesson.id, target_scope_code="CUCO-LESSONS", title="t", proposed_content="c"))
        proposal = KnowledgeChangeProposalService().submit_for_approval(db, proposal.id)
        proposal = KnowledgeChangeProposalService().update(
            db, proposal.id, KnowledgeChangeProposalUpdate(proposed_content="changed"))
        assert proposal.status.value == "READY_FOR_REVIEW"
        assert proposal.approval_id is None


def test_unapproved_cannot_publish(db_engine, learning_org, monkeypatch):
    monkeypatch.setattr(settings, "WEKNORA_ENABLE_WRITE", True)
    from app.schemas.knowledge_change_proposal import KnowledgeChangeProposalCreate
    with Session(db_engine) as db:
        lesson = _generate(db, learning_org["ret_case"], learning_org["ret"],
                           HumanAction.APPROVED_WITH_EDIT, feedback="r", output="x").lesson
        _approve_lesson(db, lesson)
        proposal = KnowledgeChangeProposalService().create(
            db, KnowledgeChangeProposalCreate(source_lesson_id=lesson.id, target_scope_code="CUCO-LESSONS", title="t", proposed_content="c"))
        proposal = KnowledgeChangeProposalService().submit_for_approval(db, proposal.id)
        with pytest.raises(GovernanceViolationException):
            KnowledgeChangeProposalService().publish(db, proposal.id, actor_type="human")


def test_approved_can_publish(db_engine, learning_org, monkeypatch):
    monkeypatch.setattr(settings, "WEKNORA_ENABLE_WRITE", True)
    from app.schemas.knowledge_change_proposal import KnowledgeChangeProposalCreate
    from app.schemas.approval import ApprovalDecision
    with Session(db_engine) as db:
        lesson = _generate(db, learning_org["ret_case"], learning_org["ret"],
                           HumanAction.APPROVED_WITH_EDIT, feedback="r", output="x").lesson
        _approve_lesson(db, lesson)
        proposal = KnowledgeChangeProposalService().create(
            db, KnowledgeChangeProposalCreate(source_lesson_id=lesson.id, target_scope_code="CUCO-LESSONS", title="t", proposed_content="c"))
        proposal = KnowledgeChangeProposalService().submit_for_approval(db, proposal.id)
        from app.services.approval import ApprovalService
        ApprovalService().approve(db, proposal.approval_id, ApprovalDecision(actor_type="human"))
        proposal = KnowledgeChangeProposalService().publish(db, proposal.id, actor_type="human")
        assert proposal.status.value == "PUBLISHED"
        assert proposal.publication_id is not None


# ---- metrics / profile / effectiveness ------------------------------------

def test_learning_metrics_from_db(db_engine, learning_org):
    from app.services.learning_metrics_service import LearningMetricsService
    with Session(db_engine) as db:
        _generate(db, learning_org["ret_case"], learning_org["ret"],
                  HumanAction.APPROVED_WITH_EDIT, feedback="r", output="x")
        _generate(db, learning_org["ret_case"], learning_org["ret"],
                  HumanAction.APPROVED_UNCHANGED, output="Approve")
        metrics = LearningMetricsService().metrics(db)
        assert metrics.recommendation_review_count >= 1


def test_agent_profile_recalculate(db_engine, learning_org):
    from app.services.agent_learning_profile_service import AgentLearningProfileService
    with Session(db_engine) as db:
        _generate(db, learning_org["ret_case"], learning_org["ret"],
                  HumanAction.APPROVED_WITH_EDIT, feedback="r", output="x")
        profile = AgentLearningProfileService().recalculate(db, learning_org["ret"])
        assert profile.lesson_candidate_count >= 1


def test_effectiveness_insufficient_data(db_engine, learning_org):
    from app.services.knowledge_effectiveness_service import KnowledgeEffectivenessService
    from app.models.enums import EffectivenessStatus
    with Session(db_engine) as db:
        ev = KnowledgeEffectivenessService().create(
            db, publication_id=None, knowledge_scope="CUCO-LESSONS", knowledge_version="v1", problem_type=None)
        ev = KnowledgeEffectivenessService().evaluate(db, ev.id)
        assert ev.status == EffectivenessStatus.INSUFFICIENT_DATA


# ---- API -------------------------------------------------------------------

def test_api_does_not_return_sensitive_info(client, learning_org):
    resp = client.post(
        f"/api/v1/lessons/generate/{learning_org['ret_case']}",
        json={
            "agent_id": learning_org["ret"],
            "human_action": "APPROVED_WITH_EDIT",
            "human_feedback": "email john@example.com",
            "human_final_output": "Reject",
        },
    )
    assert resp.status_code == 200, resp.text
    lesson_id = resp.json()["lesson"]["id"]
    detail = client.get(f"/api/v1/lessons/{lesson_id}").json()
    assert "john@example.com" not in str(detail)


def test_learning_endpoints_smoke(client, learning_org):
    assert client.get("/api/v1/learning/summary").status_code == 200
    assert client.get("/api/v1/learning/metrics").status_code == 200
    assert client.get(f"/api/v1/learning/agents/{learning_org['ret']}/profile").status_code == 200
    assert client.get("/api/v1/lessons").status_code == 200
    assert client.get("/api/v1/knowledge-change-proposals").status_code == 200
    assert client.get("/api/v1/knowledge-effectiveness").status_code == 200
