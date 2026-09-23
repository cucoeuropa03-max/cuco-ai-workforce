"""BrowserDomainPolicy — the URL whitelist for browser navigation."""
from sqlalchemy import Boolean, String
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import BaseModel


class BrowserDomainPolicy(BaseModel):
    __tablename__ = "browser_domain_policies"

    domain: Mapped[str] = mapped_column(String(200), unique=True, nullable=False, index=True)
    allowed: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    category: Mapped[str] = mapped_column(String(30), default="TEST", nullable=False)
    note: Mapped[str | None] = mapped_column(String(500), nullable=True)

    def __repr__(self) -> str:  # pragma: no cover
        return f"<BrowserDomainPolicy {self.domain} allowed={self.allowed}>"
