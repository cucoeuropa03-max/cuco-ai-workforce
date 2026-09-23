"""Phase 11 Marketplace Interaction Layer tests."""
from __future__ import annotations

from sqlalchemy.orm import Session

from app.models.employee import Employee
from app.models.enums import (
    AgentMode,
    AgentStatus,
    ExecutionRequestStatus,
    MarketplaceChangeType,
    MarketplacePlatform,
)
from app.repositories.marketplace import (
    MarketplaceChangeEventRepository,
    MarketplaceProfileRepository,
    MarketplaceSkillRepository,
)
from app.repositories.execution import ExecutionActionDefinitionRepository
from app.services.execution_config import actions_config
from app.services.marketplace_service import MarketplaceInteractionService, _marketplace_config
from app.models.enums import ExecutionChannel, ExecutionDomain, ExecutionMaturityLevel, OperationType, RiskLevel


def _seed(db: Session) -> None:
    # Seed execution actions + marketplace profiles + skills.
    action_repo = ExecutionActionDefinitionRepository()
    if action_repo.get_by_code(db, "VIEW_ORDER") is None:
        for spec in actions_config():
            action_repo.upsert(
                db, spec["action_code"], display_name=spec.get("display_name", ""),
                domain=ExecutionDomain(spec.get("domain", "GENERAL")),
                channel=ExecutionChannel(spec.get("channel", "BROWSER")),
                operation_type=OperationType(spec.get("operation_type", "READ")),
                risk_level=RiskLevel(spec.get("risk_level", "L1")),
                minimum_maturity_level=ExecutionMaturityLevel(spec.get("minimum_maturity_level", "LEVEL_1_OBSERVE")),
                approval_required=spec.get("approval_required", False),
                final_human_confirmation=spec.get("final_human_confirmation", False),
                dry_run_required=spec.get("dry_run_required", False),
                reversible=spec.get("reversible", True),
                enabled=True,
            )
    profile_repo = MarketplaceProfileRepository()
    for spec in _marketplace_config().get("profiles", []):
        profile_repo.upsert(db, spec["profile_code"],
                            platform=MarketplacePlatform(spec["platform"]),
                            allowed_actions=spec.get("allowed_actions"),
                            allowed_domains=spec.get("allowed_domains"),
                            status=spec.get("status", "ACTIVE"))
    skill_repo = MarketplaceSkillRepository()
    for spec in _marketplace_config().get("skills", []):
        skill_repo.upsert(db, spec["skill_code"],
                          platform=MarketplacePlatform(spec["platform"]),
                          domain=spec.get("domain", "ORDER"),
                          action_code=spec["action_code"],
                          description=spec.get("description"),
                          enabled=True)


def _make_agent(db: Session) -> Employee:
    agent = Employee(employee_code="AGT-TEST", name="Test Agent", department="Ops",
                     status=AgentStatus.ACTIVE, mode=AgentMode.HUMAN_CONTROLLED,
                     responsibilities=[], restrictions=[])
    db.add(agent)
    db.flush()
    return agent


def test_profiles_seeded(db_engine):
    with Session(db_engine) as db:
        _seed(db)
        db.commit()
        profiles = MarketplaceProfileRepository().list(db)
        codes = {p.profile_code for p in profiles}
        assert "MIRAVIA_MAIN" in codes
        assert "ALIEXPRESS_MAIN" in codes


def test_skills_mapped_to_actions(db_engine):
    with Session(db_engine) as db:
        _seed(db)
        db.commit()
        skills = MarketplaceSkillRepository().list(db)
        assert len(skills) >= 18
        for s in skills:
            assert s.action_code


def test_skill_invocation_routes_through_governance(db_engine):
    with Session(db_engine) as db:
        _seed(db)
        agent = _make_agent(db)
        db.commit()
        result = MarketplaceInteractionService().invoke_skill(
            db, skill_code="MIRAVIA_SEARCH_ORDER", case_id=None, agent_id=agent.id,
            target_reference="http://localhost/mock",
        )
        # L1 read action is authorized (no approval needed) — but never directly executed.
        assert result["status"] == ExecutionRequestStatus.AUTHORIZED.value
        assert result["execution_request_id"] is not None


def test_governance_blocks_l4_skill_without_approval(db_engine):
    with Session(db_engine) as db:
        _seed(db)
        agent = _make_agent(db)
        db.commit()
        # UPLOAD_EVIDENCE (L4) via a skill goes to DRY_RUN_PENDING, not direct execution.
        result = MarketplaceInteractionService().invoke_skill(
            db, skill_code="MIRAVIA_UPLOAD_EVIDENCE", case_id=None, agent_id=agent.id,
            target_reference="http://localhost/mock",
        )
        assert result["status"] != ExecutionRequestStatus.SUCCEEDED.value


def test_change_detection_records_event(db_engine):
    with Session(db_engine) as db:
        _seed(db)
        db.commit()
        event = MarketplaceInteractionService().record_change(
            db, platform=MarketplacePlatform.MIRAVIA,
            change_type=MarketplaceChangeType.MISSING_BUTTON,
            description="Submit button missing", page_url="http://localhost/mock",
        )
        assert event.id is not None
        events = MarketplaceChangeEventRepository().list(db)
        assert any(e.change_type == MarketplaceChangeType.MISSING_BUTTON for e in events)


def test_health(db_engine):
    with Session(db_engine) as db:
        _seed(db)
        db.commit()
        health = MarketplaceInteractionService().health(db)
        assert len(health["profiles"]) == 2


def test_api_marketplace_skills(client):
    resp = client.get("/api/v1/marketplace/skills")
    assert resp.status_code == 200


def test_api_marketplace_dashboard(client):
    resp = client.get("/api/v1/marketplace/dashboard")
    assert resp.status_code == 200
