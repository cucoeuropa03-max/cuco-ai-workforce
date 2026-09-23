"""MarketplaceSkill — a reusable, structured task (never direct execution).

A skill maps to a registered Phase 10 execution action; the interaction service
turns a skill invocation into an execution request that routes through
governance.
"""
from sqlalchemy import Boolean, Enum, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import BaseModel
from app.models.enums import MarketplacePlatform, MarketplaceSkillDomain


class MarketplaceSkill(BaseModel):
    __tablename__ = "marketplace_skills"

    skill_code: Mapped[str] = mapped_column(String(100), unique=True, nullable=False, index=True)
    platform: Mapped[MarketplacePlatform] = mapped_column(
        Enum(MarketplacePlatform, native_enum=False, length=20), nullable=False, index=True
    )
    domain: Mapped[MarketplaceSkillDomain] = mapped_column(
        Enum(MarketplaceSkillDomain, native_enum=False, length=20), nullable=False
    )
    action_code: Mapped[str] = mapped_column(String(100), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    enabled: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    def __repr__(self) -> str:  # pragma: no cover
        return f"<MarketplaceSkill {self.skill_code} -> {self.action_code}>"
