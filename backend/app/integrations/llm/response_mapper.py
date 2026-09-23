"""Maps raw provider responses into the unified :class:`LLMResponse`.

Raw provider responses never reach the frontend. This module extracts content,
token usage and finish reasons, and parses structured JSON when requested.
"""
from __future__ import annotations

import json
from datetime import datetime, timezone
from typing import Any

from app.integrations.llm.models import LLMRequest, LLMResponse


def _parse_json(text: str) -> dict[str, Any] | None:
    cleaned = text.strip()
    if cleaned.startswith("```"):
        cleaned = cleaned.strip("`")
        if cleaned.startswith("json"):
            cleaned = cleaned[4:]
    try:
        data = json.loads(cleaned)
        return data if isinstance(data, dict) else None
    except (json.JSONDecodeError, ValueError):
        # Fall back to extracting the first {...} block.
        start = cleaned.find("{")
        end = cleaned.rfind("}")
        if start == -1 or end <= start:
            return None
        try:
            data = json.loads(cleaned[start:end + 1])
            return data if isinstance(data, dict) else None
        except (json.JSONDecodeError, ValueError):
            return None


def from_anthropic_response(
    request: LLMRequest, raw: dict[str, Any], *, structured: bool
) -> LLMResponse:
    content = raw.get("content") or []
    text = "".join(b.get("text", "") for b in content if isinstance(b, dict))
    usage = raw.get("usage") or {}
    structured_output = _parse_json(text) if structured else None
    return LLMResponse(
        request_id=request.request_id,
        trace_id=request.trace_id,
        provider="anthropic",
        model_id=raw.get("model") or request.model_id or "",
        content=text,
        structured_output=structured_output,
        finish_reason=raw.get("stop_reason"),
        input_tokens=int(usage.get("input_tokens", 0) or 0),
        output_tokens=int(usage.get("output_tokens", 0) or 0),
        cached_tokens=int((usage.get("cache_read_input_tokens", 0) or 0)
                          + (usage.get("cache_creation_input_tokens", 0) or 0)),
        provider_request_id=raw.get("id"),
        created_at=datetime.now(timezone.utc),
    )


def from_deepseek_response(
    request: LLMRequest, raw: dict[str, Any], *, structured: bool
) -> LLMResponse:
    choices = raw.get("choices") or []
    first = choices[0] if choices else {}
    message = first.get("message") or {}
    text = message.get("content") or ""
    usage = raw.get("usage") or {}
    structured_output = _parse_json(text) if structured else None
    return LLMResponse(
        request_id=request.request_id,
        trace_id=request.trace_id,
        provider="deepseek",
        model_id=raw.get("model") or request.model_id or "",
        content=text,
        structured_output=structured_output,
        finish_reason=first.get("finish_reason"),
        input_tokens=int(usage.get("prompt_tokens", 0) or 0),
        output_tokens=int(usage.get("completion_tokens", 0) or 0),
        cached_tokens=0,
        provider_request_id=raw.get("id"),
        created_at=datetime.now(timezone.utc),
    )
