import os

import pytest

FIXTURES = os.path.join(os.path.dirname(__file__), "..", "fixtures")


@pytest.fixture(autouse=True)
def _isolated_redact_key(monkeypatch):
    """Keep CLI redaction deterministic in tests without touching ~/.swapgate."""
    monkeypatch.setenv("SWAPGATE_REDACT_KEY", "swapgate-test-redact-key-v1")
