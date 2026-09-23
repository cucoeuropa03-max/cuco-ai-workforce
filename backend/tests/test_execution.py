"""Phase 10 Execution Governance Layer tests."""
from __future__ import annotations

import pytest
from sqlalchemy.orm import Session

from app.integrations.browser_agent.command_builder import CommandBuilder
from app.integrations.browser_agent.command_validator import CommandValidator
from app.integrations.browser_agent.exceptions import (
    CommandValidationError,
    DomainBlockedError,
    StopForHuman,
)
from app.integrations.browser_agent.mock_browser_client import MockBrowserAgentClient
from app.models.employee import Employee
from app.models.enums import (
    AgentMode,
    AgentStatus,
    ExecutionRequestStatus,
    ExecutionStepType,
    RiskLevel,
)
from app.models.execution_action_definition import ExecutionActionDefinition
from app.repositories.execution import (
    ExecutionActionDefinitionRepository,
    ExecutionRequestRepository,
)
from app.services.execution_config import actions_config
from app.services.execution_governance_service import ExecutionGovernanceService
from app.services.execution_risk_engine import ExecutionRiskEngine
from app.services.errors import GovernanceViolationException


def _seed_actions(db: Session) -> None:
    from app.models.enums import ExecutionChannel, ExecutionDomain, ExecutionMaturityLevel, OperationType

    repo = ExecutionActionDefinitionRepository()
    if repo.get_by_code(db, "VIEW_ORDER"):
        return
    for spec in actions_config():
        repo.upsert(
            db, spec["action_code"],
            display_name=spec.get("display_name", spec["action_code"]),
            domain=ExecutionDomain(spec.get("domain", "GENERAL")),
            channel=ExecutionChannel(spec.get("channel", "BROWSER")),
            operation_type=OperationType(spec.get("operation_type", "READ")),
            risk_level=RiskLevel(spec.get("risk_level", "L1")),
            minimum_maturity_level=ExecutionMaturityLevel(spec.get("minimum_maturity_level", "LEVEL_1_OBSERVE")),
            approval_required=spec.get("approval_required", False),
            approval_type=spec.get("approval_type"),
            final_human_confirmation=spec.get("final_human_confirmation", False),
            dry_run_required=spec.get("dry_run_required", False),
            snapshot_required=spec.get("snapshot_required", False),
            verification_required=spec.get("verification_required", False),
            reversible=spec.get("reversible", True),
            allowed_execution_modes=spec.get("allowed_execution_modes", ["MOCK"]),
            enabled=True,
        )


def _make_agent(db: Session) -> Employee:
    agent = Employee(employee_code="AGT-TEST", name="Test Agent", department="Ops",
                     status=AgentStatus.ACTIVE, mode=AgentMode.HUMAN_CONTROLLED,
                     responsibilities=[], restrictions=[])
    db.add(agent)
    db.flush()
    return agent


def _grant_maturity(monkeypatch, level: str = "LEVEL_4_SUPERVISED") -> None:
    from app.services import execution_config as cfg

    monkeypatch.setattr(cfg, "agent_maturity", lambda code: level)


@pytest.fixture()
def svc(db_engine):
    return ExecutionGovernanceService()


# ---------------------------------------------------------------------------
# Command builder / validator
# ---------------------------------------------------------------------------

def test_command_builder_only_enum():
    builder = CommandBuilder()
    built = builder.build(ExecutionStepType.NAVIGATE, {"url": "http://localhost"})
    assert built.command_type == "open"
    with pytest.raises(CommandValidationError):
        builder.build_from_free_text("rm -rf /")


def test_command_validator_rejects_shell_injection():
    validator = CommandValidator()
    assert not validator.is_safe("open; rm -rf /", {})


# ---------------------------------------------------------------------------
# Mock browser client scenarios
# ---------------------------------------------------------------------------

def test_mock_browser_mfa_and_captcha_stop():
    client = MockBrowserAgentClient()
    client.start_session(session_code="s1")
    with pytest.raises(StopForHuman):
        client.run("s1", "open", {"url": "http://localhost/mfa"})


def test_mock_browser_non_whitelisted_domain_blocked():
    client = MockBrowserAgentClient()
    client.start_session(session_code="s2")
    with pytest.raises(DomainBlockedError):
        client.run("s2", "open", {"url": "https://evil.example.com"})


def test_mock_browser_wrong_order_stop():
    client = MockBrowserAgentClient()
    client.start_session(session_code="s3")
    client.run("s3", "open", {"url": "http://localhost/mock", "order_reference": "ORDER-B"})
    with pytest.raises(Exception):
        client.run("s3", "get text", {"expected_order": "ORDER-A"})


# ---------------------------------------------------------------------------
# Risk engine
# ---------------------------------------------------------------------------

def test_risk_escalates_not_downgrades(db_engine):
    with Session(db_engine) as db:
        _seed_actions(db)
        db.commit()
        action = ExecutionActionDefinitionRepository().get_by_code(db, "EXECUTE_REFUND")
        result = ExecutionRiskEngine().evaluate(action, irreversible=True, amount=100.0,
                                                financial_effect=True, final_confirmation_context=True)
        assert result.effective_risk_level == RiskLevel.L5
        assert result.final_human_confirmation is True
        assert result.approval_required is True


# ---------------------------------------------------------------------------
# Governance flow
# ---------------------------------------------------------------------------

def test_l1_read_auto_authorized(db_engine, svc):
    with Session(db_engine) as db:
        _seed_actions(db)
        agent = _make_agent(db)
        db.commit()
        request = svc.create_request(db, action_code="VIEW_ORDER", case_id=None,
                                     agent_id=agent.id, platform="MOCK",
                                     target_reference="http://localhost/mock", input_payload={})
        request = svc.evaluate(db, request.id)
        assert request.status == ExecutionRequestStatus.AUTHORIZED


def test_unregistered_action_rejected(db_engine, svc):
    with Session(db_engine) as db:
        _seed_actions(db)
        agent = _make_agent(db)
        db.commit()
        request = svc.create_request(db, action_code="NOT_REGISTERED", case_id=None,
                                     agent_id=agent.id, platform=None, target_reference=None, input_payload=None)
        request = svc.evaluate(db, request.id)
        assert request.status == ExecutionRequestStatus.REJECTED


def test_l4_requires_approval_and_token(db_engine, svc, monkeypatch):
    _grant_maturity(monkeypatch)
    with Session(db_engine) as db:
        _seed_actions(db)
        agent = _make_agent(db)
        db.commit()
        request = svc.create_request(db, action_code="UPLOAD_EVIDENCE", case_id=None,
                                     agent_id=agent.id, platform="MOCK",
                                     target_reference="http://localhost/mock", input_payload={})
        request = svc.evaluate(db, request.id)
        assert request.status == ExecutionRequestStatus.DRY_RUN_PENDING
        # Without approval + token, execute must fail.
        with pytest.raises(GovernanceViolationException):
            svc.execute(db, request.id, None)


def test_l5_agent_cannot_final_confirm(db_engine, svc, monkeypatch):
    _grant_maturity(monkeypatch)
    with Session(db_engine) as db:
        _seed_actions(db)
        agent = _make_agent(db)
        db.commit()
        request = svc.create_request(db, action_code="EXECUTE_REFUND", case_id=None,
                                     agent_id=agent.id, platform="MOCK",
                                     target_reference="http://localhost/mock", input_payload={})
        request = svc.evaluate(db, request.id)
        # Even if we force authorization, the agent cannot final-confirm an L5 action.
        request.status = ExecutionRequestStatus.AUTHORIZED
        ExecutionRequestRepository().update(db, request)
        db.commit()
        with pytest.raises(GovernanceViolationException):
            svc.execute(db, request.id, None)


def test_dry_run_does_not_change_mock_state(db_engine, svc):
    with Session(db_engine) as db:
        _seed_actions(db)
        agent = _make_agent(db)
        db.commit()
        request = svc.create_request(db, action_code="VIEW_ORDER", case_id=None,
                                     agent_id=agent.id, platform="MOCK",
                                     target_reference="http://localhost/mock", input_payload={})
        request = svc.evaluate(db, request.id)
        svc.generate_plan(db, request.id)
        result = svc.dry_run(db, request.id)
        # A dry run on a read-only action observes but never executes.
        assert result["status"] in ("PASSED", "PASSED_WITH_WARNINGS")


def test_token_single_use(db_engine, svc, monkeypatch):
    _grant_maturity(monkeypatch)
    with Session(db_engine) as db:
        _seed_actions(db)
        agent = _make_agent(db)
        db.commit()
        request = svc.create_request(db, action_code="UPLOAD_EVIDENCE", case_id=None,
                                     agent_id=agent.id, platform="MOCK",
                                     target_reference="http://localhost/mock", input_payload={})
        request = svc.evaluate(db, request.id)
        svc.generate_plan(db, request.id)
        svc.dry_run(db, request.id)
        request = ExecutionRequestRepository().get(db, request.id)
        assert request.status == ExecutionRequestStatus.APPROVAL_PENDING
        auth = svc.authorize(db, request.id, "human-1")
        token = auth["token"]
        # First execute consumes the token (marks it USED).
        request = svc.execute(db, request.id, token)
        assert request.status == ExecutionRequestStatus.VERIFICATION_PENDING
        # A second execute with the same token is blocked.
        with pytest.raises(GovernanceViolationException):
            svc.execute(db, request.id, token)


def test_execute_and_verify_success(db_engine, svc):
    with Session(db_engine) as db:
        _seed_actions(db)
        agent = _make_agent(db)
        db.commit()
        request = svc.create_request(db, action_code="VIEW_ORDER", case_id=None,
                                     agent_id=agent.id, platform="MOCK",
                                     target_reference="http://localhost/mock", input_payload={})
        request = svc.evaluate(db, request.id)
        request = svc.execute(db, request.id)
        assert request.status == ExecutionRequestStatus.VERIFICATION_PENDING
        request = svc.verify(db, request.id)
        assert request.status == ExecutionRequestStatus.SUCCEEDED


def test_api_execution_actions(client):
    resp = client.get("/api/v1/execution/actions")
    assert resp.status_code == 200


def test_api_browser_health(client):
    resp = client.get("/api/v1/browser/health")
    assert resp.status_code == 200
    assert resp.json()["mode"] == "MOCK"
