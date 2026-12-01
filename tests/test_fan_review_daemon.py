from __future__ import annotations

import os
from pathlib import Path

import test_fan_stats as fixtures


def test_stopped_status_is_immediately_unavailable(tmp_path: Path) -> None:
    fixtures.make_macsmc(tmp_path)
    fixtures.set_temp(tmp_path, 70)
    fixtures.request_mode(tmp_path, "high", 1)
    _, helper = fixtures.helper(tmp_path)
    helper.startup()
    helper.tick()
    assert fixtures.status(tmp_path)["mode"] == "high"
    assert helper.shutdown()
    result = fixtures.status(tmp_path)
    assert result["mode"] == "unavailable"
    assert result["controllable"] is False
    assert result["handback_ok"] is True


def test_stopped_status_reports_failed_handback(tmp_path: Path, monkeypatch) -> None:
    fixtures.make_macsmc(tmp_path)
    _, helper = fixtures.helper(tmp_path)
    helper.startup()
    helper._attempted_targets = {"fan1_target"}
    helper._record_targets()
    monkeypatch.setattr(helper, "release_fans", lambda: False)
    assert not helper.shutdown()
    result = fixtures.status(tmp_path)
    assert result["controllable"] is False
    assert result["handback_ok"] is False


def test_never_controlled_device_allows_clean_shutdown(tmp_path: Path) -> None:
    fixtures.make_macsmc(tmp_path)
    (tmp_path / "sys/module/macsmc_hwmon/parameters/fan_control").unlink()
    _, helper = fixtures.helper(tmp_path)
    helper.startup()
    assert helper.shutdown()
    result = fixtures.status(tmp_path)
    assert result["controllable"] is False
    assert result["handback_ok"] is False
    assert "no controlled targets recorded" in result["error"]
    assert not (tmp_path / "run/omarchy-fan/running").exists()


def test_expired_preset_hands_back_at_high_temperature(tmp_path: Path) -> None:
    hwmon = fixtures.make_macsmc(tmp_path)
    fixtures.set_temp(tmp_path, 70)
    runtime = fixtures.request_mode(tmp_path, "high", 1)
    _, helper = fixtures.helper(tmp_path)
    helper.startup()
    helper.tick()
    assert int((hwmon / "fan1_target").read_text()) > 0
    stamp = helper.clock() - 150
    os.utime(runtime / "heartbeat", (stamp, stamp))
    assert helper.tick() == "auto"
    assert fixtures.fan_control_param(tmp_path) == "N"
    assert int((hwmon / "fan1_target").read_text()) == 0
    assert helper.tick() == "auto"
    assert fixtures.fan_control_param(tmp_path) == "N"


def test_sensor_loss_after_expiry_and_reacquisition_hands_back(tmp_path: Path) -> None:
    hwmon = fixtures.make_macsmc(tmp_path)
    fixtures.set_temp(tmp_path, 70)
    runtime = fixtures.request_mode(tmp_path, "high", 1)
    _, helper = fixtures.helper(tmp_path)
    helper.startup()
    helper.tick()
    old = helper.clock() - 150
    os.utime(runtime / "heartbeat", (old, old))
    helper.tick()
    os.utime(runtime / "heartbeat", None)
    assert helper.tick() == "high"
    assert fixtures.fan_control_param(tmp_path) == "Y"
    (hwmon / "temp1_input").unlink()
    assert helper.tick() == "unavailable"
    assert fixtures.fan_control_param(tmp_path) == "N"


def test_hwmon_renumbering_preserves_device_identity(tmp_path: Path) -> None:
    base = tmp_path / "sys/class/hwmon"
    base.mkdir(parents=True)
    device = tmp_path / "sys/devices/test-sensor/hwmon/hwmon3"
    device.mkdir(parents=True)
    (device / "name").write_text("coretemp")
    (device / "temp1_input").write_text("65000")
    (device / "temp1_label").write_text("Package id 0")
    (base / "hwmon3").symlink_to(device, target_is_directory=True)
    daemon = fixtures.load_daemon("renumber_review")
    before = set()
    daemon.get_control_temperatures(tmp_path, before)
    (base / "hwmon3").unlink()
    moved = device.with_name("hwmon5")
    device.rename(moved)
    (base / "hwmon5").symlink_to(moved, target_is_directory=True)
    after = set()
    daemon.get_control_temperatures(tmp_path, after)
    assert before == after


def test_dell_global_write_only_switch_and_quantized_pwm(tmp_path: Path, monkeypatch) -> None:
    daemon = fixtures.load_daemon("dell_review")
    hwmon = fixtures.make_dell(tmp_path)
    (hwmon / "pwm2_enable").unlink()
    (hwmon / "pwm1_enable").chmod(0o200)
    assert daemon.is_controllable("dell", hwmon, tmp_path)
    write = daemon._write_attr

    def quantized(path: Path, value: str) -> bool:
        if path.name in {"pwm1", "pwm2"} and value == "204":
            return write(path, "255")
        return write(path, value)

    monkeypatch.setattr(daemon, "_write_attr", quantized)
    assert daemon.set_fan_speed("dell", hwmon, 204, tmp_path)
    assert daemon.hand_back("dell", hwmon, tmp_path)
    assert daemon._dell_global_enable(hwmon) is not None


def test_idle_manual_control_is_unverified(tmp_path: Path) -> None:
    fixtures.make_macsmc(tmp_path)
    fixtures.set_temp(tmp_path, 35)
    _, helper = fixtures.helper(tmp_path)
    helper.startup()
    helper.tick()
    result = fixtures.status(tmp_path)
    assert result["target_accessible"] is True
    assert result["manual_control_verified"] is None


def test_manual_write_and_readback_are_reported(tmp_path: Path) -> None:
    fixtures.make_macsmc(tmp_path)
    fixtures.set_temp(tmp_path, 60)
    fixtures.request_mode(tmp_path, "high", 1)
    _, helper = fixtures.helper(tmp_path)
    helper.startup()
    helper.tick()
    result = fixtures.status(tmp_path)
    assert result["manual_control_verified"] is True
    assert result["requested_targets"] == result["observed_targets"]
    assert set(result["requested_targets"]) == {"fan1_target", "fan2_target"}


def test_global_dell_handback_is_accepted_but_unverified(tmp_path: Path) -> None:
    hwmon = fixtures.make_dell(tmp_path)
    (hwmon / "pwm2_enable").unlink()
    (hwmon / "pwm1_enable").chmod(0o200)
    fixtures.set_temp(tmp_path, 70)
    fixtures.request_mode(tmp_path, "high", 1)
    _, helper = fixtures.helper(tmp_path)
    helper.startup()
    # Simulate persisted ownership from an older helper, before this driver
    # limitation was recognized.
    helper._attempted_targets = {"pwm1", "pwm2"}
    helper._record_targets()
    assert helper.shutdown() is False
    result = fixtures.status(tmp_path)
    assert result["handback_accepted"] is True
    assert result["handback_verified"] is False
    assert result["handback_ok"] is None
    assert (tmp_path / "run/omarchy-fan/running").exists()


def test_global_dell_never_takes_control_or_strands_sleep(tmp_path: Path, monkeypatch) -> None:
    hwmon = fixtures.make_dell(tmp_path)
    (hwmon / "pwm2_enable").unlink()
    (hwmon / "pwm1_enable").chmod(0o200)
    fixtures.set_temp(tmp_path, 70)
    daemon, helper = fixtures.helper(tmp_path)
    writes = []
    monkeypatch.setattr(daemon, "_write_attr", lambda path, value: writes.append((path, value)) or True)
    helper.startup()
    for mode in ("auto", "high"):
        fixtures.request_mode(tmp_path, mode, 1)
        assert helper.tick() == "unavailable"
        result = fixtures.status(tmp_path)
        assert result["controllable"] is False
        assert "write-only" in result["error"]
    assert helper.shutdown()
    assert not writes
    assert not (tmp_path / "run/omarchy-fan/running").exists()
    assert helper._read_targets() == set()


def test_global_dell_persisted_control_stays_in_recovery(tmp_path: Path) -> None:
    hwmon = fixtures.make_dell(tmp_path)
    (hwmon / "pwm2_enable").unlink()
    (hwmon / "pwm1_enable").chmod(0o200)
    _, helper = fixtures.helper(tmp_path)
    helper.startup()
    helper._attempted_targets = {"pwm1", "pwm2"}
    helper._record_targets()
    # Restart with a marker and prior targets as after an unclean exit.
    _, restarted = fixtures.helper(tmp_path)
    restarted.startup()
    assert restarted.tick() == "unavailable"
    assert restarted.shutdown() is False
    assert restarted._read_targets() == {"pwm1", "pwm2"}
    assert (tmp_path / "run/omarchy-fan/running").exists()


def test_thermal_zone_is_always_millidegrees(tmp_path: Path) -> None:
    daemon = fixtures.load_daemon('thermal_units_review')
    zone = tmp_path / 'sys/class/thermal/thermal_zone0'
    zone.mkdir(parents=True)
    (zone / 'type').write_text('cpu')
    (zone / 'temp').write_text('1000')
    assert daemon.get_control_temperatures(tmp_path) == {}
    (zone / 'temp').write_text('35000')
    assert daemon.get_control_temperatures(tmp_path) == {'cpu': 35}


def test_incomplete_sensor_initialization_can_retry(tmp_path: Path) -> None:
    _, helper = fixtures.helper(tmp_path)
    helper.sensor_state_dir.mkdir(parents=True)
    assert helper._load_sensor_paths() == set()
    helper._record_sensor_paths()
    (helper.sensor_state_dir / 'sensors.json').unlink()
    import pytest
    with pytest.raises(ValueError):
        helper._load_sensor_paths()


def test_release_coverage_uses_exact_targets_written(tmp_path: Path, monkeypatch) -> None:
    hwmon = fixtures.make_macsmc(tmp_path)
    daemon, helper = fixtures.helper(tmp_path)
    helper.startup()
    helper._attempted_targets = {'fan1_target', 'fan2_target'}
    helper._record_targets()
    calls = []
    original = daemon.fan_targets
    def alternating(hw_type, device):
        calls.append(1)
        return [hwmon / 'fan1_target'] if len(calls) == 1 else original(hw_type, device)
    monkeypatch.setattr(daemon, 'fan_targets', alternating)
    assert helper.release_fans() is False
    assert helper._handback_verified is False
    assert helper._read_targets() == {'fan1_target', 'fan2_target'}
    assert len(calls) == 1


def test_shutdown_attempts_handback_when_status_write_fails(tmp_path: Path, monkeypatch) -> None:
    fixtures.make_macsmc(tmp_path)
    _, helper = fixtures.helper(tmp_path)
    helper.startup()
    helper._attempted_targets = {'fan1_target'}
    helper._record_targets()
    monkeypatch.setattr(helper, 'write_status', lambda *args: (_ for _ in ()).throw(OSError('storage failure')))
    assert helper.shutdown()
    assert helper._read_targets() == set()


def test_released_fans_clear_previous_manual_write_status(tmp_path: Path) -> None:
    fixtures.make_macsmc(tmp_path)
    fixtures.set_temp(tmp_path, 70)
    runtime = fixtures.request_mode(tmp_path, 'high', 1)
    _, helper = fixtures.helper(tmp_path)
    helper.startup()
    helper.tick()
    assert fixtures.status(tmp_path)['manual_control_verified'] is True
    old = helper.clock() - 150
    os.utime(runtime / 'heartbeat', (old, old))
    helper.tick()
    result = fixtures.status(tmp_path)
    assert result['manual_control_verified'] is None
    assert result['requested_targets'] == {}
    assert result['observed_targets'] == {}


def test_startup_preserves_pending_targets_without_running_marker(tmp_path: Path) -> None:
    hwmon = fixtures.make_macsmc(tmp_path)
    _, initial = fixtures.helper(tmp_path)
    initial.startup()
    initial._attempted_targets = {'fan1_target', 'fan2_target'}
    initial._record_targets()
    initial._remove_marker()
    (hwmon / 'fan2_target').unlink()
    _, restarted = fixtures.helper(tmp_path)
    restarted.startup()
    assert restarted._control_failed is True
    assert restarted._read_targets() == {'fan1_target', 'fan2_target'}
    assert restarted._handback_verified is False
