"""AgentContract — controls which agent may request which other agent."""
from sqlalchemy import Boolean, JSON, String
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import BaseModel


class AgentContract(BaseModel):
    __tablename__ = "agent_contracts"

    agent_code: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    target_agent_code: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    allowed_interactions: Mapped[list | None] = mapped_column(JSON, nullable=True)
    enabled: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    def __repr__(self) -> str:  # pragma: no cover
        return f"<AgentContract {self.agent_code} -> {self.target_agent_code}>"
