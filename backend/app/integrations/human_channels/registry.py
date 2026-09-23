"""Channel registry — holds channel providers and answers health queries."""
from __future__ import annotations

from functools import lru_cache

from app.integrations.human_channels.base import ChannelProvider
from app.integrations.human_channels.factory import build_all
from app.integrations.human_channels.models import ChannelHealth
from app.models.enums import HumanChannelCode


class ChannelRegistry:
    def __init__(self, providers: dict[HumanChannelCode, ChannelProvider] | None = None) -> None:
        self._providers = providers if providers is not None else build_all()

    def get(self, code: HumanChannelCode) -> ChannelProvider | None:
        return self._providers.get(code)

    def list_codes(self) -> list[HumanChannelCode]:
        return list(self._providers.keys())

    def health(self, code: HumanChannelCode) -> ChannelHealth:
        provider = self._providers.get(code)
        if provider is None:
            return ChannelHealth(channel=code.value, mode="UNAVAILABLE",
                                 available=False, healthy=False, configured=False)
        return provider.health_check()

    def list_health(self) -> list[ChannelHealth]:
        return [self.health(code) for code in self._providers]


@lru_cache
def get_channel_registry() -> ChannelRegistry:
    return ChannelRegistry()
