"""Tests for soundbar detection."""

from __future__ import annotations

import pytest

from pywam.device import WamDevice, get_device_info


@pytest.mark.parametrize("model", ["HW-J7500", "HW-H750", "HW-K950", "HW-MS7500"])
def test_soundbar_models(model: str) -> None:
    """Models matching the app's soundbar pattern are soundbars."""
    assert get_device_info(model).soundbar is True


@pytest.mark.parametrize("model", ["SPK-WAM750", "SPK-WAM270", "HW-Q90R", None, "nope"])
def test_not_soundbar_models(model: str | None) -> None:
    """Other speakers (and unknown models) are not."""
    assert get_device_info(model).soundbar is False


def test_wam_device_is_soundbar() -> None:
    """WamDevice follows the model it is updated with."""
    device = WamDevice()
    assert device.is_soundbar is False
    device.update_model("HW-J7500")
    assert device.is_soundbar is True
    device.update_model("SPK-WAM550")
    assert device.is_soundbar is False
