"""PII pseudonymiser (lexvault-style): deterministic, profile-driven, offline.

Patterns are replaced with stable pseudonyms (`<EMAIL_a1b2c3>`) derived from
HMAC-SHA256 over (key, label, value), so clustering and evals stay stable
while raw PII never lands in stored traces.
"""

from __future__ import annotations

import hashlib
import hmac
import os
import re
from dataclasses import dataclass

from .traces import TraceEvent

_PATTERNS: dict[str, list[str]] = {
    "EMAIL": [r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}"],
    "PHONE_IN": [r"(?:\+91[\s-]?)?[6-9]\d{4}[\s-]?\d{5}"],
    "PHONE_GENERIC": [r"\+\d{1,3}[\s-]?\d{3,}[\s-]?\d{3,}"],
    "PAN": [r"\b[A-Z]{5}[0-9]{4}[A-Z]\b"],
    "AADHAAR": [r"\b\d{4}[\s-]?\d{4}[\s-]?\d{4}\b"],
    "UPI": [r"\b[A-Za-z0-9._-]{2,}@[A-Za-z]{2,}\b"],
    "IP": [r"\b(?:\d{1,3}\.){3}\d{1,3}\b"],
    "API_KEY": [r"\b(?:sk-|xox[bap]-|ghp_|gho_)[A-Za-z0-9_-]{8,}\b"],
}

PROFILES: dict[str, list[str]] = {
    "default": ["EMAIL", "PHONE_GENERIC", "API_KEY", "IP"],
    "bharat": ["EMAIL", "PHONE_IN", "PAN", "AADHAAR", "UPI", "API_KEY", "IP"],
    "dpdp-strict": ["EMAIL", "PHONE_IN", "PHONE_GENERIC", "PAN", "AADHAAR", "UPI", "API_KEY", "IP"],
}


def default_key_path() -> str:
    """Per-user redaction key file (created once, owner-only)."""
    return os.path.join(os.path.expanduser("~"), ".swapgate", "redact.key")


def resolve_key(key_env: str = "") -> bytes:
    """Resolve the redaction key: explicit env name, SWAPGATE_REDACT_KEY, key file.

    A named env var that is unset or empty raises ValueError (never falls back).
    The default key file is created once with mode 0600 and is never printed.
    """
    if key_env:
        value = os.environ.get(key_env, "")
        if not value:
            raise ValueError(f"redact key env var {key_env} is unset or empty")
        return value.encode("utf-8")
    value = os.environ.get("SWAPGATE_REDACT_KEY", "")
    if value:
        return value.encode("utf-8")
    # Local import keeps redact importable without receipt at module load.
    from .receipt import load_or_create_key

    return load_or_create_key(default_key_path())


@dataclass
class Redactor:
    profile: str = "default"
    key: bytes | None = None

    def __post_init__(self) -> None:
        if self.profile not in PROFILES:
            raise ValueError(f"unknown redact profile: {self.profile}")
        if not self.key:
            raise ValueError("Redactor requires an explicit key (use resolve_key() in the CLI)")
        self._compiled = [
            (label, re.compile(pattern))
            for label in PROFILES[self.profile]
            for pattern in _PATTERNS[label]
        ]

    def pseudonym(self, label: str, value: str) -> str:
        digest = hmac.new(self.key, f"{label}:{value}".encode(), hashlib.sha256).hexdigest()
        return f"<{label}_{digest[:6]}>"

    def redact_text(self, text: str) -> str:
        for label, pattern in self._compiled:
            text = pattern.sub(lambda m: self.pseudonym(label, m.group(0)), text)
        return text

    def redact_value(self, value):
        """Recursively pseudonymise string values in dicts/lists/tuples."""
        if isinstance(value, str):
            return self.redact_text(value)
        if isinstance(value, list):
            return [self.redact_value(v) for v in value]
        if isinstance(value, tuple):
            return tuple(self.redact_value(v) for v in value)
        if isinstance(value, dict):
            return {k: self.redact_value(v) for k, v in value.items()}
        return value

    def redact_event(self, event: TraceEvent) -> TraceEvent:
        event.messages = [
            {"role": m.get("role", "user"), "content": self.redact_text(m.get("content", ""))}
            for m in event.messages
        ]
        event.output = self.redact_text(event.output)
        event.tool_calls = [self.redact_value(call) for call in event.tool_calls]
        event.metadata = {k: self.redact_value(v) for k, v in event.metadata.items()}
        return event
