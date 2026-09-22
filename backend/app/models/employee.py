"""Employee entity — an AI worker (first-class employee of the organization)."""
from sqlalchemy import JSON, Enum, ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import BaseModel
from app.models.associations import employee_permissions
from app.models.enums import AgentMode, AgentStatus


class Employee(BaseModel):
    __tablename__ = "employees"

    employee_code: Mapped[str] = mapped_column(
        String(50), unique=True, nullable=False, index=True
    )
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    department: Mapped[str] = mapped_column(String(80), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    manager_id: Mapped[int | None] = mapped_column(
        ForeignKey("employees.id"), nullable=True
    )
    status: Mapped[AgentStatus] = mapped_column(
        Enum(AgentStatus, native_enum=False, length=20),
        default=AgentStatus.ACTIVE,
        nullable=False,
    )
    mode: Mapped[AgentMode] = mapped_column(
        Enum(AgentMode, native_enum=False, length=20),
        default=AgentMode.HUMAN_CONTROLLED,
        nullable=False,
    )
    responsibilities: Mapped[list | None] = mapped_column(JSON, nullable=True)
    restrictions: Mapped[list | None] = mapped_column(JSON, nullable=True)

    manager: Mapped["Employee | None"] = relationship(
        remote_side="Employee.id", back_populates="direct_reports"
    )
    direct_reports: Mapped[list["Employee"]] = relationship(back_populates="manager")
    permissions: Mapped[list["Permission"]] = relationship(secondary=employee_permissions)

    @property
    def manager_name(self) -> str | None:
        return self.manager.name if self.manager else None

    def __repr__(self) -> str:  # pragma: no cover
        return f"<Employee {self.employee_code} {self.status.value}>"
