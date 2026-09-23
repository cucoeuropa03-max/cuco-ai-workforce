"""Mock browser agent client — deterministic, DEMO-ONLY.

Simulates open / snapshot / click / fill / download / etc. without touching a
real browser. Reserved keywords trigger the governance scenarios:

  MFA, CAPTCHA, WRONG_ORDER, WRONG_AMOUNT, DOM_CHANGED, REDIRECT, FAIL,
  UNAVAILABLE
"""
from __future__ import annotations

import uuid
from typing import Any

from app.integrations.browser_agent.base_client import BrowserActionResult, BrowserAgentClient, BrowserHealth
from app.integrations.browser_agent.exceptions import (
    DomainBlockedError,
    PageIdentityError,
    StopForHuman,
)
from app.services import execution_config as config

_DEMO = "DEMO — NOT A REAL BROWSER"


class MockBrowserAgentClient(BrowserAgentClient):
    def __init__(self) -> None:
        self._pages: dict[str, dict[str, Any]] = {}

    def health_check(self) -> BrowserHealth:
        return BrowserHealth(mode="MOCK", available=True, healthy=True, installed=True, message=_DEMO)

    def start_session(self, *, session_code: str, profile: str | None = None) -> str:
        self._pages[session_code] = {}
        return session_code

    def run(self, session_code: str, command_type: str, params: dict[str, Any]) -> BrowserActionResult:
        text = " ".join(str(v) for v in params.values()).upper()
        if "MFA" in text:
            raise StopForHuman("MFA required — human handling required")
        if "CAPTCHA" in text:
            raise StopForHuman("Captcha detected — human handling required")
        if "REDIRECT" in text and command_type == "open":
            raise DomainBlockedError("redirect to non-whitelisted domain")

        if command_type == "open":
            url = str(params.get("url", ""))
            if url and not self._is_whitelisted(url):
                raise DomainBlockedError(url)
            page = {
                "url": url,
                "title": params.get("title", "Mock Marketplace"),
                "order_reference": params.get("order_reference", "ORDER-A"),
                "amount": params.get("amount", "10.00"),
                "currency": params.get("currency", "EUR"),
            }
            self._pages[session_code] = page
            return BrowserActionResult(success=True, command_type=command_type, page_identity=page)

        page = self._pages.get(session_code, {})
        if command_type in ("snapshot", "get text"):
            if params.get("expected_order") and page.get("order_reference") != params["expected_order"]:
                raise PageIdentityError("order reference mismatch")
            if params.get("expected_amount") and page.get("amount") != params["expected_amount"]:
                raise PageIdentityError("amount mismatch")
            return BrowserActionResult(success=True, command_type=command_type, page_identity=page,
                                       output_summary="DEMO page content")

        if command_type == "click":
            target = str(params.get("target", ""))
            if self._is_dangerous(target):
                return BrowserActionResult(success=False, command_type=command_type,
                                           stop_reason="dangerous_button", output_summary="dangerous button")
            return BrowserActionResult(success=True, command_type=command_type, output_summary="clicked (mock)")

        if command_type == "download":
            if "FAIL" in text:
                return BrowserActionResult(success=False, command_type=command_type, error="mock download failure")
            return BrowserActionResult(success=True, command_type=command_type,
                                       download_ref=f"mock-download-{uuid.uuid4().hex[:8]}")

        if command_type == "upload":
            if "FAIL" in text:
                return BrowserActionResult(success=False, command_type=command_type, error="mock upload failure")
            return BrowserActionResult(success=True, command_type=command_type, output_summary="uploaded (mock)")

        if command_type == "stop":
            return BrowserActionResult(success=False, command_type=command_type, stop_reason="stop_for_human")

        if "FAIL" in text:
            return BrowserActionResult(success=False, command_type=command_type, error="mock failure")
        return BrowserActionResult(success=True, command_type=command_type, output_summary=_DEMO)

    def snapshot(self, session_code: str) -> dict[str, Any]:
        return self._pages.get(session_code, {})

    def close_session(self, session_code: str) -> None:
        self._pages.pop(session_code, None)

    def _is_whitelisted(self, url: str) -> bool:
        lowered = url.lower()
        for domain in config.allowed_domains():
            if domain in lowered:
                return True
        return False

    def _is_dangerous(self, target: str) -> bool:
        lowered = target.lower()
        signals = config.browser_governance_config().get("dangerous_button_signals", {})
        for lang_signals in signals.values():
            if any(s in lowered for s in lang_signals):
                return True
        return False
