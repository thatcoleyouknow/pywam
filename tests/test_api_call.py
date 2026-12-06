"""Tests for the soundbar API calls."""

from __future__ import annotations

import pytest

from pywam.lib import api_call

from .conftest import payload

PWRON = "<pwron>on</pwron>"


@pytest.mark.parametrize(
    ("call", "cmd", "expected_response"),
    [
        (api_call.get_eq_mode(), "<name>GetEQMode</name>", "EQMode"),
        (
            api_call.set_eq_bass(1),
            '<name>SetEQBass</name><p type="dec" name="eqbass" val="1"/>',
            "EQBass",
        ),
        (
            api_call.set_eq_treble(1),
            '<name>SetEQTreble</name><p type="dec" name="eqtreble" val="1"/>',
            "EQTreble",
        ),
        (
            api_call.set_eq_balance(-3),
            '<name>SetEQBalance</name><p type="dec" name="eqbalance" val="-3"/>',
            "EQBalance",
        ),
        (
            api_call.set_eq_drc(True),
            '<name>SetEQDrc</name><p type="str" name="eqdrc" val="on"/>',
            "EQDrc",
        ),
        (
            api_call.set_eq_drc(False),
            '<name>SetEQDrc</name><p type="str" name="eqdrc" val="off"/>',
            "EQDrc",
        ),
        (
            api_call.set_sleep_timer("start", 1),
            '<name>SetSleepTimer</name><p type="str" name="option" val="start"/>'
            '<p type="dec" name="sleeptime" val="1"/>',
            "SleepTime",
        ),
    ],
)
def test_call_payload(call: api_call.ApiCall, cmd: str, expected_response: str) -> None:
    """Calls produce the recorded command and wait for the recorded reply."""
    assert payload(call) == f"/UIC?cmd={cmd}"
    assert call.api_type == "UIC"
    assert call.pwron is False
    assert call.user_check is False
    assert call.expected_response == expected_response


def test_set_eq_drc_timeout() -> None:
    """DRC replies take about 1.2 s, so it gets a longer timeout."""
    assert api_call.set_eq_drc(True).timeout_multiple == 2
    assert api_call.set_eq_bass(1).timeout_multiple == 1


def test_power_on() -> None:
    """power_on wakes with the pwron prefix and does not wait for a reply."""
    call = api_call.power_on("optical")
    assert payload(call) == (
        f"/UIC?cmd={PWRON}<name>SetFunc</name>"
        '<p type="str" name="function" val="optical"/>'
    )
    assert call.pwron is True
    assert call.expected_response == ""


def test_existing_7band_value_payload() -> None:
    """The existing 7 band call matches the recorded command."""
    call = api_call.set_7band_eq_value(0, 2, 0, 0, 0, 0, 0, 0)
    expected = "".join(
        [
            "<name>Set7bandEQValue</name>",
            '<p type="dec" name="presetindex" val="0"/>',
            '<p type="dec" name="eqvalue1" val="2"/>',
            *(f'<p type="dec" name="eqvalue{i}" val="0"/>' for i in range(2, 8)),
        ]
    )
    assert payload(call) == f"/UIC?cmd={expected}"
    assert call.expected_response == "7bandEQValue"
