"""LLM Intelligence Layer (Phase 8).

Provider abstraction, model discovery/registry, routing, resilience
(circuit breaker / retry / rate limit) and structured-output schemas. All model
calls happen in the backend; API keys live only in environment variables.
"""
