"""Mock WeKnora client — fixed, repeatable, DEMO-ONLY results.

Every result is deterministic and clearly marked as DEMO data, never production
knowledge. The 12 test scenarios from the spec are triggered by reserved
keywords in the query / write payload:

  EMPTY, CONFLICT, UNDERREVIEW, FORBIDDEN, TIMEOUT, UNAVAILABLE,
  DUPLICATE, NOVERSION, plus write-scenarios FAIL / idempotent retry.
"""
from __future__ import annotations

from app.integrations.weknora.base_client import WeKnoraClient
from app.integrations.weknora.exceptions import WeKnoraUnavailableError
from app.integrations.weknora.health import HealthStatus
from app.integrations.weknora.mapper import content_hash, map_raw_hit
from app.integrations.weknora.models import (
    DraftRequest,
    KnowledgeBase,
    KnowledgeItem,
    ManualKnowledgeRequest,
    OperationResult,
    OperationStatus,
    PublishRequest,
    SearchRequest,
    SearchResponse,
    SourceReference,
    Workspace,
)

_DEMO = "DEMO — NOT PRODUCTION KNOWLEDGE"


def _item(
    kid: str,
    scope: str,
    title: str,
    content: str,
    *,
    tags: list[str] | None = None,
    platform: str | None = None,
    case_type: str | None = None,
    language: str = "es",
    version: str | None = "v1",
    status: str = "APPROVED",
    score: float = 0.9,
    conflicting: bool = False,
) -> dict:
    return {
        "knowledge_id": kid,
        "knowledge_base_id": scope,
        "workspace_id": "MOCK-WORKSPACE",
        "title": title,
        "category": scope,
        "scope_code": scope,
        "platform": platform,
        "case_type": case_type,
        "language": language,
        "version": version,
        "status": status,
        "source_url": f"https://weknora.demo/knowledge/{kid}",
        "source_type": "mock",
        "tags": (tags or []) + [_DEMO],
        "content_hash": content_hash(content),
        "quoted_text": content,
        "relevance_score": score,
        "conflicting": conflicting,
    }


_MOCK_KNOWLEDGE: list[dict] = [
    _item("KN-RETURN-SOP", "CUCO-SOP", "Return handling SOP",
          "All returns follow the return handling SOP: verify the order, collect evidence, and submit a return approval.", tags=["return", "sop"], case_type="RETURN", score=0.95),
    _item("KN-REFUND-SOP", "CUCO-SOP", "Full refund SOP",
          "A full refund is issued when the item is proven defective or never delivered.", tags=["refund", "sop"], case_type="REFUND", score=0.93),
    _item("KN-PARTIAL-REFUND", "CUCO-REFUNDS", "Partial refund approval rule",
          "Partial refunds above EUR 50 require a REFUND_APPROVAL with risk assessment.", tags=["refund", "partial", "approval"], case_type="REFUND", score=0.9),
    _item("KN-MIRAVIA-RETURN", "CUCO-MIRAVIA-RULES", "Miravia return window",
          "Miravia returns must be filed within 30 days of delivery.", tags=["miravia", "return", "rule"], platform="Miravia", case_type="RETURN", score=0.88),
    _item("KN-ALIEXPRESS-DISPUTE", "CUCO-ALIEXPRESS-RULES", "AliExpress dispute rule",
          "AliExpress disputes require the buyer-protection deadline and tracking evidence.", tags=["aliexpress", "dispute", "rule"], platform="AliExpress", case_type="DISPUTE", score=0.86),
    _item("KN-DNR-EVIDENCE", "CUCO-RETURNS", "Delivered-but-not-received evidence checklist",
          "For 'signed but not received' claims collect: signature, POD photo, carrier confirmation.", tags=["return", "evidence", "dnr"], case_type="RETURN", score=0.85),
    _item("KN-CHARGEBACK-EVIDENCE", "CUCO-DISPUTES", "Chargeback evidence checklist",
          "Chargeback rebuttal requires: order proof, delivery proof, and communication log.", tags=["dispute", "chargeback", "evidence"], case_type="DISPUTE", score=0.84),
    _item("KN-HIGH-VALUE-RISK", "CUCO-RISK-POLICIES", "High-value product risk rule",
          "Products over EUR 300 are high-value and promote the approval risk to L4.", tags=["risk", "high-value", "fraud"], case_type="REFUND", score=0.82),
    _item("KN-KNOWLEDGE-APPROVAL", "CUCO-APPROVAL-POLICIES", "Knowledge Approval policy",
          "Every formal knowledge change requires an APPROVED KNOWLEDGE_APPROVAL decided by a human.", tags=["knowledge", "approval", "policy"], case_type="KNOWLEDGE", score=0.9),
    _item("KN-APPROVED-CASE-1", "CUCO-APPROVED-CASES", "Approved case sample: refund for damaged item",
          "Precedent: full refund approved for a damaged item with photo evidence (case CASE-2026-0001).", tags=["case", "refund", "precedent"], case_type="REFUND", score=0.8),
    _item("KN-LESSON-1", "CUCO-LESSONS", "Lesson: verify serial number on returns",
          "Lesson learned: always verify the serial number before approving a high-value return.", tags=["lesson", "return"], case_type="RETURN", score=0.78),

    # ---- Customer Service (AGT-CS) knowledge ------------------------------
    _item("KN-CS-ENTRY", "CUCO-CS-SOP", "Customer service global entry SOP",
          "Every customer message follows: intent classification, order verification, SOP routing, knowledge retrieval, reply draft, risk escalation, result record. Human-in-the-loop: AI drafts, a human approves before sending.",
          tags=["sop", "customer", "entry", "classification"], case_type="OTHER", platform="Miravia", score=0.95),
    _item("KN-CS-CORE", "CUCO-CS-SOP", "Customer service core principles",
          "Accuracy over speed; verify the order before replying; never fabricate delivery dates, parameters or policies; unknown info means 'need more info' or 'escalate', never guessing; money, tax, legal and disputes always escalate.",
          tags=["sop", "principles", "no-fabrication", "verify"], case_type="OTHER", platform="Miravia", score=0.93),
    _item("KN-CS-PRESALE", "CUCO-CS-SOP", "Pre-sale: product, compatibility, stock and price",
          "Answer only verified product specs, version, packaging, compatibility and warranty; report current visible stock and promo conditions without locking inventory, changing prices or promising restock dates.",
          tags=["presale", "producto", "stock", "precio", "compatibility"], case_type="OTHER", platform="Miravia", score=0.9),
    _item("KN-CS-ORDER", "CUCO-CS-SOP", "Order: status, modify, cancel and invoice",
          "Confirm the order belongs to the customer, then read payment, preparation and shipping status; order changes and cancellations are only suggested, never executed; invoices are queried, never re-issued or tax-advised.",
          tags=["order", "pedido", "cancelar", "factura", "invoice"], case_type="OTHER", platform="Miravia", score=0.9),
    _item("KN-CS-LOGISTICS", "CUCO-CS-SOP", "Logistics: tracking, delay and delivered-not-received",
          "Report carrier, tracking number and the latest timestamped event; never promise a delivery date; signed-but-not-received, lost or stolen shipments force escalation with signature/POD evidence.",
          tags=["logistics", "envio", "tracking", "retraso", "dnr"], case_type="OTHER", platform="Miravia", score=0.88),
    _item("KN-CS-AFTERSALES", "CUCO-CS-SOP", "After-sales: damage, fault, missing and warranty",
          "Collect outer packaging, logistics label and item photos/video in one request; for high-value items verify the serial number; output preliminary warranty eligibility only, never the final decision.",
          tags=["aftersales", "garantia", "defectuoso", "damaged", "warranty"], case_type="OTHER", platform="Miravia", score=0.87),
    _item("KN-CS-REFUND", "CUCO-CS-SOP", "Refund SOP",
          "Distinguish refund request from progress check; explain the process and collect reason/evidence; never approve, fix the amount or promise an arrival date — partial refunds and anomalies always escalate.",
          tags=["refund", "reembolso", "refund"], case_type="OTHER", platform="Miravia", score=0.86),
    _item("KN-CS-RETURN", "CUCO-CS-SOP", "Return SOP",
          "Check order, delivery date and platform return rules; collect reason and item/package photos; give a preliminary eligibility answer and next steps, never promise free return or full refund on unclear rules.",
          tags=["return", "devolucion", "return"], case_type="OTHER", platform="Miravia", score=0.85),
    _item("KN-CS-COMPLAINT", "CUCO-CS-SOP", "Complaint and negative-review risk SOP",
          "Acknowledge in neutral language, restate the facts, describe the verification action and the next update time; never argue or make review-withdrawal a condition; threats and negative-review risk escalate.",
          tags=["complaint", "queja", "reclamacion", "review"], case_type="OTHER", platform="Miravia", score=0.84),
    _item("KN-CS-DISPUTE", "CUCO-CS-SOP", "Dispute, chargeback and fraud SOP",
          "Record the platform deadline immediately, freeze normal replies, assemble evidence in time order and prepare a gap list and proposed stance; never auto-submit, admit liability, refund or accuse the customer — always escalate.",
          tags=["dispute", "chargeback", "fraude", "disputa"], case_type="DISPUTE", platform="Miravia", score=0.83),
    _item("KN-CS-COMPLIANCE", "CUCO-CS-SOP", "Compliance: tax, legal, safety and privacy SOP",
          "Only quote approved public wording; collect the minimum necessary information; never give tax/legal conclusions or send internal certificates or personal data — route to the specialist owner, escalate immediately for safety or breach.",
          tags=["compliance", "legal", "vat", "seguridad", "privacy"], case_type="OTHER", platform="Miravia", score=0.82),
    _item("KN-CS-ACCOUNT", "CUCO-CS-SOP", "Account: login, address, privacy and anomalies",
          "Only request the minimum platform-approved verification fields; give safe in-platform steps; never ask for passwords, full card details or off-platform codes; suspected takeover or privacy requests escalate.",
          tags=["account", "cuenta", "acceso", "privacy"], case_type="OTHER", platform="Miravia", score=0.81),
    _item("KN-CS-HIGHVALUE", "CUCO-CS-POLICIES", "High-value product escalation policy",
          "Nintendo Switch 2, PS5 and refurbished iPhone are high-value: missing-item, swap, serial-number or authenticity disputes raise risk to L4 and require manager escalation.",
          tags=["policy", "high-value", "ns2", "ps5", "iphone"], case_type="OTHER", platform="Miravia", score=0.85),
    _item("KN-CS-TEMPLATE", "CUCO-CS-TEMPLATES", "Approved reply template (acknowledge + verify)",
          "Sample approved wording: 'Thanks for your message. We are verifying your order and will get back to you shortly.' Templates are adjustable but never override company policy.",
          tags=["template", "reply", "approved"], case_type="OTHER", platform="Miravia", score=0.8),
    _item("KN-CS-PRODUCT", "CUCO-CS-PRODUCTS", "Product card: Nintendo Switch 2 / PS5 / refurbished iPhone",
          "For NS2/PS5 state version, new/refurbished, shipping method and warranty; for refurbished iPhone state grade, eSIM/carrier compatibility, battery health and 12-month warranty as actually promised.",
          tags=["product", "ns2", "ps5", "iphone", "warranty"], case_type="OTHER", platform="Miravia", score=0.82),
]


def _blob(item: dict) -> str:
    parts = [item["title"], item.get("category") or "", item.get("quoted_text") or ""]
    parts += item.get("tags") or []
    return " ".join(parts).lower()


def _conflict_hits() -> list[dict]:
    base = _item("KN-CONFLICT-A", "CUCO-RETURNS", "Return window — source A",
                 "Return window is 30 days.", tags=["return", "conflict"], case_type="RETURN", conflicting=True)
    other = _item("KN-CONFLICT-B", "CUCO-MIRAVIA-RULES", "Return window — source B",
                  "Return window is 14 days.", tags=["return", "conflict"], platform="Miravia", case_type="RETURN", conflicting=True)
    return [base, other]


class MockWeKnoraClient(WeKnoraClient):
    """Deterministic mock backend used by default (``WEKNORA_MODE=MOCK``)."""

    def __init__(self) -> None:
        self._published: dict[str, OperationResult] = {}
        self._failed: set[str] = set()
        self._op_counter = 0

    def health_check(self) -> HealthStatus:
        return HealthStatus(
            mode="MOCK",
            available=True,
            healthy=True,
            message=_DEMO,
            workspace_configured=False,
            write_enabled=False,
        )

    def list_workspaces(self) -> list[Workspace]:
        return [Workspace(workspace_id="MOCK-WORKSPACE", name="Mock Workspace", description=_DEMO)]

    def list_knowledge_bases(self) -> list[KnowledgeBase]:
        scopes = [
            "CUCO-SOP", "CUCO-MIRAVIA-RULES", "CUCO-ALIEXPRESS-RULES", "CUCO-RETURNS",
            "CUCO-REFUNDS", "CUCO-DISPUTES", "CUCO-APPROVAL-POLICIES", "CUCO-RISK-POLICIES",
            "CUCO-APPROVED-CASES", "CUCO-LESSONS",
            "CUCO-CS-SOP", "CUCO-CS-POLICIES", "CUCO-CS-TEMPLATES", "CUCO-CS-PRODUCTS",
        ]
        return [
            KnowledgeBase(
                knowledge_base_id=scope,
                workspace_id="MOCK-WORKSPACE",
                name=scope,
                description=_DEMO,
                document_count=sum(1 for i in _MOCK_KNOWLEDGE if i["scope_code"] == scope),
                scope_code=scope,
            )
            for scope in scopes
        ]

    def get_knowledge_base(self, knowledge_base_id: str) -> KnowledgeBase:
        for kb in self.list_knowledge_bases():
            if kb.knowledge_base_id == knowledge_base_id:
                return kb
        raise WeKnoraUnavailableError(f"knowledge base not found: {knowledge_base_id}")

    def search_knowledge(self, request: SearchRequest) -> SearchResponse:
        upper = request.query.upper()
        if "TIMEOUT" in upper:
            raise WeKnoraUnavailableError("WeKnora timed out")
        if "UNAVAILABLE" in upper:
            raise WeKnoraUnavailableError("WeKnora service unavailable")
        if "EMPTY" in upper:
            return SearchResponse(hits=[], total=0)
        if "CONFLICT" in upper:
            return SearchResponse(hits=[map_raw_hit(i) for i in _conflict_hits()], total=2)
        if "UNDERREVIEW" in upper:
            item = _item("KN-UNDER-REVIEW", "CUCO-RETURNS", "Draft return rule",
                         "A proposed return rule still under review.", tags=["return"], status="UNDER_REVIEW")
            return SearchResponse(hits=[map_raw_hit(item)], total=1)
        if "FORBIDDEN" in upper:
            # A hit from a scope the caller is not allowed to read.
            item = _item("KN-SECRET-DISPUTE", "CUCO-DISPUTES", "Internal dispute strategy",
                         "Internal escalation strategy for disputes.", tags=["dispute"], status="APPROVED")
            return SearchResponse(hits=[map_raw_hit(item)], total=1)
        if "DUPLICATE" in upper:
            one = _item("KN-DUP", "CUCO-RETURNS", "Return rule (duplicate)",
                        "Return rule body.", tags=["return"])
            two = dict(one)
            return SearchResponse(hits=[map_raw_hit(one), map_raw_hit(two)], total=2)
        if "NOVERSION" in upper:
            item = _item("KN-NO-VERSION", "CUCO-RETURNS", "Return rule without version",
                         "Return rule body.", tags=["return"], version=None)
            return SearchResponse(hits=[map_raw_hit(item)], total=1)

        tokens = [t for t in request.query.lower().split() if len(t) > 2]
        hits = []
        for raw in _MOCK_KNOWLEDGE:
            blob = _blob(raw)
            if not tokens or any(t in blob for t in tokens):
                hits.append(map_raw_hit(raw))
        hits.sort(key=lambda h: h.relevance_score, reverse=True)
        limit = request.max_results or 10
        return SearchResponse(hits=hits[:limit], total=len(hits))

    def get_knowledge_item(self, knowledge_id: str) -> KnowledgeItem:
        for raw in _MOCK_KNOWLEDGE:
            if raw["knowledge_id"] == knowledge_id:
                hit = map_raw_hit(raw)
                return KnowledgeItem(
                    external_knowledge_id=hit.external_knowledge_id,
                    title=hit.title,
                    content=hit.quoted_text,
                    scope_code=hit.scope_code,
                    version=hit.version,
                    status=hit.status,
                    source_url=hit.source_url,
                )
        raise WeKnoraUnavailableError(f"knowledge not found: {knowledge_id}")

    def get_source_reference(self, reference_id: str) -> SourceReference:
        for raw in _MOCK_KNOWLEDGE:
            if reference_id in (raw["knowledge_id"], raw.get("source_url")):
                return SourceReference(
                    reference_id=reference_id,
                    knowledge_id=raw["knowledge_id"],
                    source_url=raw.get("source_url"),
                    source_type="mock",
                    quoted_text=raw.get("quoted_text") or "",
                )
        raise WeKnoraUnavailableError(f"reference not found: {reference_id}")

    def _next_operation_id(self) -> str:
        self._op_counter += 1
        return f"mock-op-{self._op_counter}"

    def create_knowledge_draft(self, request: DraftRequest) -> OperationResult:
        op_id = self._next_operation_id()
        if "FAIL" in (request.title + request.content).upper():
            self._failed.add(op_id)
            return OperationResult(operation_id=op_id, status="FAILED", message="mock failure")
        return OperationResult(
            operation_id=op_id,
            status="SUCCEEDED",
            external_knowledge_id=f"KN-DRAFT-{request.payload_hash[:12]}",
        )

    def publish_approved_knowledge(self, request: PublishRequest) -> OperationResult:
        # Idempotency: the same approved payload always maps to the same item.
        if request.payload_hash in self._published:
            return self._published[request.payload_hash]
        op_id = self._next_operation_id()
        if "FAIL" in (request.title + request.content).upper():
            self._failed.add(op_id)
            result = OperationResult(operation_id=op_id, status="FAILED", message="mock publish failure")
        else:
            result = OperationResult(
                operation_id=op_id,
                status="SUCCEEDED",
                external_knowledge_id=f"KN-PUB-{request.payload_hash[:12]}",
            )
            self._published[request.payload_hash] = result
        return result

    def create_manual_knowledge(self, request: ManualKnowledgeRequest) -> OperationResult:
        op_id = self._next_operation_id()
        if "FAIL" in (request.title + request.content).upper():
            self._failed.add(op_id)
            return OperationResult(operation_id=op_id, status="FAILED", message="mock failure")
        return OperationResult(
            operation_id=op_id,
            status="SUCCEEDED",
            external_knowledge_id=f"KN-MANUAL-{op_id}",
        )

    def get_operation_status(self, operation_id: str) -> OperationStatus:
        if operation_id in self._failed:
            return OperationStatus(
                operation_id=operation_id, status="FAILED",
                error_code="MOCK_FAILURE", error_message="simulated failure",
            )
        return OperationStatus(operation_id=operation_id, status="SUCCEEDED")
