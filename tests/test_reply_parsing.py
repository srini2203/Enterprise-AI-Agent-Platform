"""A model reply with trailing text must not crash an investigation."""

import asyncio

import pytest

from app.gateway_client import _parse_first_object
from evaluation.platform_eval import _with_retries


@pytest.mark.parametrize(
    "reply",
    [
        '{"a": 1}',
        '{"a": 1}\n}',
        '{"a": 1}{"a": 2}',
        '```json\n{"a": 1}\n```',
        'Here is the result: {"a": 1} Hope this helps.',
    ],
)
def test_first_object_is_used(reply):
    assert _parse_first_object(reply) == {"a": 1}


def test_reply_without_json_is_rejected():
    with pytest.raises(ValueError):
        _parse_first_object("no object here")


def test_a_short_provider_failure_is_retried():
    calls = []

    async def flaky():
        calls.append(1)
        if len(calls) < 3:
            raise RuntimeError("busy")
        return {"ok": True}

    assert asyncio.run(_with_retries(flaky, waits=(0, 0))) == {"ok": True}
    assert len(calls) == 3
