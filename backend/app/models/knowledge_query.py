"""KnowledgeQuery — the audit record of one knowledge search performed for a case."""
from sqlalchemy import JSON, Enum, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import BaseModel
from app.models.enums import CaseType, KnowledgeQueryStatus


class KnowledgeQuery(BaseModel):
    __tablename__ = "knowledge_queries"

    query_number: Mapped[str] = mapped_column(
        String(50), unique=True, nullable=False, index=True
    )
    case_id: Mapped[int | None] = mapped_column(
        ForeignKey("cases.id"), nullable=True, index=True
    )
    agent_id: Mapped[int | None] = mapped_column(
        ForeignKey("employees.id"), nullable=True, index=True
    )
    search_text: Mapped[str] = mapped_column(Text, nullable=False)
    platform: Mapped[str | None] = mapped_column(String(50), nullable=True)
    case_type: Mapped[CaseType | None] = mapped_column(
        Enum(CaseType, native_enum=False, length=30), nullable=True
    )
    language: Mapped[str | None] = mapped_column(String(10), nullable=True)
    requested_scopes: Mapped[list | None] = mapped_column(JSON, nullable=True)
    applied_scopes: Mapped[list | None] = mapped_column(JSON, nullable=True)
    result_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    status: Mapped[KnowledgeQueryStatus] = mapped_column(
        Enum(KnowledgeQueryStatus, native_enum=False, length=40),
        default=KnowledgeQueryStatus.SUCCESS,
        nullable=False,
    )
    latency_ms: Mapped[int | None] = mapped_column(Integer, nullable=True)
    error_code: Mapped[str | None] = mapped_column(String(100), nullable=True)

    def __repr__(self) -> str:  # pragma: no cover
        return f"<KnowledgeQuery {self.query_number} {self.status.value}>"
