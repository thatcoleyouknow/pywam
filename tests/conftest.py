"""Shared fixtures for the pywam tests.

No test talks to a real speaker. ``WamClient.request`` is replaced by a
mock, and the replies are the XML recorded from a HW-J7500 (firmware
HW-J7500WWB-3117.2).
"""

from __future__ import annotations

import urllib.parse
from unittest.mock import AsyncMock

import pytest

from pywam.lib.api_call import ApiCall
from pywam.lib.api_response import ApiResponse, api_decode
from pywam.speaker import Speaker

# Documentation address (RFC 5737). Never contacted.
TEST_IP = "192.0.2.10"


def reply_xml(method: str, body: str) -> str:
    """Wrap a recorded response body in the usual UIC envelope."""
    return (
        "<UIC>"
        f"<method>{method}</method>"
        "<version>1.0</version>"
        f"<speakerip>{TEST_IP}</speakerip>"
        "<user_identifier>public</user_identifier>"
        f'<response result="ok">{body}</response>'
        "</UIC>"
    )


def decode_reply(method: str, body: str) -> ApiResponse:
    """Parse a recorded reply the same way the client does."""
    return api_decode(reply_xml(method, body))


def payload(call: ApiCall) -> str:
    """Return the URL-decoded command of an ApiCall."""
    return urllib.parse.unquote(call.url)


def sent_calls(speaker: Speaker) -> list[ApiCall]:
    """Return the ApiCalls given to the mocked ``WamClient.request``."""
    return [c.args[0] for c in speaker.client.request.await_args_list]  # type: ignore[attr-defined]


@pytest.fixture
def speaker() -> Speaker:
    """Speaker with a mocked client. Nothing is ever sent."""
    spk = Speaker(TEST_IP)
    spk.client.request = AsyncMock(return_value=ApiResponse(success=True))  # type: ignore[method-assign]
    return spk


@pytest.fixture
def feed(speaker: Speaker):
    """Feed a recorded reply through the event handler of the speaker."""

    def _feed(method: str, body: str) -> None:
        speaker.events.receiver(decode_reply(method, body))

    return _feed
