"""Exceptions raised by the Human Interaction Hub channel connectors."""
from __future__ import annotations


class ChannelError(Exception):
    """Base class for every channel connector error."""


class ChannelConfigurationError(ChannelError):
    """Raised when a channel is not (or is badly) configured."""


class ChannelUnavailableError(ChannelError):
    """Raised when a channel is unreachable, timed out, or down."""


class ChannelUnsupportedError(ChannelError):
    """Raised when a channel does not support a requested capability."""
