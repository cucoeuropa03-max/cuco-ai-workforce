"""SLA engine — computes the due time and alert level for a workflow."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone

from app.models.enums import SLALevel
from app.services.workflow_config import WorkflowConfigService


class SLAService:
    def __init__(self, config: WorkflowConfigService | None = None) -> None:
        self._config = config or WorkflowConfigService()

    def window_hours(self, case_type: str | None) -> int:
        return self._config.sla_hours(case_type or "OTHER")

    def due_at(self, started_at: datetime, case_type: str | None) -> datetime:
        return started_at + timedelta(hours=self.window_hours(case_type))

    def level(
        self,
        started_at: datetime,
        case_type: str | None,
        now: datetime | None = None,
    ) -> SLALevel:
        now = now or datetime.now(timezone.utc)
        window = self.window_hours(case_type) * 3600
        if window <= 0:
            return SLALevel.NONE
        elapsed = (now - started_at).total_seconds()
        ratio = max(0.0, elapsed / window)
        ratios = self._config.alert_ratios()
        if ratio >= float(ratios.get("critical_ratio", 1.0)):
            return SLALevel.CRITICAL
        if ratio >= float(ratios.get("red_ratio", 0.8)):
            return SLALevel.RED
        if ratio >= float(ratios.get("yellow_ratio", 0.5)):
            return SLALevel.YELLOW
        return SLALevel.NONE
