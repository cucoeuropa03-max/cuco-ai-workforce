"""Maps the unified :class:`LLMRequest` into provider-specific HTTP payloads.

Provider Base URLs come ONLY from trusted configuration; a user message can
never change the base URL. API keys are attached here (never logged).
"""
from __future__ import annotations

from typing import Any

from app.integrations.llm.models import LLMRequest, Message


def _system_prompt(request: LLMRequest) -> str | None:
    parts: list[str] = []
    if request.system_instructions:
        parts.append(request.system_instructions)
    if request.business_context:
        parts.append(f"Business context:\n{request.business_context}")
    return "\n\n".join(parts) if parts else None


def _user_content(request: LLMRequest) -> str:
    parts: list[str] = []
    if request.user_content:
        parts.append(request.user_content)
    if request.knowledge_context:
        refs = "\n".join(
            f"- [{item.get('knowledge_id', '')}] {item.get('quoted_text', '')}"
            for item in request.knowledge_context
        )
        parts.append(f"Approved knowledge (reference only — cite the ids you use):\n{refs}")
    return "\n\n".join(parts) if parts else ""


def to_anthropic_payload(request: LLMRequest, model_id: str, max_tokens: int) -> dict[str, Any]:
    """Build an Anthropic Messages API request body."""
    messages: list[dict[str, Any]] = []
    if request.conversation_context:
        for m in request.conversation_context:
            messages.append({"role": m.role, "content": m.content})
    messages.append({"role": "user", "content": _user_content(request)})

    payload: dict[str, Any] = {
        "model": model_id,
        "max_tokens": max_tokens,
        "messages": messages,
    }
    system = _system_prompt(request)
    if system:
        payload["system"] = system
    if request.temperature is not None:
        payload["temperature"] = request.temperature
    if request.stream:
        payload["stream"] = True
    return payload


def to_deepseek_payload(request: LLMRequest, model_id: str, max_tokens: int) -> dict[str, Any]:
    """Build an OpenAI-compatible Chat Completions request body for DeepSeek."""
    messages: list[dict[str, str]] = []
    system = _system_prompt(request)
    if system:
        messages.append({"role": "system", "content": system})
    if request.conversation_context:
        for m in request.conversation_context:
            messages.append({"role": m.role, "content": m.content})
    messages.append({"role": "user", "content": _user_content(request)})

    payload: dict[str, Any] = {
        "model": model_id,
        "messages": messages,
        "max_tokens": max_tokens,
    }
    if request.temperature is not None:
        payload["temperature"] = request.temperature
    if request.stream:
        payload["stream"] = True
    return payload


def to_structured_system(system: str | None, response_schema: Any) -> str:
    """Append a strict-JSON instruction to the system prompt for structured
    output. The schema is emitted as a JSON Schema so the model knows the shape;
    the actual validation happens server-side, never trusted from the model."""
    import json

    try:
        schema_json = json.dumps(response_schema.model_json_schema(), ensure_ascii=False)
    except AttributeError:
        schema_json = json.dumps(response_schema or {}, ensure_ascii=False)
    instruction = (
        "You MUST respond with a single JSON object that conforms exactly to the "
        f"following JSON Schema. No prose, no markdown fences:\n{schema_json}"
    )
    return f"{system}\n\n{instruction}" if system else instruction


def extract_text_from_anthropic(raw: dict[str, Any]) -> str:
    """Extract the concatenated text from an Anthropic Messages response."""
    blocks = raw.get("content") or []
    return "".join(b.get("text", "") for b in blocks if isinstance(b, dict))
