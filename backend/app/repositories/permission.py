"""Permission persistence — interface + SQLAlchemy implementation."""
from abc import ABC, abstractmethod

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.permission import Permission


class PermissionRepository(ABC):
    @abstractmethod
    def create(self, db: Session, permission: Permission) -> Permission: ...

    @abstractmethod
    def get_by_code(self, db: Session, code: str) -> Permission | None: ...

    @abstractmethod
    def get_all_by_codes(self, db: Session, codes: list[str]) -> list[Permission]: ...

    @abstractmethod
    def list(self, db: Session) -> list[Permission]: ...


class SQLAlchemyPermissionRepository(PermissionRepository):
    def create(self, db: Session, permission: Permission) -> Permission:
        db.add(permission)
        db.flush()
        return permission

    def get_by_code(self, db: Session, code: str) -> Permission | None:
        return db.scalar(select(Permission).where(Permission.permission_code == code))

    def get_all_by_codes(self, db: Session, codes: list[str]) -> list[Permission]:
        return list(
            db.scalars(select(Permission).where(Permission.permission_code.in_(codes)))
        )

    def list(self, db: Session) -> list[Permission]:
        return list(db.scalars(select(Permission).order_by(Permission.permission_code)))
