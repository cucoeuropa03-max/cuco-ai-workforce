"""Domain exceptions raised by the service layer."""


class NotFoundError(Exception):
    def __init__(self, entity: str, entity_id: int) -> None:
        self.entity = entity
        self.entity_id = entity_id
        super().__init__(f"{entity} {entity_id} not found")


class InvalidTransitionError(Exception):
    def __init__(self, current: str, target: str) -> None:
        self.current = current
        self.target = target
        super().__init__(f"Invalid transition: {current} -> {target}")


class GovernanceViolationException(Exception):
    """Raised when an AI agent attempts a forbidden business action (RULE-0001)."""

    def __init__(self, action: str) -> None:
        self.action = action
        super().__init__(
            f"Governance violation: AI agents may never perform '{action}'"
        )


class ApprovalPayloadError(Exception):
    """Raised when an approval payload is missing required fields."""


class KnowledgeAccessDeniedError(Exception):
    """Raised when an agent attempts to search outside its knowledge scope."""

    def __init__(self, message: str = "Knowledge access denied") -> None:
        super().__init__(message)
