"""HumanChannelIdentity — maps a human to an external id on a channel."""
from sqlalchemy import Boolean, Enum, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import BaseModel
from app.models.enums import HumanChannelCode


class HumanChannelIdentity(BaseModel):
    __tablename__ = "human_channel_identities"

    human_user_id: Mapped[int] = mapped_column(
        ForeignKey("human_users.id"), nullable=False, index=True
    )
    channel_code: Mapped[HumanChannelCode] = mapped_column(
        Enum(HumanChannelCode, native_enum=False, length=20), nullable=False
    )
    external_identity: Mapped[str] = mapped_column(String(200), nullable=False)
    is_primary: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    enabled: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    def __repr__(self) -> str:  # pragma: no cover
        return f"<HumanChannelIdentity {self.channel_code.value}:{self.external_identity}>"
