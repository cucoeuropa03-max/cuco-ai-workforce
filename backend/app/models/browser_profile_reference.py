"""BrowserProfileReference — a controlled reference to a browser profile.

Cookies and auth state are NEVER stored in the DB. Only a reference, encryption
flag, allowed agents/domains and status are persisted.
"""
from datetime import datetime

from sqlalchemy import DateTime, JSON, String
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import BaseModel


class BrowserProfileReference(BaseModel):
    __tablename__ = "browser_profile_references"

    profile_code: Mapped[str] = mapped_column(String(100), unique=True, nullable=False, index=True)
    platform: Mapped[str | None] = mapped_column(String(50), nullable=True)
    storage_reference: Mapped[str] = mapped_column(String(500), nullable=False)
    encryption_status: Mapped[str] = mapped_column(String(20), default="NONE", nullable=False)
    status: Mapped[str] = mapped_column(String(20), default="ACTIVE", nullable=False)
    allowed_agents: Mapped[list | None] = mapped_column(JSON, nullable=True)
    allowed_domains: Mapped[list | None] = mapped_column(JSON, nullable=True)
    last_verified_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    def __repr__(self) -> str:  # pragma: no cover
        return f"<BrowserProfileReference {self.profile_code}>"
