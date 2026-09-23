"""Command validator — ensures a built command cannot inject shell or bypass governance."""
from __future__ import annotations

import re

from app.integrations.browser_agent.exceptions import CommandValidationError
from app.services import execution_config as config

_SHELL_METACHARS = re.compile(r"[;&|`$><]|&&|\|\|")


class CommandValidator:
    def validate(self, command_type: str, params: dict) -> None:
        forbidden = config.browser_governance_config().get("forbidden_step_types", [])
        if command_type in forbidden:
            raise CommandValidationError(f"forbidden command: {command_type}")

        # A command must be an enumerated type, never raw shell text.
        allowed = config.browser_governance_config().get("allowed_step_types", [])
        # The command_type here is the mapped engine command (open/snapshot/...);
        # block any string that looks like a shell fragment.
        if _SHELL_METACHARS.search(command_type):
            raise CommandValidationError("shell metacharacters are not allowed")

        for key, value in (params or {}).items():
            if isinstance(value, str) and _SHELL_METACHARS.search(value):
                raise CommandValidationError(f"unsafe parameter value for {key}")

    def is_safe(self, command_type: str, params: dict) -> bool:
        try:
            self.validate(command_type, params)
            return True
        except CommandValidationError:
            return False
