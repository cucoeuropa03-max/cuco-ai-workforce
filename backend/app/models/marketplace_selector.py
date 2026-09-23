"""MarketplaceSelector — a versioned, configuration-driven page selector."""
from datetime import datetime

from sqlalchemy import DateTime, Enum, String
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import BaseModel
from app.models.enums import MarketplacePlatform


class MarketplaceSelector(BaseModel):
    __tablename__ = "marketplace_selectors"

    platform: Mapped[MarketplacePlatform] = mapped_column(
        Enum(MarketplacePlatform, native_enum=False, length=20), nullable=False, index=True
    )
    page: Mapped[str] = mapped_column(String(100), nullable=False)
    selector_key: Mapped[str] = mapped_column(String(100), nullable=False)
    selector_value: Mapped[str] = mapped_column(String(500), nullable=False)
    selector_version: Mapped[str] = mapped_column(String(20), default="1", nullable=False)
    status: Mapped[str] = mapped_column(String(20), default="ACTIVE", nullable=False)
    last_verified_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    def __repr__(self) -> str:  # pragma: no cover
        return f"<MarketplaceSelector {self.platform.value} {self.page}/{self.selector_key} v{self.selector_version}>"
