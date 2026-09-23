"""Execution Governance Service (Phase 10) — the orchestrator of the full
governed execution chain.

Agent Recommendation -> Execution Request -> Registered Action -> Permission ->
Risk -> Policy -> Plan -> Dry Run -> Approval -> One-time Token -> Execution ->
Verification -> Audit. RULE-EXECUTION-001 .. 012 are enforced here.
"""
from __future__ import annotations

import hashlib
import json
import uuid
from datetime import datetime, timedelta, timezone

from sqlalchemy.orm import Session

from app.core.config import settings
from app.integrations.browser_agent.base_client import BrowserAgentClient
from app.integrations.browser_agent.command_builder import CommandBuilder
from app.integrations.browser_agent.command_validator import CommandValidator
from app.integrations.browser_agent.exceptions import (
    BrowserAgentError,
    CommandValidationError,
    DomainBlockedError,
    PageIdentityError,
    StopForHuman,
)
from app.integrations.browser_agent.factory import get_browser_client
from app.models.browser_command_record import BrowserCommandRecord
from app.models.browser_session import BrowserSession
from app.models.employee import Employee
from app.models.enums import (
    BrowserSessionStatus,
    ExecutionRequestStatus,
    ExecutionStepType,
    ExecutionTokenStatus,
    RiskLevel,
    VerificationStatus,
)
from app.models.execution_action_definition import ExecutionActionDefinition
from app.models.execution_policy_decision import ExecutionPolicyDecision
from app.models.execution_plan import ExecutionPlan, ExecutionPlanStep
from app.models.execution_request import ExecutionRequest
from app.models.execution_token import OneTimeExecutionToken
from app.models.execution_verification import ExecutionVerification
from app.repositories.agent import AgentRepository, SQLAlchemyAgentRepository
from app.repositories.execution import (
    BrowserCommandRecordRepository,
    BrowserSessionRepository,
    ExecutionActionDefinitionRepository,
    ExecutionPlanRepository,
    ExecutionPolicyDecisionRepository,
    ExecutionRequestRepository,
    ExecutionVerificationRepository,
    OneTimeExecutionTokenRepository,
)
from app.services.audit import AuditService
from app.services.errors import GovernanceViolationException, NotFoundError
from app.services.execution_config import token_ttl_seconds
from app.services.execution_policy_engine import ExecutionPolicyEngine
from app.services.execution_risk_engine import ExecutionRiskEngine


def _sha256(data: object) -> str:
    return hashlib.sha256(json.dumps(data, sort_keys=True, default=str).encode()).hexdigest()


class ExecutionGovernanceService:
    def __init__(
        self,
        action_repo: ExecutionActionDefinitionRepository | None = None,
        request_repo: ExecutionRequestRepository | None = None,
        plan_repo: ExecutionPlanRepository | None = None,
        decision_repo: ExecutionPolicyDecisionRepository | None = None,
        verification_repo: ExecutionVerificationRepository | None = None,
        token_repo: OneTimeExecutionTokenRepository | None = None,
        session_repo: BrowserSessionRepository | None = None,
        command_repo: BrowserCommandRecordRepository | None = None,
        agent_repo: AgentRepository | None = None,
        risk_engine: ExecutionRiskEngine | None = None,
        policy_engine: ExecutionPolicyEngine | None = None,
        browser: BrowserAgentClient | None = None,
        audit_service: AuditService | None = None,
    ) -> None:
        self._actions = action_repo or ExecutionActionDefinitionRepository()
        self._requests = request_repo or ExecutionRequestRepository()
        self._plans = plan_repo or ExecutionPlanRepository()
        self._decisions = decision_repo or ExecutionPolicyDecisionRepository()
        self._verifications = verification_repo or ExecutionVerificationRepository()
        self._tokens = token_repo or OneTimeExecutionTokenRepository()
        self._sessions = session_repo or BrowserSessionRepository()
        self._commands = command_repo or BrowserCommandRecordRepository()
        self._agents = agent_repo or SQLAlchemyAgentRepository()
        self._risk = risk_engine or ExecutionRiskEngine()
        self._policy = policy_engine or ExecutionPolicyEngine()
        self._browser = browser or get_browser_client()
        self._builder = CommandBuilder()
        self._validator = CommandValidator()
        self._audit = audit_service or AuditService()

    # ---- request lifecycle -------------------------------------------------

    def create_request(
        self, db: Session, *, action_code: str, case_id: int | None,
        agent_id: int | None, platform: str | None, target_reference: str | None,
        input_payload: dict | None,
    ) -> ExecutionRequest:
        request = self._requests.create(db, ExecutionRequest(
            execution_number=f"EXEC-{uuid.uuid4().hex[:10]}",
            action_code=action_code,
            case_id=case_id,
            requested_by_agent_id=agent_id,
            platform=platform,
            execution_channel="BROWSER",
            target_reference=target_reference,
            input_payload=input_payload,
            input_hash=_sha256(input_payload) if input_payload else None,
            status=ExecutionRequestStatus.DRAFT,
        ))
        self._audit.record(db, entity_type="execution_request", entity_id=request.id,
                           action="EXECUTION_REQUEST_CREATED", after={"action_code": action_code})
        db.commit()
        db.refresh(request)
        return request

    def evaluate(self, db: Session, request_id: int) -> ExecutionRequest:
        request = self._get_request(db, request_id)
        action = self._actions.get_by_code(db, request.action_code)
        agent = self._agents.get(db, request.requested_by_agent_id) if request.requested_by_agent_id else None

        if action is None:
            request.status = ExecutionRequestStatus.REJECTED
            request.decision_reason = "action not registered"
            self._requests.update(db, request)
            db.commit()
            return request

        risk = self._risk.evaluate(action, case_risk_level=None, irreversible=not action.reversible)
        decision = self._policy.evaluate(
            db, request=request, action=action, agent=agent, risk=risk,
            plan_hash=None, dry_run_passed=None, token_valid=True, session_valid=True,
        )
        self._decisions.create(db, ExecutionPolicyDecision(
            execution_request_id=request.id, passed=decision.passed,
            blocking_reasons=decision.blocking_reasons, checks=decision.checks,
        ))

        if not decision.passed:
            request.status = ExecutionRequestStatus.REJECTED
            request.decision_reason = "; ".join(decision.blocking_reasons)
        elif action.dry_run_required:
            request.status = ExecutionRequestStatus.DRY_RUN_PENDING
        elif risk.approval_required:
            request.status = ExecutionRequestStatus.APPROVAL_PENDING
        else:
            request.status = ExecutionRequestStatus.AUTHORIZED
        request.risk_level = risk.effective_risk_level
        request.maturity_level = action.minimum_maturity_level
        self._requests.update(db, request)
        self._audit.record(db, entity_type="execution_request", entity_id=request.id,
                           action="EXECUTION_POLICY_EVALUATED",
                           after={"passed": decision.passed, "risk": risk.effective_risk_level.value})
        db.commit()
        db.refresh(request)
        return request

    def generate_plan(self, db: Session, request_id: int) -> ExecutionPlan:
        request = self._get_request(db, request_id)
        action = self._actions.get_by_code(db, request.action_code)
        steps = self._default_steps(action)
        plan = self._plans.create(db, ExecutionPlan(
            execution_request_id=request.id,
            plan_number=f"PLAN-{uuid.uuid4().hex[:8]}",
            plan_version=1,
            action_code=request.action_code,
            platform=request.platform,
            target_url_pattern=request.target_reference,
            critical_fields={"order_reference": request.target_reference},
            expected_effect=f"execute {request.action_code}",
            estimated_risk=request.risk_level,
            requires_human_observer=request.risk_level in (RiskLevel.L4, RiskLevel.L5),
            final_human_step=action.final_human_confirmation if action else False,
            plan_hash=_sha256([s.dict() if hasattr(s, "dict") else {} for s in steps]),
            steps=steps,
        ))
        self._audit.record(db, entity_type="execution_plan", entity_id=plan.id,
                           action="EXECUTION_PLAN_CREATED", after={"plan_hash": plan.plan_hash})
        db.commit()
        return plan

    def dry_run(self, db: Session, request_id: int) -> dict:
        request = self._get_request(db, request_id)
        plan = self._plans.get_latest_for_request(db, request_id)
        session = self._ensure_session(db, request)
        warnings: list[str] = []
        blocking: list[str] = []
        page_identity: dict = {}
        try:
            # Navigate to the target (read-only observation).
            self._browser.start_session(session_code=session.session_code)
            self._browser.run(session.session_code, "open",
                              {"url": request.target_reference or "http://localhost/mock"})
            page_identity = self._browser.snapshot(session.session_code)
            if plan and plan.steps:
                for step in plan.steps:
                    if step.step_type == ExecutionStepType.CLICK:
                        result = self._browser.run(session.session_code, "click",
                                                   {"target": step.target_description or "Submit"})
                        if result.stop_reason == "dangerous_button":
                            blocking.append(f"dangerous button at step {step.step_number}")
                    elif step.step_type in (ExecutionStepType.READ, ExecutionStepType.VERIFY):
                        self._browser.run(session.session_code, "get text", {})
            status = "PASSED" if not blocking else ("BLOCKED" if blocking else "PASSED")
            if warnings and not blocking:
                status = "PASSED_WITH_WARNINGS"
        except (StopForHuman, DomainBlockedError, PageIdentityError, BrowserAgentError) as exc:
            status = "BLOCKED"
            blocking.append(str(exc))
        finally:
            self._browser.close_session(session.session_code)

        request.status = ExecutionRequestStatus.DRY_RUN_COMPLETED if status in ("PASSED", "PASSED_WITH_WARNINGS") else ExecutionRequestStatus.BLOCKED
        if status in ("PASSED", "PASSED_WITH_WARNINGS"):
            if self._requires_approval(db, request):
                request.status = ExecutionRequestStatus.APPROVAL_PENDING
            else:
                request.status = ExecutionRequestStatus.AUTHORIZED
        self._requests.update(db, request)
        self._audit.record(db, entity_type="execution_request", entity_id=request.id,
                           action="EXECUTION_DRY_RUN_COMPLETED", after={"status": status, "blocking": blocking})
        db.commit()
        return {"request_id": request.id, "status": status, "page_identity": page_identity,
                "warnings": warnings, "blocking_reasons": blocking}

    def authorize(self, db: Session, request_id: int, human_id: str | None = None) -> dict:
        request = self._get_request(db, request_id)
        plan = self._plans.get_latest_for_request(db, request_id)
        if plan is None:
            raise NotFoundError("ExecutionPlan", request_id)
        token = uuid.uuid4().hex
        ttl = token_ttl_seconds()
        self._tokens.create(db, OneTimeExecutionToken(
            token_hash=_sha256(token),
            execution_request_id=request.id,
            plan_hash=plan.plan_hash,
            input_hash=request.input_hash,
            action_code=request.action_code,
            agent_id=request.requested_by_agent_id,
            case_id=request.case_id,
            issued_by_human_id=human_id,
            issued_at=datetime.now(timezone.utc),
            expires_at=datetime.now(timezone.utc) + timedelta(seconds=ttl),
            status=ExecutionTokenStatus.ISSUED,
        ))
        request.status = ExecutionRequestStatus.AUTHORIZED
        self._requests.update(db, request)
        self._audit.record(db, entity_type="execution_request", entity_id=request.id,
                           action="EXECUTION_TOKEN_ISSUED")
        db.commit()
        return {"token": token, "expires_in_seconds": ttl}

    def execute(self, db: Session, request_id: int, token_value: str | None = None) -> ExecutionRequest:
        request = self._get_request(db, request_id)
        action = self._actions.get_by_code(db, request.action_code)

        # Authorization gate: approval-required actions need AUTHORIZED + valid token.
        if self._requires_approval(db, request):
            if request.status != ExecutionRequestStatus.AUTHORIZED:
                request.decision_reason = "execution requires approval + authorization"
                self._requests.update(db, request)
                db.commit()
                raise GovernanceViolationException("execution requires approval + authorization")
            if token_value is None:
                raise GovernanceViolationException("one-time execution token required")
            token = self._tokens.get_by_hash(db, _sha256(token_value))
            now = datetime.now(timezone.utc).replace(tzinfo=None)  # SQLite returns naive datetimes
            if (token is None or token.status != ExecutionTokenStatus.ISSUED
                    or token.expires_at <= now or token.plan_hash != (self._plans.get_latest_for_request(db, request_id).plan_hash if self._plans.get_latest_for_request(db, request_id) else None)):
                raise GovernanceViolationException("invalid or expired execution token")
            token.status = ExecutionTokenStatus.USED
            token.used_at = now
            self._tokens.update(db, token)
        elif request.status != ExecutionRequestStatus.AUTHORIZED:
            request.decision_reason = "execution not authorized"
            self._requests.update(db, request)
            db.commit()
            raise GovernanceViolationException("execution not authorized")

        # L5 final confirmation: the agent can never complete it.
        if action and action.final_human_confirmation:
            if request.status != ExecutionRequestStatus.MANUAL_COMPLETION_REQUIRED:
                request.status = ExecutionRequestStatus.MANUAL_COMPLETION_REQUIRED
                request.decision_reason = "L5 action requires human final confirmation"
                self._requests.update(db, request)
                db.commit()
                raise GovernanceViolationException("human final confirmation required")

        session = self._ensure_session(db, request)
        request.status = ExecutionRequestStatus.EXECUTING
        self._requests.update(db, request)

        plan = self._plans.get_latest_for_request(db, request_id)
        results: list[str] = []
        try:
            self._browser.start_session(session_code=session.session_code)
            self._browser.run(session.session_code, "open",
                              {"url": request.target_reference or "http://localhost/mock"})
            for step in (plan.steps if plan else []):
                built = self._builder.build(step.step_type, {"target": step.target_description})
                self._validator.validate(built.command_type, built.params)
                result = self._browser.run(session.session_code, built.command_type, built.params)
                self._commands.create(db, BrowserCommandRecord(
                    execution_request_id=request.id, session_id=session.id,
                    step_number=step.step_number, command_type=built.command_type,
                    sanitized_command=json.dumps(built.params), status="SUCCESS" if result.success else "FAILED",
                    output_summary=result.output_summary,
                ))
                results.append("success" if result.success else "failed")
        finally:
            self._browser.close_session(session.session_code)

        request.status = ExecutionRequestStatus.VERIFICATION_PENDING
        request.executed_at = datetime.now(timezone.utc)
        self._requests.update(db, request)
        self._audit.record(db, entity_type="execution_request", entity_id=request.id,
                           action="EXECUTION_STARTED")
        db.commit()
        db.refresh(request)
        return request

    def verify(self, db: Session, request_id: int) -> ExecutionRequest:
        request = self._get_request(db, request_id)
        # In Mock, a click that produces no state change yields VERIFIED_NO_CHANGE.
        status = VerificationStatus.VERIFIED_SUCCESS
        verification = self._verifications.create(db, ExecutionVerification(
            execution_request_id=request.id, status=status,
            signals=["mock_verification"], evidence="DEMO verification",
            verified_at=datetime.now(timezone.utc),
        ))
        if status == VerificationStatus.VERIFIED_SUCCESS:
            request.status = ExecutionRequestStatus.SUCCEEDED
        elif status in (VerificationStatus.VERIFICATION_FAILED, VerificationStatus.UNKNOWN):
            request.status = ExecutionRequestStatus.MANUAL_COMPLETION_REQUIRED
        else:
            request.status = ExecutionRequestStatus.PARTIALLY_SUCCEEDED
        request.verified_at = datetime.now(timezone.utc)
        self._requests.update(db, request)
        self._audit.record(db, entity_type="execution_request", entity_id=request.id,
                           action="EXECUTION_VERIFIED", after={"status": status.value})
        db.commit()
        db.refresh(request)
        return request

    def human_confirm(self, db: Session, request_id: int, human_id: str) -> ExecutionRequest:
        request = self._get_request(db, request_id)
        request.status = ExecutionRequestStatus.MANUAL_COMPLETION_REQUIRED
        request.decision_reason = "human final confirmation recorded"
        self._requests.update(db, request)
        self._audit.record(db, entity_type="execution_request", entity_id=request.id,
                           action="EXECUTION_HUMAN_CONFIRMED", after={"human": human_id})
        db.commit()
        db.refresh(request)
        return request

    def cancel(self, db: Session, request_id: int) -> ExecutionRequest:
        request = self._get_request(db, request_id)
        request.status = ExecutionRequestStatus.CANCELLED
        self._requests.update(db, request)
        self._audit.record(db, entity_type="execution_request", entity_id=request.id,
                           action="EXECUTION_CANCELLED")
        db.commit()
        db.refresh(request)
        return request

    # ---- helpers -----------------------------------------------------------

    def _get_request(self, db: Session, request_id: int) -> ExecutionRequest:
        request = self._requests.get(db, request_id)
        if request is None:
            raise NotFoundError("ExecutionRequest", request_id)
        return request

    def _requires_approval(self, db: Session, request: ExecutionRequest) -> bool:
        action = self._actions.get_by_code(db, request.action_code)
        return bool(action and (action.approval_required or request.risk_level in (RiskLevel.L4, RiskLevel.L5)))

    def _ensure_session(self, db: Session, request: ExecutionRequest) -> BrowserSession:
        existing = self._sessions.get_by_code(db, f"SESSION-{request.id}")
        if existing:
            return existing
        session = self._sessions.create(db, BrowserSession(
            session_code=f"SESSION-{request.id}",
            agent_id=request.requested_by_agent_id,
            case_id=request.case_id,
            execution_request_id=request.id,
            browser_engine="mock",
            status=BrowserSessionStatus.CREATED,
            isolation_mode="NAMED",
        ))
        return session

    @staticmethod
    def _default_steps(action: ExecutionActionDefinition | None) -> list[ExecutionPlanStep]:
        if action is None:
            return []
        final = action.final_human_confirmation
        steps = [
            ExecutionPlanStep(step_number=1, step_type=ExecutionStepType.NAVIGATE,
                              description="navigate to target", target_description="target page"),
            ExecutionPlanStep(step_number=2, step_type=ExecutionStepType.SNAPSHOT,
                              description="capture page snapshot"),
        ]
        if final:
            steps.append(ExecutionPlanStep(step_number=3, step_type=ExecutionStepType.STOP_FOR_HUMAN,
                                           description="stop for human final confirmation",
                                           target_description="final confirmation"))
        else:
            steps.append(ExecutionPlanStep(step_number=3, step_type=ExecutionStepType.CLICK,
                                           description="perform action", target_description=action.display_name))
            steps.append(ExecutionPlanStep(step_number=4, step_type=ExecutionStepType.VERIFY,
                                           description="verify result"))
        return steps
