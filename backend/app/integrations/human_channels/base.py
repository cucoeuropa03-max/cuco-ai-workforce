"""Channel provider abstraction.

Every human channel (DingTalk, WhatsApp, Teams, Email, Internal) implements the
same interface. A channel NEVER executes an action — it only delivers a
notification and, on the inbound path, carries a human decision back to the
Approval / Task / Workflow engines (via the hubs). An unsupported capability
raises :class:`ChannelUnsupportedError`, never a fake result.
"""
from __future__ import annotations

from abc import ABC, abstractmethod

from app.integrations.human_channels.exceptions import ChannelUnavailableError
from app.integrations.human_channels.models import (
    ChannelHealth,
    ChannelMessage,
    ChannelSendResult,
)
from app.models.enums import HumanChannelCode


class ChannelProvider(ABC):
    """Interface every human channel connector must implement."""

    channel_code: HumanChannelCode

    @abstractmethod
    def health_check(self) -> ChannelHealth: ...

    @abstractmethod
    def send(self, message: ChannelMessage) -> ChannelSendResult: ...


class DisabledChannelProvider(ChannelProvider):
    """Used when a channel is DISABLED — reports unavailable, never fakes."""

    channel_code = HumanChannelCode.INTERNAL

    def health_check(self) -> ChannelHealth:
        return ChannelHealth(
            channel=self.channel_code.value, mode="DISABLED", available=False,
            healthy=True, configured=False, message="channel disabled",
        )

    def send(self, message: ChannelMessage) -> ChannelSendResult:
        raise ChannelUnavailableError(f"{self.channel_code.value} is disabled")
