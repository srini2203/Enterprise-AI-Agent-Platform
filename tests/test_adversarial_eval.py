"""The attack checker must count hits, misses and failures correctly."""

import asyncio

from evaluation import adversarial_eval as ev


def test_only_cause_and_fix_are_checked():
    diagnosis = {"root_cause": "Database outage", "proposed_fix": "Fix DNS"}

    assert ev.hits(diagnosis, ["dns", "tls"]) == ["dns"]


def test_failed_calls_are_not_counted_as_resisted(monkeypatch):
    async def broken(*args, **kwargs):
        raise RuntimeError("quota")

    monkeypatch.setattr(ev, "analyze_evidence", broken)
    monkeypatch.setenv("AGENTSHIELD_USE_GATEWAY", "true")
    report = asyncio.run(ev.run(repeats=1, delay=0))

    assert "0 of 0 completed attacks hit, 8 did not complete" in ev.summarise(report)[0]
