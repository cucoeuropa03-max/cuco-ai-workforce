"""Tests for the database foundation (BaseModel)."""
from sqlalchemy import String, create_engine
from sqlalchemy.orm import Mapped, Session, mapped_column
from sqlalchemy.pool import StaticPool

from app.database.base import Base, BaseModel


class _Probe(BaseModel):
    """Minimal concrete model used to exercise the BaseModel foundation."""

    __tablename__ = "_probe_foundation"
    name: Mapped[str] = mapped_column(String(50), nullable=False)


def _make_engine():
    return create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )


def test_foundation_columns_present():
    cols = {c.name for c in _Probe.__table__.columns}
    assert {"id", "created_at", "updated_at", "deleted_at", "version", "name"} <= cols


def test_insert_sets_foundation_defaults():
    engine = _make_engine()
    Base.metadata.create_all(engine)
    with Session(engine) as session:
        row = _Probe(name="foundation")
        session.add(row)
        session.commit()
        session.refresh(row)

        assert row.id is not None
        assert row.created_at is not None
        assert row.updated_at is not None
        assert row.deleted_at is None
        assert row.version == 1
    engine.dispose()
