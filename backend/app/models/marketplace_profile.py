"""MarketplaceProfile — a controlled browser/state profile per platform.

Only references are stored — never cookies or auth state. Profiles are generic
across platforms; no platform-specific workflow logic is hardcoded.
"""
from sqlalchemy import Enum, JSON, String
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import BaseModel
from app.models.enums import MarketplacePlatform


class MarketplaceProfile(BaseModel):
    __tablename__ = "marketplace_profiles"

    platform: Mapped[MarketplacePlatform] = mapped_column(
        Enum(MarketplacePlatform, native_enum=False, length=20), nullable=False, index=True
    )
    profile_code: Mapped[str] = mapped_column(String(100), unique=True, nullable=False, index=True)
    browser_profile: Mapped[str | None] = mapped_column(String(200), nullable=True)
    state_storage: Mapped[str | None] = mapped_column(String(500), nullable=True)
    download_directory: Mapped[str | None] = mapped_column(String(500), nullable=True)
    allowed_actions: Mapped[list | None] = mapped_column(JSON, nullable=True)
    allowed_domains: Mapped[list | None] = mapped_column(JSON, nullable=True)
    status: Mapped[str] = mapped_column(String(20), default="ACTIVE", nullable=False)

    def __repr__(self) -> str:  # pragma: no cover
        return f"<MarketplaceProfile {self.profile_code}>"
