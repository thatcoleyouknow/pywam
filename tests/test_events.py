"""Tests for soundbar events and attributes, using the recorded replies."""

from __future__ import annotations

from pywam.speaker import Speaker

SEVEN_BANDS_2_0 = (
    "<eqvalue1>2</eqvalue1><eqvalue2>0</eqvalue2><eqvalue3>0</eqvalue3>"
    "<eqvalue4>0</eqvalue4><eqvalue5>0</eqvalue5><eqvalue6>0</eqvalue6>"
    "<eqvalue7>0</eqvalue7>"
)


def test_unknown_state(speaker: Speaker) -> None:
    """Nothing is known before the speaker has answered."""
    attr = speaker.attribute
    assert attr.eq_bass is None
    assert attr.eq_treble is None
    assert attr.eq_balance is None
    assert attr.eq_drc is None
    assert attr.eq_values is None


def test_eq_mode(speaker: Speaker, feed) -> None:
    """EQMode fills bass, treble, balance and DRC."""
    feed(
        "EQMode",
        "<eqbass>0</eqbass><eqtreble>0</eqtreble><eqbalance>0</eqbalance>"
        "<eqdrc>off</eqdrc>",
    )
    attr = speaker.attribute
    assert attr.eq_bass == 0
    assert attr.eq_treble == 0
    assert attr.eq_balance == 0
    assert attr.eq_drc is False


def test_single_eq_events(speaker: Speaker, feed) -> None:
    """Replies to the setters update the matching attribute only."""
    feed("EQBass", "<eqbass>1</eqbass>")
    attr = speaker.attribute
    assert (attr.eq_bass, attr.eq_treble, attr.eq_balance) == (1, None, None)
    feed("EQTreble", "<eqtreble>-2</eqtreble>")
    feed("EQBalance", "<eqbalance>1</eqbalance>")
    assert (attr.eq_bass, attr.eq_treble, attr.eq_balance) == (1, -2, 1)
    feed("EQDrc", "<eqdrc>on</eqdrc>")
    assert attr.eq_drc is True
    feed("EQDrc", "<eqdrc>off</eqdrc>")
    assert attr.eq_drc is False


def test_current_eq_mode(speaker: Speaker, feed) -> None:
    """CurrentEQMode gives the seven band values and the preset index."""
    feed(
        "CurrentEQMode",
        f"<presetindex>0</presetindex><presetname>None</presetname>{SEVEN_BANDS_2_0}",
    )
    assert speaker.attribute.eq_values == [2, 0, 0, 0, 0, 0, 0]
    assert speaker.attribute._presetindex == "0"


def test_7band_eq_value(speaker: Speaker, feed) -> None:
    """7bandEQValue gives the seven band values and the preset index."""
    feed("7bandEQValue", f"<presetindex>0</presetindex>{SEVEN_BANDS_2_0}")
    assert speaker.attribute.eq_values == [2, 0, 0, 0, 0, 0, 0]
    assert speaker.attribute._presetindex == "0"
    assert speaker.attribute.sound_mode is None


def test_subscriber_is_notified(speaker: Speaker, feed) -> None:
    """A change of a tone attribute is reported to subscribers."""
    changes: list[dict] = []
    speaker.events.register_subscriber(changes.append, info_level=1)
    feed("EQBass", "<eqbass>1</eqbass>")
    assert changes == [{"eq_bass": 1}]
    # Same value again is not a change.
    feed("EQBass", "<eqbass>1</eqbass>")
    assert len(changes) == 1


def test_wake_reply_is_volume_level(speaker: Speaker, feed) -> None:
    """The recorded wake-from-standby reply is handled as a volume event."""
    feed("VolumeLevel", "<volume>14</volume>")
    assert speaker.attribute._volume == "14"
