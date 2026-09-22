"""KnowledgeReference — a minimal citation snapshot attached to a case.

Per the integration principle, CUCO does NOT copy full knowledge bodies into a
second knowledge store. This table holds only the audit-safe citation snapshot:
quoted fragment, external ids, title, scope, version, source and content hash.
"""
from datetime import datetime

from sqlalchemy import DateTime, Enum, Float, ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import BaseModel
from app.models.enums import KnowledgeStatus


class KnowledgeReference(BaseModel):
    __tablename__ = "knowledge_references"

    case_id: Mapped[int | None] = mapped_column(
        ForeignKey("cases.id"), nullable=True, index=True
    )
    agent_id: Mapped[int | None] = mapped_column(
        ForeignKey("employees.id"), nullable=True, index=True
    )
    query_id: Mapped[int | None] = mapped_column(
        ForeignKey("knowledge_queries.id"), nullable=True, index=True
    )
    external_knowledge_id: Mapped[str] = mapped_column(String(200), nullable=False)
    external_knowledge_base_id: Mapped[str | None] = mapped_column(
        String(200), nullable=True
    )
    title: Mapped[str] = mapped_column(String(500), nullable=False)
    scope_code: Mapped[str | None] = mapped_column(String(100), nullable=True, index=True)
    # Knowledge version string (WeKnora-side). NOTE: BaseModel already owns a
    # numeric ``version`` column for optimistic concurrency, so the external
    # knowledge version identifier lives in its own column.
    knowledge_version: Mapped[str | None] = mapped_column(String(100), nullable=True)
    knowledge_status: Mapped[KnowledgeStatus] = mapped_column(
        Enum(KnowledgeStatus, native_enum=False, length=30),
        default=KnowledgeStatus.UNKNOWN,
        nullable=False,
    )
    source_url: Mapped[str | None] = mapped_column(String(1000), nullable=True)
    source_type: Mapped[str | None] = mapped_column(String(50), nullable=True)
    quoted_text: Mapped[str | None] = mapped_column(Text, nullable=True)
    relevance_score: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    content_hash: Mapped[str | None] = mapped_column(String(64), nullable=True)
    retrieved_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )

    def __repr__(self) -> str:  # pragma: no cover
        return f"<KnowledgeReference {self.external_knowledge_id} {self.knowledge_status.value}>"
