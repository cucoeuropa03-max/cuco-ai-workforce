"""Unit tests for the WeKnora integration layer (mock client, mapper, factory)."""
import pytest

from app.core.config import settings
from app.integrations.weknora.base_client import DisabledWeKnoraClient
from app.integrations.weknora.exceptions import WeKnoraUnavailableError
from app.integrations.weknora.factory import get_weknora_client
from app.integrations.weknora.mapper import content_hash, map_raw_hit
from app.integrations.weknora.mock_client import MockWeKnoraClient
from app.integrations.weknora.models import (
    DraftRequest,
    PublishRequest,
    SearchRequest,
)
from app.models.enums import KnowledgeStatus


def test_mapper_missing_fields_map_to_unknown():
    hit = map_raw_hit({"knowledge_id": "K1", "title": "T"})
    assert hit.status == KnowledgeStatus.UNKNOWN
    assert hit.version is None
    assert hit.scope_code is None
    assert hit.quoted_text == ""


def test_mapper_maps_status_case_insensitive():
    hit = map_raw_hit(
        {"knowledge_id": "K1", "title": "T", "status": "approved", "version": "v2"}
    )
    assert hit.status == KnowledgeStatus.APPROVED
    assert hit.version == "v2"


def test_content_hash_is_stable():
    assert content_hash("abc") == content_hash("abc")
    assert content_hash("abc") != content_hash("abd")
    assert len(content_hash("abc")) == 64


def test_mock_health_ok():
    status = MockWeKnoraClient().health_check()
    assert status.available is True
    assert status.healthy is True
    assert status.mode == "MOCK"


def test_mock_list_knowledge_bases():
    kbs = MockWeKnoraClient().list_knowledge_bases()
    assert len(kbs) == 14
    assert {kb.scope_code for kb in kbs} == {
        "CUCO-SOP", "CUCO-MIRAVIA-RULES", "CUCO-ALIEXPRESS-RULES", "CUCO-RETURNS",
        "CUCO-REFUNDS", "CUCO-DISPUTES", "CUCO-APPROVAL-POLICIES", "CUCO-RISK-POLICIES",
        "CUCO-APPROVED-CASES", "CUCO-LESSONS",
        "CUCO-CS-SOP", "CUCO-CS-POLICIES", "CUCO-CS-TEMPLATES", "CUCO-CS-PRODUCTS",
    }


def test_mock_search_returns_approved_hits():
    resp = MockWeKnoraClient().search_knowledge(SearchRequest(query="return policy"))
    assert resp.total >= 1
    assert all(h.status == KnowledgeStatus.APPROVED for h in resp.hits)


def test_mock_search_empty():
    resp = MockWeKnoraClient().search_knowledge(SearchRequest(query="EMPTY"))
    assert resp.total == 0


def test_mock_search_conflict():
    resp = MockWeKnoraClient().search_knowledge(SearchRequest(query="CONFLICT"))
    assert resp.total == 2
    assert all(h.conflicting for h in resp.hits)


def test_mock_search_under_review():
    resp = MockWeKnoraClient().search_knowledge(SearchRequest(query="UNDERREVIEW"))
    assert all(h.status == KnowledgeStatus.UNDER_REVIEW for h in resp.hits)


def test_mock_search_no_version():
    resp = MockWeKnoraClient().search_knowledge(SearchRequest(query="NOVERSION"))
    assert resp.hits[0].version is None


def test_mock_timeout_raises():
    with pytest.raises(WeKnoraUnavailableError):
        MockWeKnoraClient().search_knowledge(SearchRequest(query="TIMEOUT"))


def test_mock_unavailable_raises():
    with pytest.raises(WeKnoraUnavailableError):
        MockWeKnoraClient().search_knowledge(SearchRequest(query="UNAVAILABLE"))


def test_mock_publish_succeeds_and_is_idempotent():
    client = MockWeKnoraClient()
    req = PublishRequest(
        target_scope_code="CUCO-LESSONS", title="Lesson", content="body",
        payload_hash="hash-1",
    )
    first = client.publish_approved_knowledge(req)
    second = client.publish_approved_knowledge(req)
    assert first.status == "SUCCEEDED"
    assert first.operation_id == second.operation_id
    assert first.external_knowledge_id == second.external_knowledge_id


def test_mock_publish_failure():
    client = MockWeKnoraClient()
    req = PublishRequest(
        target_scope_code="CUCO-LESSONS", title="Lesson", content="FAIL here",
        payload_hash="hash-2",
    )
    result = client.publish_approved_knowledge(req)
    assert result.status == "FAILED"


def test_mock_draft_failure():
    client = MockWeKnoraClient()
    result = client.create_knowledge_draft(
        DraftRequest(
            target_scope_code="CUCO-LESSONS", title="Draft", content="FAIL",
            payload_hash="hash-3",
        )
    )
    assert result.status == "FAILED"


def test_factory_returns_mock_by_default():
    assert isinstance(get_weknora_client(), MockWeKnoraClient)


def test_factory_returns_disabled(monkeypatch):
    monkeypatch.setattr(settings, "WEKNORA_MODE", "DISABLED")
    assert isinstance(get_weknora_client(), DisabledWeKnoraClient)


def test_disabled_client_degrades():
    client = DisabledWeKnoraClient()
    assert client.health_check().available is False
    with pytest.raises(WeKnoraUnavailableError):
        client.search_knowledge(SearchRequest(query="anything"))
