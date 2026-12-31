"""G1: CLI end-to-end tests (capture -> build-evals -> compare -> report -> verify)."""

import json
import os

from conftest import FIXTURES

from swapgate.cli import EXIT_ERROR, EXIT_GATE_FAIL, EXIT_OK, main
from swapgate.evals import load_suite


def _capture(tmp_path, source="litellm", redact=""):
    out = str(tmp_path / "events.jsonl")
    argv = ["capture", "--from", source,
            "--in", os.path.join(FIXTURES, f"traces-{source}.jsonl"),
            "--out", out]
    if redact:
        argv += ["--redact", redact]
    assert main(argv) == EXIT_OK
    with open(out, encoding="utf-8") as fh:
        return [json.loads(line) for line in fh]


def test_capture_litellm_counts(tmp_path, capsys):
    events = _capture(tmp_path)
    assert len(events) == 4
    assert "skipped 1" in capsys.readouterr().out


def test_capture_redacts_pii(tmp_path):
    events = _capture(tmp_path, redact="bharat")
    blob = json.dumps(events)
    assert "priya@example.com" not in blob
    assert "ABCDE1234F" not in blob
    assert "<EMAIL_" in blob and "<PAN_" in blob


def test_capture_all_sources_parse(tmp_path):
    assert len(_capture(tmp_path, "otel")) == 2
    assert len(_capture(tmp_path, "secmcp")) == 2


def test_build_evals_pending_then_approve(tmp_path):
    _capture(tmp_path)
    suite_path = str(tmp_path / "suite.json")
    assert main(["build-evals", "--in", str(tmp_path / "events.jsonl"),
                 "--out", suite_path, "--name", "cli"]) == EXIT_OK
    assert os.path.exists(str(tmp_path / "suite.pending.json"))
    assert not os.path.exists(suite_path)
    assert main(["build-evals", "--in", str(tmp_path / "events.jsonl"),
                 "--out", suite_path, "--approve"]) == EXIT_OK
    assert load_suite(suite_path).name == "cli"


def test_build_evals_approve_without_pending_fails(tmp_path):
    assert main(["build-evals", "--in", os.path.join(FIXTURES, "traces-litellm.jsonl"),
                 "--out", str(tmp_path / "s.json"), "--approve"]) != EXIT_OK


def _suite_for_compare(tmp_path) -> str:
    _capture(tmp_path)
    suite_path = str(tmp_path / "suite.json")
    main(["build-evals", "--in", str(tmp_path / "events.jsonl"),
          "--out", suite_path, "--name", "cmp"])
    main(["build-evals", "--in", str(tmp_path / "events.jsonl"),
          "--out", suite_path, "--approve"])
    return suite_path


def test_compare_parity_passes(tmp_path):
    suite = _suite_for_compare(tmp_path)
    receipt = str(tmp_path / "receipt.json")
    assert main(["compare", "--suite", suite, "--baseline", "mock:parity",
                 "--candidate", "mock:parity", "--out", receipt]) == EXIT_OK
    assert os.path.exists(receipt)


def test_compare_regress_fails_gate(tmp_path):
    suite = _suite_for_compare(tmp_path)
    code = main(["compare", "--suite", suite, "--baseline", "mock:parity",
                 "--candidate", "mock:regress", "--fail-under", "0.5"])
    assert code == EXIT_GATE_FAIL


def test_compare_writes_signed_receipt_and_report(tmp_path):
    suite = _suite_for_compare(tmp_path)
    receipt = str(tmp_path / "r.json")
    report = str(tmp_path / "r.md")
    key = str(tmp_path / "k")
    code = main(["compare", "--suite", suite, "--baseline", "mock:parity",
                 "--candidate", "mock:parity", "--out", receipt, "--report", report,
                 "--key", key])
    assert code == EXIT_OK
    with open(receipt, encoding="utf-8") as fh:
        assert json.load(fh)["signature_scheme"] == "hmac-sha256-v1"
    assert os.path.exists(report)
    assert main(["verify", "--receipt", receipt, "--key", key]) == EXIT_OK


def test_verify_rejects_tampered(tmp_path):
    suite = _suite_for_compare(tmp_path)
    receipt = str(tmp_path / "r.json")
    key = str(tmp_path / "k")
    main(["compare", "--suite", suite, "--baseline", "mock:parity",
          "--candidate", "mock:parity", "--out", receipt, "--key", key])
    with open(receipt, encoding="utf-8") as fh:
        data = json.load(fh)
    data["summary"]["passed"] = False
    with open(receipt, "w", encoding="utf-8") as fh:
        json.dump(data, fh)
    assert main(["verify", "--receipt", receipt, "--key", key]) == EXIT_GATE_FAIL


def test_report_renders_both_formats(tmp_path):
    suite = _suite_for_compare(tmp_path)
    receipt = str(tmp_path / "r.json")
    main(["compare", "--suite", suite, "--baseline", "mock:parity",
          "--candidate", "mock:parity", "--out", receipt])
    md = str(tmp_path / "r.md")
    html_path = str(tmp_path / "r.html")
    assert main(["report", "--receipt", receipt, "--format", "md", "--out", md]) == EXIT_OK
    assert main(["report", "--receipt", receipt, "--format", "html", "--out", html_path]) == EXIT_OK
    with open(md, encoding="utf-8") as fh:
        assert "Swap receipt" in fh.read()
    with open(html_path, encoding="utf-8") as fh:
        assert "<html" in fh.read()


def test_report_renders_fence_breaking_receipt(tmp_path):
    from swapgate.receipt import build_receipt_body

    body = build_receipt_body(
        {"suite": "f", "suite_version": "0.1.0", "n_cases": 1, "judge": "d",
         "baseline": "b", "candidate": "c", "baseline_pass_rate": 1.0,
         "candidate_pass_rate": 0.0, "regression_gap": 1.0, "fail_under": 0.0,
         "max_regression": 1.0, "passed": False, "regressed_case_ids": ["c1"]},
        [{"case_id": "c1", "baseline_output": "ok",
          "baseline_verdict": {"passed": True, "label": "pass"},
          "candidate_output": "x ``` y", "candidate_verdict": {"passed": False, "label": "fail"},
          "regressed": True}],
    )
    receipt = str(tmp_path / "r.json")
    with open(receipt, "w", encoding="utf-8") as fh:
        json.dump(body, fh)
    out = str(tmp_path / "r.md")
    assert main(["report", "--receipt", receipt, "--format", "md", "--out", out]) == EXIT_OK
    with open(out, encoding="utf-8") as fh:
        text = fh.read()
    assert text.count("```") == 4
    assert "´´´" in text


def test_parser_exception_aborts_run_without_output(tmp_path):
    import subprocess
    import sys

    bad = str(tmp_path / "bad.jsonl")
    with open(bad, "w", encoding="utf-8") as fh:
        fh.write('{"messages": [{"role": "user", "content": "hi"}], "usage": 5}\n')
    out = str(tmp_path / "o.jsonl")
    proc = subprocess.run([sys.executable, "-m", "swapgate.cli", "capture",
                           "--from", "litellm", "--in", bad, "--out", out],
                          capture_output=True, text=True, check=False)
    assert proc.returncode != 0
    assert not os.path.exists(out)


def test_compare_unsigned_shape(tmp_path):
    suite = _suite_for_compare(tmp_path)
    receipt = str(tmp_path / "u.json")
    assert main(["compare", "--suite", suite, "--baseline", "mock:parity",
                 "--candidate", "mock:parity", "--out", receipt]) == EXIT_OK
    with open(receipt, encoding="utf-8") as fh:
        data = json.load(fh)
    assert data["signature_scheme"] == "none"
    assert data["content_hash"] == "" and data["signature"] == ""


def test_missing_input_is_error(tmp_path):
    assert main(["capture", "--from", "litellm", "--in", str(tmp_path / "nope.jsonl"),
                 "--out", str(tmp_path / "o.jsonl")]) != EXIT_OK


def test_capture_redacts_by_default_without_flag(tmp_path, monkeypatch):
    monkeypatch.delenv("SWAPGATE_REDACT_KEY", raising=False)
    monkeypatch.setenv("HOME", str(tmp_path))
    out = str(tmp_path / "events.jsonl")
    assert main(["capture", "--from", "litellm",
                 "--in", os.path.join(FIXTURES, "traces-litellm.jsonl"),
                 "--out", out]) == EXIT_OK
    with open(out, encoding="utf-8") as fh:
        blob = fh.read()
    assert "priya@example.com" not in blob
    assert "<EMAIL_" in blob
    key_path = tmp_path / ".swapgate" / "redact.key"
    assert key_path.exists()
    assert oct(key_path.stat().st_mode & 0o777) == "0o600"


def test_capture_redact_none_warns_and_keeps_raw(tmp_path, capsys):
    out = str(tmp_path / "events.jsonl")
    assert main(["capture", "--from", "litellm",
                 "--in", os.path.join(FIXTURES, "traces-litellm.jsonl"),
                 "--out", out, "--redact", "none"]) == EXIT_OK
    with open(out, encoding="utf-8") as fh:
        blob = fh.read()
    assert "priya@example.com" in blob
    assert "raw" in capsys.readouterr().err.lower()


def test_capture_same_key_gives_same_pseudonyms(tmp_path, monkeypatch):
    monkeypatch.setenv("SWAPGATE_REDACT_KEY", "stable-key-value")
    outs = []
    for name in ("a.jsonl", "b.jsonl"):
        path = str(tmp_path / name)
        assert main(["capture", "--from", "litellm",
                     "--in", os.path.join(FIXTURES, "traces-litellm.jsonl"),
                     "--out", path, "--redact", "bharat"]) == EXIT_OK
        with open(path, encoding="utf-8") as fh:
            outs.append(fh.read())
    assert outs[0] == outs[1]
    assert "<EMAIL_" in outs[0]


def test_capture_redact_key_env_flag_and_missing_env_errors(tmp_path, monkeypatch, capsys):
    monkeypatch.setenv("CUSTOM_REDACT_KEY", "custom-key-value")
    out = str(tmp_path / "events.jsonl")
    assert main(["capture", "--from", "litellm",
                 "--in", os.path.join(FIXTURES, "traces-litellm.jsonl"),
                 "--out", out, "--redact", "bharat",
                 "--redact-key-env", "CUSTOM_REDACT_KEY"]) == EXIT_OK
    with open(out, encoding="utf-8") as fh:
        forced = fh.read()
    monkeypatch.delenv("CUSTOM_REDACT_KEY")
    missing = str(tmp_path / "missing.jsonl")
    assert main(["capture", "--from", "litellm",
                 "--in", os.path.join(FIXTURES, "traces-litellm.jsonl"),
                 "--out", missing, "--redact", "bharat",
                 "--redact-key-env", "CUSTOM_REDACT_KEY"]) == EXIT_ERROR
    assert not os.path.exists(missing)
    assert "CUSTOM_REDACT_KEY" in capsys.readouterr().err
    monkeypatch.setenv("EMPTY_KEY", "")
    assert main(["capture", "--from", "litellm",
                 "--in", os.path.join(FIXTURES, "traces-litellm.jsonl"),
                 "--out", str(tmp_path / "empty.jsonl"), "--redact", "bharat",
                 "--redact-key-env", "EMPTY_KEY"]) == EXIT_ERROR
    monkeypatch.setenv("SWAPGATE_REDACT_KEY", "custom-key-value")
    via_default = str(tmp_path / "via-default.jsonl")
    assert main(["capture", "--from", "litellm",
                 "--in", os.path.join(FIXTURES, "traces-litellm.jsonl"),
                 "--out", via_default, "--redact", "bharat"]) == EXIT_OK
    with open(via_default, encoding="utf-8") as fh:
        assert fh.read() == forced


def test_usage_error_exits_1_not_gate_fail():
    import subprocess
    import sys

    proc = subprocess.run([sys.executable, "-m", "swapgate.cli", "compare"],
                          capture_output=True, text=True, check=False)
    assert proc.returncode == EXIT_ERROR
    assert "required" in proc.stderr


def test_provider_network_error_is_clean_exit_1(tmp_path, capsys):
    suite = _suite_for_compare(tmp_path)
    code = main(["compare", "--suite", suite,
                 "--baseline", "mock:parity",
                 "--candidate", "openai-compat:http://127.0.0.1:9|nope",
                 "--out", str(tmp_path / "r.json")])
    assert code == EXIT_ERROR
    err = capsys.readouterr().err
    assert "error:" in err
    assert "Traceback" not in err


def test_capture_secmcp_redacts_tool_args(tmp_path):
    src = str(tmp_path / "sec.jsonl")
    line = {
        "v": 1, "id": "sec-1", "ts": "2026-12-31T00:00:00Z", "session": "s1",
        "tool": "lookup_customer",
        "args": {"email": "priya@example.com", "pan": "ABCDE1234F",
                 "upi": "priya@okhdfc"},
        "result": "found",
        "policy_decision": {"action": "allow", "probability": 0.9},
        "latency_ms": 3,
        "llm": {"model": "m", "messages": [{"role": "user", "content": "hello"}],
                "output": "ok"},
    }
    with open(src, "w", encoding="utf-8") as fh:
        fh.write(json.dumps(line) + "\n")
    out = str(tmp_path / "events.jsonl")
    assert main(["capture", "--from", "secmcp", "--in", src,
                 "--out", out, "--redact", "bharat"]) == EXIT_OK
    with open(out, encoding="utf-8") as fh:
        blob = fh.read()
    for raw in ("priya@example.com", "ABCDE1234F", "priya@okhdfc"):
        assert raw not in blob
    assert "<EMAIL_" in blob and "<PAN_" in blob and "<UPI_" in blob


def test_compare_refuses_pending_suite(tmp_path, capsys):
    _capture(tmp_path)
    suite = str(tmp_path / "suite.json")
    assert main(["build-evals", "--in", str(tmp_path / "events.jsonl"),
                 "--out", suite, "--name", "pending"]) == EXIT_OK
    pending = str(tmp_path / "suite.pending.json")
    assert os.path.exists(pending)
    receipt = str(tmp_path / "receipt.json")
    code = main(["compare", "--suite", pending, "--baseline", "mock:parity",
                 "--candidate", "mock:parity", "--out", receipt])
    assert code == EXIT_ERROR
    assert not os.path.exists(receipt)
    assert "approv" in capsys.readouterr().err.lower()


def test_compare_refuses_unapproved_suite(tmp_path, capsys):
    from swapgate.evals import EvalCase, EvalSuite, save_suite

    suite = str(tmp_path / "unapproved.json")
    save_suite(EvalSuite(name="draft", cases=[
        EvalCase(id="c1", input=[{"role": "user", "content": "hi"}],
                 rubric=[{"type": "min_length", "value": 1}]),
    ]), suite)
    receipt = str(tmp_path / "receipt.json")
    code = main(["compare", "--suite", suite, "--baseline", "mock:parity",
                 "--candidate", "mock:parity", "--out", receipt])
    assert code == EXIT_ERROR
    assert not os.path.exists(receipt)
    assert "approv" in capsys.readouterr().err.lower()
