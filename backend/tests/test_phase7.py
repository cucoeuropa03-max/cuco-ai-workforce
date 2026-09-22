"""Phase 7 Cumora Agent Office + Dashboard tests."""
import pytest
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.integrations.cumora.base_client import CumoraClient, DisabledCumoraClient
from app.integrations.cumora.exceptions import CumoraUnavailableError
from app.integrations.cumora.factory import get_cumora_client
from app.integrations.cumora.mock_client import MockCumoraClient
from app.integrations.cumora.webhook import verify_signature, verify_timestamp
from app.models.case import Case
from app.models.case_room import CaseRoom
from app.models.employee import Employee
from app.models.enums import (
    AgentMode, AgentStatus, CasePriority, CaseStatus, CaseType,
    NotificationSeverity, NotificationType, OutboxStatus, RiskLevel,
)
from app.models.permission import Permission
from app.repositories.integration_outbox_event import SQLAlchemyOutboxEventRepository
from app.services.agent_office_service import AgentOfficeService
from app.services.audit import AuditService
from app.services.dashboard_service import DashboardQueryService
from app.services.errors import GovernanceViolationException
from app.services.notification_service import NotificationService
from app.services.outbox_engine import OutboxEngine
from app.services.search_service import AgentOfficeSearchService


class FailingCumoraClient(MockCumoraClient):
    def create_case_room(self, request):
        raise CumoraUnavailableError("Cumora down")


@pytest.fixture()
def office_org(db_engine):
    with Session(db_engine) as db:
        for c in ["CASE_VIEW", "CASE_CREATE", "CASE_ASSIGN", "TASK_CREATE", "APPROVAL_CREATE", "KNOWLEDGE_VIEW", "AUDIT_VIEW"]:
            db.add(Permission(permission_code=c, name=c, description=""))
        db.flush()
        perms = {p.permission_code: p for p in db.scalars(select(Permission))}

        def mk(code, name, dept):
            e = Employee(employee_code=code, name=name, department=dept,
                         status=AgentStatus.ACTIVE, mode=AgentMode.HUMAN_CONTROLLED, responsibilities=[], restrictions=[])
            db.add(e)
            db.flush()
            e.permissions = [perms["CASE_VIEW"], perms["KNOWLEDGE_VIEW"]]
            return e

        coo = mk("AGT-COO", "AI COO", "Operations")
        ret = mk("AGT-RET", "Return Agent", "Returns")
        rfd = mk("AGT-RFD", "Refund Agent", "Refunds")
        db.flush()

        def mk_case(ct, idx, agent):
            c = Case(case_number=f"TMP-{ct.value}-{idx}", title=f"{ct.value} case", platform="Miravia",
                     case_type=ct, risk_level=RiskLevel.L2, status=CaseStatus.ASSIGNED, priority=CasePriority.NORMAL,
                     assigned_agent=agent)
            db.add(c)
            db.flush()
            return c

        ret_case = mk_case(CaseType.RETURN, 1, "AGT-RET")
        rfd_case = mk_case(CaseType.REFUND, 2, "AGT-RFD")
        db.commit()
        return {"coo": coo.id, "ret": ret.id, "rfd": rfd.id, "ret_case": ret_case.id, "rfd_case": rfd_case.id}


# ---- adapter ---------------------------------------------------------------

def test_mock_health_ok():
    assert get_cumora_client().health_check().available is True


def test_factory_disabled(monkeypatch):
    monkeypatch.setattr(settings, "CUMORA_MODE", "DISABLED")
    assert isinstance(get_cumora_client(), DisabledCumoraClient)


def test_mock_list_channels():
    assert len(get_cumora_client().list_channels()) == 7


# ---- outbox -----------------------------------------------------------------

def test_case_create_produces_outbox_event(db_engine, office_org):
    with Session(db_engine) as db:
        room = AgentOfficeService(client=MockCumoraClient()).create_case_room(db, office_org["ret_case"])
        assert room.room_code.startswith("CASE-")
        events, total = SQLAlchemyOutboxEventRepository().list(db, skip=0, limit=50, status=None)
        assert total == 1
        assert events[0].event_type == "case_room_create"


def test_outbox_process_creates_room_success(db_engine, office_org):
    with Session(db_engine) as db:
        AgentOfficeService(client=MockCumoraClient()).create_case_room(db, office_org["ret_case"])
        n = OutboxEngine().process_due(db, MockCumoraClient())
        assert n == 1
        events, _ = SQLAlchemyOutboxEventRepository().list(db, skip=0, limit=50, status=OutboxStatus.SUCCEEDED)
        assert len(events) == 1


def test_room_creation_idempotent(db_engine, office_org):
    with Session(db_engine) as db:
        svc = AgentOfficeService(client=MockCumoraClient())
        r1 = svc.create_case_room(db, office_org["ret_case"])
        r2 = svc.create_case_room(db, office_org["ret_case"])
        assert r1.id == r2.id
        events, total = SQLAlchemyOutboxEventRepository().list(db, skip=0, limit=50, status=None)
        assert total == 1


def test_cumora_failure_does_not_block_case(db_engine, office_org):
    with Session(db_engine) as db:
        svc = AgentOfficeService(client=FailingCumoraClient())
        room = svc.create_case_room(db, office_org["ret_case"])  # room still created
        assert room is not None
        OutboxEngine().process_due(db, FailingCumoraClient())
        events, _ = SQLAlchemyOutboxEventRepository().list(db, skip=0, limit=50, status=OutboxStatus.FAILED)
        assert len(events) == 1


def test_dead_letter_after_max_attempts(db_engine, office_org):
    with Session(db_engine) as db:
        svc = AgentOfficeService(client=FailingCumoraClient())
        svc.create_case_room(db, office_org["ret_case"])
        events, _ = SQLAlchemyOutboxEventRepository().list(db, skip=0, limit=50, status=None)
        event = events[0]
        engine = OutboxEngine()
        for _ in range(5):
            engine.process(db, event, FailingCumoraClient())
        db.commit()
        db.refresh(event)
        assert event.status == OutboxStatus.DEAD_LETTER
        assert event.attempt_count == 5


def test_human_retry_dead_letter(db_engine, office_org):
    with Session(db_engine) as db:
        svc = AgentOfficeService(client=FailingCumoraClient())
        svc.create_case_room(db, office_org["ret_case"])
        events, _ = SQLAlchemyOutboxEventRepository().list(db, skip=0, limit=50, status=None)
        event = events[0]
        engine = OutboxEngine()
        for _ in range(5):
            engine.process(db, event, FailingCumoraClient())
        db.commit()
        db.refresh(event)
        retried = engine.retry(db, event.id)
        assert retried.status == OutboxStatus.PENDING
        audit, _ = AuditService().list(db, entity_type="integration_outbox_event", entity_id=event.id, skip=0, limit=50)
        assert any(a.action == "OUTBOX_EVENT_RETRIED" for a in audit)


# ---- room permissions -------------------------------------------------------

def test_return_agent_cannot_access_refund_room(db_engine, office_org):
    with Session(db_engine) as db:
        svc = AgentOfficeService(client=MockCumoraClient())
        svc.create_case_room(db, office_org["ret_case"])
        rfd_room = svc.create_case_room(db, office_org["rfd_case"])
        assert svc.can_access_room(db, "AGT-RET", rfd_room) is False
        assert svc.can_access_room(db, "AGT-COO", rfd_room) is True
        with pytest.raises(GovernanceViolationException):
            svc.assert_can_access(db, "AGT-RET", rfd_room)


def test_case_close_sets_room_read_only(db_engine, office_org):
    with Session(db_engine) as db:
        svc = AgentOfficeService(client=MockCumoraClient())
        room = svc.create_case_room(db, office_org["ret_case"])
        room = svc.set_read_only(db, room.id)
        assert room.status.value == "READ_ONLY"


# ---- webhook ----------------------------------------------------------------

def test_webhook_signature_valid():
    secret = "s3cret"
    body = b'{"event_id":"e1"}'
    import hashlib
    import hmac
    sig = hmac.new(secret.encode(), body, hashlib.sha256).hexdigest()
    assert verify_signature(body, sig, secret) is True
    assert verify_signature(body, "bad", secret) is False


def test_webhook_timestamp_stale():
    import time
    assert verify_timestamp(int(time.time()), int(time.time()), 300) is True
    assert verify_timestamp(int(time.time()) - 99999, int(time.time()), 300) is False


# ---- notification / search / dashboard -------------------------------------

def test_notification_created(db_engine, office_org):
    with Session(db_engine) as db:
        n = NotificationService().create(
            db, recipient_agent_id=office_org["ret"], notification_type=NotificationType.CASE_ASSIGNED,
            severity=NotificationSeverity.HIGH, title="Assigned", message="Case assigned")
        assert n.notification_code.startswith("NTF-")


def test_search_filters_by_permission(db_engine, office_org):
    with Session(db_engine) as db:
        results = AgentOfficeSearchService().search(db, "TMP", "AGT-RET")
        kinds = {r["kind"] for r in results}
        assert "case" in kinds
        # a refund agent searching should not see the return case
        for r in results:
            if r["kind"] == "case":
                assert r["title"].startswith("TMP-RETURN")


def test_dashboard_metrics_from_db(db_engine, office_org):
    with Session(db_engine) as db:
        result = DashboardQueryService().executive(db)
        assert "metrics" in result
        assert "as_of" in result
        # every metric has the required fields
        for m in result["metrics"]:
            assert "metric_code" in m and "data_source" in m and "as_of" in m


def test_integration_health_separates_status():
    result = DashboardQueryService().integration_health()
    assert "business_system" in result and "knowledge" in result and "collaboration" in result


def test_api_key_not_in_response(client, office_org):
    resp = client.get("/api/v1/integrations/cumora/health")
    assert resp.status_code == 200
    assert "api_key" not in resp.text.lower()


def test_dashboard_endpoint_smoke(client, office_org):
    assert client.get("/api/v1/dashboard/executive").status_code == 200
    assert client.get("/api/v1/dashboard/integration-health").status_code == 200
    assert client.get("/api/v1/agent-office/rooms").status_code == 200
    assert client.get("/api/v1/integration-outbox").status_code == 200
