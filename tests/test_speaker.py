"""Tests for the soundbar methods in Speaker."""

from __future__ import annotations

import pytest

from pywam.lib import api_call
from pywam.lib.api_response import ApiResponse
from pywam.lib.exceptions import ApiCallTimeoutError, PywamError
from pywam.speaker import Speaker

from .conftest import payload, sent_calls


def _known_eq(feed, values: list[int], presetindex: int = 0) -> None:
    body = f"<presetindex>{presetindex}</presetindex><presetname>None</presetname>"
    body += "".join(f"<eqvalue{i}>{v}</eqvalue{i}>" for i, v in enumerate(values, 1))
    feed("CurrentEQMode", body)


# ----------------------------------------------------------------------
# Tone controls
# ----------------------------------------------------------------------
@pytest.mark.parametrize(
    ("method", "name", "arg"),
    [
        ("set_bass", "SetEQBass", "eqbass"),
        ("set_treble", "SetEQTreble", "eqtreble"),
        ("set_balance", "SetEQBalance", "eqbalance"),
    ],
)
@pytest.mark.parametrize("value", [-6, 0, 6])
async def test_tone_setters(
    speaker: Speaker, method: str, name: str, arg: str, value: int
) -> None:
    """Valid values are sent."""
    await getattr(speaker, method)(value)
    (call,) = sent_calls(speaker)
    assert (
        payload(call)
        == f'/UIC?cmd=<name>{name}</name><p type="dec" name="{arg}" val="{value}"/>'
    )


@pytest.mark.parametrize("method", ["set_bass", "set_treble", "set_balance"])
async def test_tone_setters_range(speaker: Speaker, method: str) -> None:
    """Values outside -6..6 are refused without sending anything."""
    for bad in (-7, 7, 100):
        with pytest.raises(ValueError):
            await getattr(speaker, method)(bad)
    with pytest.raises(TypeError):
        await getattr(speaker, method)("1")
    speaker.client.request.assert_not_awaited()


@pytest.mark.parametrize("on", [True, False])
async def test_set_drc(speaker: Speaker, on: bool) -> None:
    """DRC is sent as on/off."""
    await speaker.set_drc(on)
    (call,) = sent_calls(speaker)
    assert payload(call) == (
        f'/UIC?cmd=<name>SetEQDrc</name><p type="str" name="eqdrc" val="{"on" if on else "off"}"/>'
    )


async def test_set_drc_type(speaker: Speaker) -> None:
    """DRC needs a boolean."""
    with pytest.raises(TypeError):
        await speaker.set_drc("on")  # type: ignore[arg-type]
    speaker.client.request.assert_not_awaited()


# ----------------------------------------------------------------------
# EQ band
# ----------------------------------------------------------------------
async def test_set_eq_band_keeps_other_values(speaker: Speaker, feed) -> None:
    """Only the chosen band changes. The others and the preset index stay."""
    _known_eq(feed, [1, -2, 3, -4, 5, -6, 0], presetindex=3)
    await speaker.set_eq_band(4, 6)
    (call,) = sent_calls(speaker)
    assert call.method == "Set7bandEQValue"
    assert call.args == [
        ("presetindex", 3, "dec"),
        ("eqvalue1", 1, "dec"),
        ("eqvalue2", -2, "dec"),
        ("eqvalue3", 3, "dec"),
        ("eqvalue4", 6, "dec"),
        ("eqvalue5", 5, "dec"),
        ("eqvalue6", -6, "dec"),
        ("eqvalue7", 0, "dec"),
    ]
    assert call.expected_response == "7bandEQValue"


@pytest.mark.parametrize(("band", "value"), [(0, 0), (8, 0), (1, -7), (7, 7)])
async def test_set_eq_band_range(speaker: Speaker, feed, band: int, value: int) -> None:
    """Band and value ranges are checked."""
    _known_eq(feed, [0] * 7)
    with pytest.raises(ValueError):
        await speaker.set_eq_band(band, value)
    speaker.client.request.assert_not_awaited()


async def test_set_eq_band_unknown_eq(speaker: Speaker) -> None:
    """Without known current values nothing is sent."""
    with pytest.raises(PywamError):
        await speaker.set_eq_band(1, 0)
    speaker.client.request.assert_not_awaited()


# ----------------------------------------------------------------------
# Power
# ----------------------------------------------------------------------
async def test_turn_on_uses_current_function(speaker: Speaker, feed) -> None:
    """The bar is woken by selecting the function it is on."""
    feed("CurrentFunc", "<function>hdmi</function><submode>None</submode>")
    await speaker.turn_on()
    (call,) = sent_calls(speaker)
    assert payload(call) == (
        "/UIC?cmd=<pwron>on</pwron><name>SetFunc</name>"
        '<p type="str" name="function" val="hdmi"/>'
    )
    assert call.expected_response == ""


async def test_turn_on_falls_back_to_optical(speaker: Speaker) -> None:
    """Unknown function falls back to optical."""
    await speaker.turn_on()
    (call,) = sent_calls(speaker)
    assert call.args == [("function", "optical", "str")]
    assert call.pwron is True


async def test_turn_off_starts_one_minute_timer(speaker: Speaker) -> None:
    """Turning off starts a sleep timer of one minute."""
    await speaker.turn_off()
    (call,) = sent_calls(speaker)
    assert payload(call) == (
        '/UIC?cmd=<name>SetSleepTimer</name><p type="str" name="option" val="start"/>'
        '<p type="dec" name="sleeptime" val="1"/>'
    )
    assert call.pwron is False


# ----------------------------------------------------------------------
# Update
# ----------------------------------------------------------------------
async def test_update_speaker_settings_requests_eq_mode(speaker: Speaker) -> None:
    """GetEQMode is requested with the other settings."""
    await speaker.update_speaker_settings()
    methods = [c.method for c in sent_calls(speaker)]
    assert "GetEQMode" in methods


async def test_update_speaker_settings_ignores_missing_eq_mode(
    speaker: Speaker,
) -> None:
    """Speakers that do not answer GetEQMode do not break the update."""

    async def request(call: api_call.ApiCall) -> ApiResponse:
        if call.method == "GetEQMode":
            raise ApiCallTimeoutError("No response from speaker")
        return ApiResponse(success=True)

    speaker.client.request.side_effect = request
    await speaker.update_speaker_settings()
    assert "GetEQMode" in [c.method for c in sent_calls(speaker)]
