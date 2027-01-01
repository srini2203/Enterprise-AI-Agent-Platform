"""A model reply with trailing text must not crash an investigation."""

import pytest

from app.gateway_client import _parse_first_object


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
