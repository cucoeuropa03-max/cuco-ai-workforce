"""Deterministic command builder (Phase 10).

Only enumerated step types are accepted. The LLM never emits a final shell
command — it emits a draft that maps to an enumerated step, and this builder
turns that enumerated step into a safe command shape. Free-form commands are
rejected.
"""
from __future__ import annotations

from typing import Any

from pydantic import BaseModel

from app.integrations.browser_agent.exceptions import CommandValidationError
from app.models.enums import ExecutionStepType

# Enumerated step type -> safe command (equivalent names per current engine;
# real command strings are filled when agent-browser is installed).
_STEP_TO_COMMAND = {
    ExecutionStepType.NAVIGATE: "open",
    ExecutionStepType.SNAPSHOT: "snapshot",
    ExecutionStepType.READ: "get text",
    ExecutionStepType.EXTRACT: "get text",
    ExecutionStepType.DOWNLOAD: "download",
    ExecutionStepType.FILL: "fill",
    ExecutionStepType.SELECT: "select",
    ExecutionStepType.UPLOAD: "upload",
    ExecutionStepType.CLICK: "click",
    ExecutionStepType.WAIT: "wait",
    ExecutionStepType.VERIFY: "get text",
    ExecutionStepType.STOP_FOR_HUMAN: "stop",
}

_FORBIDDEN_COMMANDS = {
    "ARBITRARY_SCRIPT", "UNRESTRICTED_SHELL", "UNRESTRICTED_JAVASCRIPT",
}


class BuiltCommand(BaseModel):
    command_type: str
    params: dict[str, Any]


class CommandBuilder:
    def build(self, step_type: ExecutionStepType, params: dict[str, Any] | None = None) -> BuiltCommand:
        if step_type.value in _FORBIDDEN_COMMANDS:
            raise CommandValidationError(f"forbidden command type: {step_type.value}")
        command = _STEP_TO_COMMAND.get(step_type)
        if command is None:
            raise CommandValidationError(f"no command mapping for step type: {step_type.value}")
        return BuiltCommand(command_type=command, params=params or {})

    def build_from_free_text(self, free_text: str) -> None:
        """Any free-form command text cannot be mapped to an enumerated step."""
        raise CommandValidationError("free-form commands are rejected; only enumerated steps are allowed")
