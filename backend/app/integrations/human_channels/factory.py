"""Builds human channel providers from trusted configuration only.

Mode and secrets come from ``settings`` — never from a request — so callers
cannot switch channels or inject credentials.
"""
from __future__ import annotations

from app.core.config import settings
from app.integrations.human_channels.base import ChannelProvider, DisabledChannelProvider
from app.integrations.human_channels.exceptions import ChannelConfigurationError
from app.integrations.human_channels.mock import MockChannelProvider
from app.models.enums import HumanChannelCode

# Per-channel mode setting + whether a real key is configured.
_CHANNEL_CONFIG = {
    HumanChannelCode.DINGTALK: ("DINGTALK_MODE", "DINGTALK_APPKEY"),
    HumanChannelCode.WHATSAPP: ("WHATSAPP_MODE", "WHATSAPP_API_KEY"),
    HumanChannelCode.TEAMS: ("TEAMS_MODE", "TEAMS_WEBHOOK_URL"),
    HumanChannelCode.EMAIL: ("EMAIL_MODE", "EMAIL_SMTP_HOST"),
    HumanChannelCode.INTERNAL: ("INTERNAL_MODE", None),
}


def _mode_for(code: HumanChannelCode) -> str:
    mode_attr, _ = _CHANNEL_CONFIG[code]
    return getattr(settings, mode_attr, "MOCK").strip().upper()


def build_channel(code: HumanChannelCode) -> ChannelProvider:
    mode = _mode_for(code)
    if mode == "DISABLED":
        return DisabledChannelProvider()
    if mode == "MOCK":
        return MockChannelProvider(code)
    if mode == "LIVE":
        # A live connector is never wired in this phase; refuse loudly rather
        # than silently send to a fake endpoint.
        _, key_attr = _CHANNEL_CONFIG[code]
        if key_attr is not None and not getattr(settings, key_attr, ""):
            raise ChannelConfigurationError(
                f"{code.value} LIVE mode requires {key_attr} to be configured"
            )
        raise ChannelConfigurationError(
            f"{code.value} LIVE connector is not implemented (governed by default)"
        )
    raise ChannelConfigurationError(f"unknown mode {mode} for {code.value}")


def build_all() -> dict[HumanChannelCode, ChannelProvider]:
    """Build all enabled channels. DISABLED channels are included as Disabled."""
    return {code: build_channel(code) for code in HumanChannelCode}
