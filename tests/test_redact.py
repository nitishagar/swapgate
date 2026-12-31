"""G0: redaction unit tests."""

import pytest

from swapgate.redact import Redactor
from swapgate.traces import TraceEvent

KEY = b"test-redact-key"


def _redactor(profile: str = "default", key: bytes = KEY) -> Redactor:
    return Redactor(profile, key=key)


def test_redactor_requires_explicit_key():
    with pytest.raises(ValueError):
        Redactor("default")
    with pytest.raises(ValueError):
        Redactor("default", key=b"")


def test_default_profile_redacts_email_and_key():
    r = _redactor()
    out = r.redact_text("mail bob@example.com key sk-abcdef123456 done")
    assert "bob@example.com" not in out
    assert "sk-abcdef123456" not in out
    assert "<EMAIL_" in out and "<API_KEY_" in out
    assert out.endswith("done")


def test_bharat_profile_redacts_pan_upi_phone():
    r = _redactor("bharat")
    out = r.redact_text("PAN ABCDE1234F UPI priya@okhdfc phone +91 98765 43210")
    assert "ABCDE1234F" not in out
    assert "priya@okhdfc" not in out
    assert "98765 43210" not in out
    assert "<PAN_" in out and "<UPI_" in out and "<PHONE_IN_" in out


def test_dpdp_strict_redacts_aadhaar():
    r = _redactor("dpdp-strict")
    out = r.redact_text("Aadhaar 1234 5678 9012")
    assert "1234 5678 9012" not in out
    assert "<AADHAAR_" in out


def test_default_profile_leaves_bharat_ids():
    r = _redactor()
    assert "ABCDE1234F" in r.redact_text("PAN ABCDE1234F")


def test_pseudonyms_are_deterministic():
    r = _redactor("bharat")
    assert r.redact_text("a@b.co") == r.redact_text("a@b.co")


def test_pseudonyms_differ_by_key():
    a = Redactor("default", key=b"key-one").redact_text("a@b.co")
    b = Redactor("default", key=b"key-two").redact_text("a@b.co")
    assert a != b


def test_unknown_profile_rejected():
    with pytest.raises(ValueError):
        _redactor("nsa")


def test_redact_event_covers_messages_and_output():
    r = _redactor()
    ev = TraceEvent(
        trace_id="t", model="m",
        messages=[{"role": "user", "content": "hi bob@example.com"}],
        output="bye bob@example.com",
    )
    r.redact_event(ev)
    assert "bob@example.com" not in ev.messages[0]["content"]
    assert "bob@example.com" not in ev.output


def test_redact_event_covers_tool_args_and_metadata_recursively():
    r = _redactor("bharat")
    ev = TraceEvent(
        trace_id="t", model="m",
        messages=[{"role": "user", "content": "hello"}],
        output="ok",
        tool_calls=[{
            "tool": "lookup_customer",
            "args": {
                "email": "priya@example.com",
                "pan": "ABCDE1234F",
                "nested": {"upi": "priya@okhdfc", "count": 3},
                "list": ["contact +91 98765 43210", 5],
            },
            "policy_decision": {"action": "allow", "probability": 0.9},
        }],
        metadata={"session": "priya@example.com", "source": "sec-mcp", "n": 1},
    )
    r.redact_event(ev)
    import json
    blob = json.dumps(ev.to_dict())
    for raw in ("priya@example.com", "ABCDE1234F", "priya@okhdfc", "98765 43210"):
        assert raw not in blob
    assert "<EMAIL_" in blob and "<PAN_" in blob and "<UPI_" in blob and "<PHONE_IN_" in blob
    assert ev.tool_calls[0]["tool"] == "lookup_customer"
    assert ev.tool_calls[0]["args"]["nested"]["count"] == 3
    assert ev.tool_calls[0]["args"]["list"][1] == 5
    assert ev.metadata["source"] == "sec-mcp" and ev.metadata["n"] == 1
