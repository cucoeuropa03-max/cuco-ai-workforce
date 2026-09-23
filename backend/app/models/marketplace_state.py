"""MarketplaceState — the Digital Twin mirror of marketplace state.

The AI reads the twin instead of querying the marketplace repeatedly; the
browser refreshes the twin. Only references + structured state are stored.
"""
from datetime import datetime

from sqlalchemy import DateTime, Enum, JSON, String
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import BaseModel
from app.models.enums import MarketplacePlatform, MarketplaceStateKind


class MarketplaceState(BaseModel):
    __tablename__ = "marketplace_states"

    platform: Mapped[MarketplacePlatform] = mapped_column(
        Enum(MarketplacePlatform, native_enum=False, length=20), nullable=False, index=True
    )
    state_kind: Mapped[MarketplaceStateKind] = mapped_column(
        Enum(MarketplaceStateKind, native_enum=False, length=20), nullable=False, index=True
    )
    reference: Mapped[str] = mapped_column(String(200), nullable=False, index=True)
    status: Mapped[str | None] = mapped_column(String(50), nullable=True)
    payload: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    last_synced_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    source: Mapped[str | None] = mapped_column(String(50), nullable=True)

    def __repr__(self) -> str:  # pragma: no cover
        return f"<MarketplaceState {self.platform.value} {self.state_kind.value} {self.reference}>"
