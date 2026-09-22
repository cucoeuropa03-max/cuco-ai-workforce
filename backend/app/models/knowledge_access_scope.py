"""KnowledgeAccessScope — the effective knowledge access a single agent has.

This is derived from the scope matrix (``knowledge/config/weknora_collections.yaml``)
but persisted so access decisions are auditable and stable over time.
"""
from sqlalchemy import Boolean, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import BaseModel


class KnowledgeAccessScope(BaseModel):
    __tablename__ = "knowledge_access_scopes"

    agent_id: Mapped[int] = mapped_column(
        ForeignKey("employees.id"), nullable=False, index=True
    )
    scope_code: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    can_search: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    can_view_source: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    can_propose_change: Mapped[bool] = mapped_column(
        Boolean, default=False, nullable=False
    )
    can_publish: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    def __repr__(self) -> str:  # pragma: no cover
        return f"<KnowledgeAccessScope {self.agent_id}:{self.scope_code}>"
