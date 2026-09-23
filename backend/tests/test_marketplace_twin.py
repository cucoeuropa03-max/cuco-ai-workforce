"""Phase 11 (twin/event-bus/selector/session/evidence/file) tests."""
from __future__ import annotations

from sqlalchemy.orm import Session

from app.models.enums import (
    MarketplaceEnvironment,
    MarketplaceEventType,
    MarketplacePlatform,
    MarketplaceStateKind,
)
from app.repositories.marketplace import (
    MarketplaceEventRepository,
    MarketplaceSelectorRepository,
    MarketplaceStateRepository,
)
from app.services.marketplace_twin import (
    MarketplaceEventBus,
    MarketplaceTwinService,
    SelectorRegistryService,
    environment,
)
from app.services.marketplace_ops import (
    EvidenceCollector,
    FileExchangeService,
    SessionPoolService,
)


def test_twin_refresh_and_read(db_engine):
    with Session(db_engine) as db:
        twin = MarketplaceTwinService()
        twin.refresh(db, platform=MarketplacePlatform.MIRAVIA,
                     state_kind=MarketplaceStateKind.ORDER, reference="ORDER-1",
                     status="SHIPPED", payload={"amount": "10.00"})
        state = twin.read(db, MarketplacePlatform.MIRAVIA, MarketplaceStateKind.ORDER, "ORDER-1")
        assert state is not None
        assert state.status == "SHIPPED"
        assert state.payload == {"amount": "10.00"}


def test_event_bus_updates_twin(db_engine):
    with Session(db_engine) as db:
        bus = MarketplaceEventBus()
        bus.publish(db, event_type=MarketplaceEventType.ORDER_CREATED,
                    platform=MarketplacePlatform.ALIEXPRESS,
                    aggregate_type="order", aggregate_id="ORDER-9",
                    payload={"amount": "20.00"})
        twin = MarketplaceTwinService()
        state = twin.read(db, MarketplacePlatform.ALIEXPRESS, MarketplaceStateKind.ORDER, "ORDER-9")
        assert state is not None
        assert state.status == "CREATED"
        events = MarketplaceEventRepository().list(db)
        assert events and events[0].processed is True


def test_selector_registry_register_and_verify(db_engine):
    with Session(db_engine) as db:
        service = SelectorRegistryService()
        count = service.register_all(db)
        assert count >= 8
        result = service.verify(db, platform="MIRAVIA", page="ORDER_DETAIL",
                                selector_key="order_reference", found=False)
        assert result["verified"] is False
        assert result["status"] == "FAILED"


def test_session_pool_named_session(db_engine):
    with Session(db_engine) as db:
        session = SessionPoolService().create_session(
            db, platform="MIRAVIA", agent_id=None, case_id=None)
        assert session.session_code.startswith("SESS-miravia-")
        assert session.isolation_mode == "NAMED"


def test_evidence_collector(db_engine):
    with Session(db_engine) as db:
        artifact = EvidenceCollector().collect(
            db, request_id=None, artifact_type="SCREENSHOT",
            reference="screenshot-1.png", content_hash="abc123", mime_type="image/png")
        assert artifact.id is not None


def test_file_exchange_validate(db_engine):
    service = FileExchangeService()
    assert service.validate_import("evidence.pdf", "hash123")["valid"] is True
    assert service.validate_import("evil.exe", "hash123")["valid"] is False
    assert service.validate_import("evidence.pdf", None)["valid"] is False


def test_environment_default_mock():
    assert environment() == MarketplaceEnvironment.MOCK


def test_api_twin(client):
    resp = client.get("/api/v1/marketplace/twin")
    assert resp.status_code == 200
    assert isinstance(resp.json(), list)


def test_api_events(client):
    resp = client.get("/api/v1/marketplace/events")
    assert resp.status_code == 200


def test_api_selectors(client):
    resp = client.get("/api/v1/marketplace/selectors")
    assert resp.status_code == 200


def test_api_environment(client):
    resp = client.get("/api/v1/marketplace/environment")
    assert resp.status_code == 200
    assert resp.json()["environment"] == "MOCK"
