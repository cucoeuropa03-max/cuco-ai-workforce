"""Mock channel connectors — fixed, repeatable, DEMO-ONLY.

Every send is deterministic and clearly marked ``DEMO``. Reserved keywords in
the message body trigger failure scenarios for tests:

  FAIL / UNAVAILABLE / TIMEOUT
"""
from __future__ import annotations

from app.integrations.human_channels.base import ChannelProvider
from app.integrations.human_channels.exceptions import ChannelUnavailableError
from app.integrations.human_channels.models import (
    ChannelHealth,
    ChannelMessage,
    ChannelSendResult,
)
from app.models.enums import HumanChannelCode

_DEMO = "DEMO — NOT A REAL CHANNEL DELIVERY"


class MockChannelProvider(ChannelProvider):
    """A deterministic mock for any human channel."""

    def __init__(self, channel_code: HumanChannelCode) -> None:
        self.channel_code = channel_code

    def health_check(self) -> ChannelHealth:
        return ChannelHealth(
            channel=self.channel_code.value, mode="MOCK", available=True,
            healthy=True, configured=True, message=_DEMO,
        )

    def send(self, message: ChannelMessage) -> ChannelSendResult:
        upper = (message.subject + " " + message.body).upper()
        if "UNAVAILABLE" in upper:
            raise ChannelUnavailableError(f"{self.channel_code.value} mock outage")
        if "FAIL" in upper:
            return ChannelSendResult(
                channel=self.channel_code.value, success=False, status="FAILED",
                message="mock delivery failure",
            )
        return ChannelSendResult(
            channel=self.channel_code.value, success=True,
            external_message_id=f"{self.channel_code.value}-{abs(hash(message.to_identity)) % 100000:05d}",
            status="DELIVERED",
            message=_DEMO,
        )


class InternalChannelProvider(MockChannelProvider):
    """In-app notification channel — always delivers to the internal store."""

    def __init__(self) -> None:
        super().__init__(HumanChannelCode.INTERNAL)
