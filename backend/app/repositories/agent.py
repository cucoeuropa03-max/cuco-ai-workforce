"""Agent (Employee) persistence — interface + SQLAlchemy implementation."""
from __future__ import annotations

from abc import ABC, abstractmethod
from datetime import datetime, timezone

from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from app.models.associations import employee_permissions
from app.models.employee import Employee
from app.models.enums import AgentStatus
from app.models.permission import Permission


class AgentRepository(ABC):
    """Interface for Agent persistence (PostgreSQL-ready)."""

    @abstractmethod
    def create(self, db: Session, employee: Employee) -> Employee: ...

    @abstractmethod
    def get(self, db: Session, agent_id: int) -> Employee | None: ...

    @abstractmethod
    def get_by_code(self, db: Session, code: str) -> Employee | None: ...

    @abstractmethod
    def list(
        self, db: Session, *, skip: int, limit: int,
        status: AgentStatus | None, department: str | None,
    ) -> tuple[list[Employee], int]: ...

    @abstractmethod
    def update(self, db: Session, employee: Employee) -> Employee: ...

    @abstractmethod
    def soft_delete(self, db: Session, employee: Employee) -> Employee: ...

    @abstractmethod
    def get_permissions(self, db: Session, agent_id: int) -> list[Permission]: ...

    @abstractmethod
    def set_permissions(self, db: Session, employee: Employee, permissions: list[Permission]) -> Employee: ...

    @abstractmethod
    def count_by_status(self, db: Session) -> dict[str, int]: ...


class SQLAlchemyAgentRepository(AgentRepository):
    """SQLAlchemy 2 implementation of :class:`AgentRepository`."""

    def create(self, db: Session, employee: Employee) -> Employee:
        db.add(employee)
        db.flush()
        return employee

    def get(self, db: Session, agent_id: int) -> Employee | None:
        stmt = (
            select(Employee)
            .options(selectinload(Employee.manager), selectinload(Employee.permissions))
            .where(Employee.id == agent_id, Employee.deleted_at.is_(None))
        )
        return db.scalar(stmt)

    def get_by_code(self, db: Session, code: str) -> Employee | None:
        stmt = (
            select(Employee)
            .options(selectinload(Employee.manager))
            .where(Employee.employee_code == code, Employee.deleted_at.is_(None))
        )
        return db.scalar(stmt)

    def list(
        self,
        db: Session,
        *,
        skip: int = 0,
        limit: int = 50,
        status: AgentStatus | None = None,
        department: str | None = None,
    ) -> tuple[list[Employee], int]:
        conditions = [Employee.deleted_at.is_(None)]
        if status is not None:
            conditions.append(Employee.status == status)
        if department:
            conditions.append(Employee.department == department)

        total = db.scalar(select(func.count()).select_from(Employee).where(*conditions)) or 0
        stmt = (
            select(Employee)
            .options(selectinload(Employee.manager))
            .where(*conditions)
            .order_by(Employee.id)
            .offset(skip)
            .limit(limit)
        )
        return list(db.scalars(stmt)), total

    def update(self, db: Session, employee: Employee) -> Employee:
        db.add(employee)
        db.flush()
        return employee

    def soft_delete(self, db: Session, employee: Employee) -> Employee:
        employee.deleted_at = datetime.now(timezone.utc)
        db.add(employee)
        db.flush()
        return employee

    def get_permissions(self, db: Session, agent_id: int) -> list[Permission]:
        stmt = (
            select(Permission)
            .join(employee_permissions, employee_permissions.c.permission_id == Permission.id)
            .where(employee_permissions.c.employee_id == agent_id)
            .order_by(Permission.permission_code)
        )
        return list(db.scalars(stmt))

    def set_permissions(
        self, db: Session, employee: Employee, permissions: list[Permission]
    ) -> Employee:
        employee.permissions = permissions
        db.flush()
        return employee

    def count_by_status(self, db: Session) -> dict[str, int]:
        rows = db.execute(
            select(Employee.status, func.count())
            .where(Employee.deleted_at.is_(None))
            .group_by(Employee.status)
        ).all()
        return {status.value: count for status, count in rows}
