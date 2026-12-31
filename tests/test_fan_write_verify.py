"""Fan write read-back, hand-back confirmation, and the full-speed override.

Everything runs against fixture trees; no test touches real fan controls.
"""

from __future__ import annotations

import json
from importlib.machinery import SourceFileLoader
from pathlib import Path

import pytest

DAEMON = Path(__file__).resolve().parents[1] / "plugins/lukedaduke.fan/bin/omarchy-fan-daemon"
PARAM = "sys/module/macsmc_hwmon/parameters/fan_control"


def load():
    return SourceFileLoader("fan_write_verify", str(DAEMON)).load_module()


def macsmc_tree(root: Path, temp: int | None) -> Path:
    hw = root / "sys/class/hwmon/hwmon1"
    hw.mkdir(parents=True)
    (hw / "name").write_text("macsmc_hwmon")
    for n in (1, 2):
        for suffix, value in (("target", "0"), ("min", "1499"), ("max", "5000")):
            (hw / f"fan{n}_{suffix}").write_text(value)
    if temp is not None:
        (hw / "temp1_label").write_text("SoC Die Temperature")
        (hw / "temp1_input").write_text(str(temp * 1000))
    param = root / PARAM
    param.parent.mkdir(parents=True)
    param.write_text("N")
    return hw


def ignore_speed_writes(monkeypatch, daemon) -> list[tuple[str, str]]:
    """Writes succeed, but a non-zero fan target never reads back."""
    writes: list[tuple[str, str]] = []
    real = daemon._write_attr

    def write(path, value):
        writes.append((path.name, value))
        if path.name.endswith("_target") and value != "0":
            return True
        return real(path, value)

    monkeypatch.setattr(daemon, "_write_attr", write)
    return writes


def status(root: Path) -> dict:
    return json.loads((root / "run/omarchy-fan/status.json").read_text())


# 90C and a lost reading: full speed, and control is never given up.
@pytest.mark.parametrize("temp", [90, None], ids=["critical", "reading-lost"])
def test_override_drives_full_speed_and_keeps_control(tmp_path, temp):
    daemon = load()
    hw = macsmc_tree(tmp_path, temp)
    daemon.FanHelper(root=tmp_path, uid=-1).tick()
    assert [(hw / f"fan{n}_target").read_text() for n in (1, 2)] == ["5000", "5000"]
    assert (tmp_path / PARAM).read_text() == "Y"
    assert status(tmp_path)["mode"] == "high"
    assert status(tmp_path)["manual_control_verified"] is True


@pytest.mark.parametrize("temp", [90, None], ids=["critical", "reading-lost"])
def test_unverified_full_speed_is_retried_not_handed_back(tmp_path, monkeypatch, temp):
    daemon = load()
    macsmc_tree(tmp_path, temp)
    writes = ignore_speed_writes(monkeypatch, daemon)
    helper = daemon.FanHelper(root=tmp_path, uid=-1)
    helper.tick()
    helper.tick()
    assert writes.count(("fan1_target", "5000")) == 2
    assert not [w for w in writes if w[1] in ("0", "N")]
    assert (tmp_path / PARAM).read_text() == "Y"
    assert status(tmp_path)["controllable"] is False
    assert status(tmp_path)["manual_control_verified"] is False
    assert "retrying" in status(tmp_path)["error"]


def test_unverified_write_below_critical_hands_back(tmp_path, monkeypatch):
    daemon = load()
    macsmc_tree(tmp_path, 70)
    ignore_speed_writes(monkeypatch, daemon)
    daemon.FanHelper(root=tmp_path, uid=-1).tick()
    assert (tmp_path / PARAM).read_text() == "N"
    assert status(tmp_path)["error"] == "Fan write could not be verified"


def test_handback_command_fails_until_firmware_control_is_confirmed(tmp_path, monkeypatch):
    daemon = load()
    hw = macsmc_tree(tmp_path, 60)
    assert daemon.set_fan_speed("macsmc", hw, 255, tmp_path)
    real = daemon._write_attr
    # fan_control silently stays Y.
    monkeypatch.setattr(daemon, "_write_attr",
                        lambda p, v: True if v == "N" else real(p, v))
    assert daemon.main(["handback", "--root", str(tmp_path)]) == 1
    monkeypatch.setattr(daemon, "_write_attr", real)
    assert daemon.main(["handback", "--root", str(tmp_path)]) == 0
    assert (tmp_path / PARAM).read_text() == "N"


def test_handback_writes_nothing_to_never_driven_fans(tmp_path, monkeypatch):
    daemon = load()
    hw = macsmc_tree(tmp_path, 60)
    for target in hw.glob("fan*_target"):
        target.chmod(0o444)  # as probed: never unlocked
    writes = []
    monkeypatch.setattr(daemon, "_write_attr", lambda p, v: writes.append(p) or True)
    assert daemon.main(["handback", "--root", str(tmp_path)]) == 0
    assert writes == []


def dell_tree(root: Path, enable_mode: int = 0o644) -> Path:
    hw = root / "sys/class/hwmon/hwmon1"
    hw.mkdir(parents=True)
    (hw / "name").write_text("dell_smm")
    (hw / "pwm1").write_text("0")
    (hw / "pwm1_enable").write_text("2")
    (hw / "pwm1_enable").chmod(enable_mode)
    return hw


@pytest.mark.parametrize("observed", ["255", "128"])
def test_dell_accepts_the_drivers_rounded_pwm(tmp_path, monkeypatch, observed):
    daemon = load()
    hw = dell_tree(tmp_path)
    real = daemon._write_attr
    monkeypatch.setattr(daemon, "_write_attr",
                        lambda p, v: real(p, observed if p.name == "pwm1" else v))
    assert daemon.set_fan_speed("dell", hw, 204 if observed == "255" else 128, tmp_path)


def test_dell_write_only_switch_is_still_controllable(tmp_path):
    daemon = load()
    hw = dell_tree(tmp_path, 0o200)
    assert daemon.set_fan_speed("dell", hw, 255, tmp_path)
    assert daemon.hand_back("dell", hw, tmp_path)


def test_handback_skips_kernels_without_the_manual_opt_in(tmp_path, monkeypatch):
    daemon = load()
    hw = macsmc_tree(tmp_path, 60)
    (tmp_path / PARAM).unlink()
    for node in ("fan-F0Ac", "fan-F1Ac"):
        (hw / "device/of_node" / node).mkdir(parents=True)
    monkeypatch.setattr(daemon, "_write_attr", lambda *args: False)
    assert daemon.main(["handback", "--root", str(tmp_path)]) == 0
