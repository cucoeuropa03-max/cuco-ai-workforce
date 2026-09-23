"""Citation validation — a model's knowledge citations must be real.

A citation is valid only when it was actually retrieved for the current case,
is APPROVED, is within the agent's scope, and matches the retrieval snapshot.
Any cited id that is not in the snapshot is a forged/unsupported claim; a core
business conclusion that rests on such a claim must NOT be marked Ready.
"""
from __future__ import annotations

from pydantic import BaseModel, Field


class CitationResult(BaseModel):
    valid: bool
    unsupported_claims: list[str] = Field(default_factory=list)
    non_approved: list[str] = Field(default_factory=list)
    out_of_scope: list[str] = Field(default_factory=list)


class CitationValidator:
    def validate(
        self,
        cited_ids: list[str] | None,
        *,
        snapshot: list[dict],
        agent_scopes: list[str] | None = None,
    ) -> CitationResult:
        cited = [c for c in (cited_ids or []) if c]
        if not cited:
            return CitationResult(valid=True)

        by_id = {item.get("knowledge_id"): item for item in snapshot if item.get("knowledge_id")}
        scopes = set(agent_scopes or [])

        unsupported: list[str] = []
        non_approved: list[str] = []
        out_of_scope: list[str] = []

        for cid in cited:
            item = by_id.get(cid)
            if item is None:
                unsupported.append(cid)  # forged / not retrieved
                continue
            if item.get("status") != "APPROVED":
                non_approved.append(cid)
            scope = item.get("scope_code")
            if scopes and (scope is None or scope not in scopes):
                out_of_scope.append(cid)

        valid = not (unsupported or non_approved or out_of_scope)
        return CitationResult(
            valid=valid,
            unsupported_claims=unsupported,
            non_approved=non_approved,
            out_of_scope=out_of_scope,
        )
