"""Tests for sending power_on through the client, with a mocked socket."""

from __future__ import annotations

import urllib.parse
from unittest.mock import AsyncMock, MagicMock, patch

from pywam.lib import api_call
from pywam.speaker import Speaker


async def test_power_on_does_not_wait_for_reply(speaker: Speaker) -> None:
    """power_on writes the request and returns without waiting."""
    client = speaker.client
    # Make the client think it is connected and listening. No real socket.
    client._event_reader = MagicMock()
    client._event_writer = MagicMock()
    client._listening.set()

    writer = MagicMock()
    writer.drain = AsyncMock()
    with patch(
        "pywam.client.asyncio.open_connection",
        AsyncMock(return_value=(MagicMock(), writer)),
    ):
        response = await type(client).request(client, api_call.power_on("optical"))

    writer.write.assert_called_once()
    sent = urllib.parse.unquote(writer.write.call_args.args[0].decode())
    assert sent.startswith(
        "GET /UIC?cmd=<pwron>on</pwron><name>SetFunc</name>"
        '<p type="str" name="function" val="optical"/>'
    )
    assert response.success is False  # empty ApiResponse
    assert client._response_queue is None
