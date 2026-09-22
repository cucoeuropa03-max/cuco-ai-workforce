"""Association tables for many-to-many relationships."""
from sqlalchemy import Column, ForeignKey, Table

from app.database.base import Base

employee_permissions = Table(
    "employee_permissions",
    Base.metadata,
    Column("employee_id", ForeignKey("employees.id"), primary_key=True),
    Column("permission_id", ForeignKey("permissions.id"), primary_key=True),
)
