import pytest

import app.llm as llm

class Fake:
    def __init__(self, err=None):
        self.err, self.calls = err, 0
    def invoke(self, msgs):
        self.calls += 1
        if self.err:
            raise self.err
        return "ok"

@pytest.fixture(autouse=True)
def _reset(monkeypatch):
    llm._cool_until.clear()
    monkeypatch.setattr(llm, "RETRY_WAIT", 0)

def setup(monkeypatch, a, b):
    monkeypatch.setattr(llm, "_providers", lambda: [("a", lambda: a), ("b", lambda: b)])

def test_quota_error_moves_on_without_retry_and_parks_provider(monkeypatch):
    a, b = Fake(RuntimeError("429 RESOURCE_EXHAUSTED daily quota")), Fake()
    setup(monkeypatch, a, b)
    out, name, failures = llm.invoke_with_fallback(lambda m: m, ["hi"])
    assert (out, name, a.calls, b.calls, len(failures)) == ("ok", "b", 1, 1, 1)
    llm.invoke_with_fallback(lambda m: m, ["hi"])           # provider a is parked now
    assert a.calls == 1 and b.calls == 2

def test_transient_error_is_retried_once(monkeypatch):
    a, b = Fake(RuntimeError("503 unavailable")), Fake()
    setup(monkeypatch, a, b)
    _, name, failures = llm.invoke_with_fallback(lambda m: m, ["hi"])
    assert name == "b" and a.calls == 2 and len(failures) == 2

def test_all_failing_raises_with_every_reason(monkeypatch):
    setup(monkeypatch, Fake(RuntimeError("boom a")), Fake(RuntimeError("boom b")))
    with pytest.raises(RuntimeError, match="boom a.*boom b"):
        llm.invoke_with_fallback(lambda m: m, ["hi"])

def test_parked_provider_is_tried_last_not_skipped(monkeypatch):
    a, b = Fake(RuntimeError("429 quota")), Fake(RuntimeError("503 down"))
    setup(monkeypatch, a, b)
    with pytest.raises(RuntimeError):
        llm.invoke_with_fallback(lambda m: m, ["hi"])        # a parked, b failed twice
    b.err = None
    llm.invoke_with_fallback(lambda m: m, ["hi"])
    assert a.calls == 1 and b.calls == 3                     # b first and healthy -> a not needed
    b.err = RuntimeError("503 down")
    a.err = None
    _, name, _ = llm.invoke_with_fallback(lambda m: m, ["hi"])
    assert name == "a"                                       # b fails, parked a is the last resort

class Flaky:
    def __init__(self, errs):
        self.errs, self.calls = list(errs), 0
    def invoke(self, msgs):
        self.calls += 1
        if self.errs:
            raise self.errs.pop(0)
        return "ok"

def test_short_rate_limit_is_waited_out_on_same_provider(monkeypatch):
    slept = []
    monkeypatch.setattr(llm.time, "sleep", slept.append)
    a, b = Flaky([RuntimeError("429 Rate limit ... tokens per minute. Please try again in 2.5s.")]), Fake()
    setup(monkeypatch, a, b)
    _, name, failures = llm.invoke_with_fallback(lambda m: m, ["hi"])
    assert name == "a" and a.calls == 2 and b.calls == 0 and slept == [3.5]
    assert "retry in" in failures[0] and "org_" not in failures[0]

def test_retry_after_parsing():
    assert llm._retry_after(RuntimeError("try again in 1m3.2s")) == pytest.approx(63.2)
    assert llm._retry_after(RuntimeError("try again in 800ms")) == pytest.approx(0.8)
    assert llm._retry_after(RuntimeError("retry in 19h40m")) is None
