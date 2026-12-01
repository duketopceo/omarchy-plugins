from __future__ import annotations

import importlib.util
import json
import os
import signal
import subprocess
import sys
import time
from importlib.machinery import SourceFileLoader
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FAN_DIR = ROOT / "plugins/lukedaduke.fan"
STATS = FAN_DIR / "bin/system_monitor_stats.py"
KILL = FAN_DIR / "bin/kill_proc.py"
FAN_SET = FAN_DIR / "bin/omarchy-fan-set"
PANEL = FAN_DIR / "Panel.qml"


def load(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(mod)
    return mod


def load_fan_set():
    # No .py extension — load via SourceFileLoader like the daemon below.
    return SourceFileLoader("omarchy_fan_set", str(FAN_SET)).load_module()


def test_collect_json_bounds() -> None:
    stats = load(STATS, "system_monitor_stats")
    data = stats.collect(sample_seconds=0)
    assert data["ok"] is True
    assert 0 <= data["mem_pct"] <= 100
    assert 0 <= data["cpu_load"] <= 100
    assert isinstance(data["cpu_temp"], str)
    assert isinstance(data["fan_control"], bool)
    assert isinstance(data["daemon_running"], bool)
    json.dumps(data)


def test_empty_hwmon_temps(tmp_path: Path) -> None:
    stats = load(STATS, "system_monitor_stats")
    empty = tmp_path / "hwmon"
    empty.mkdir()
    devices = stats.hwmon_paths(base=empty)
    assert devices == {}
    cpu, fan1, fan2 = stats.cpu_temp_and_fans(devices)
    assert cpu == "--"
    assert fan1 == 0
    assert stats.nvme_temp(devices) == "--"


def test_kill_refuses_pid_one() -> None:
    kill = load(KILL, "kill_proc")
    assert kill.kill_pid(1) == 2
    assert kill.kill_pid(0) == 2
    assert kill.main([]) == 2


def test_daemon_descriptor_security(tmp_path: Path) -> None:
    from importlib.machinery import SourceFileLoader
    daemon_path = ROOT / "plugins/lukedaduke.fan/bin/omarchy-fan-daemon"
    daemon = SourceFileLoader("omarchy_fan_daemon", str(daemon_path)).load_module()

    uid = daemon.target_uid()
    assert isinstance(uid, int) and uid >= 0

    mode = daemon.get_requested_mode(uid)
    assert mode in {"auto", "low", "med", "high", "custom"} or mode.startswith("custom-")

    curve = daemon.load_curve(uid)
    assert isinstance(curve, list)
    assert len(curve) > 0
    assert all(len(p) == 2 for p in curve)


def test_fan_mode_path_consistency(tmp_path: Path, monkeypatch) -> None:
    """omarchy-fan-set and the collector must resolve the same mode path.

    This is the HIGH regression: the collector's env used to drop
    XDG_RUNTIME_DIR, so it read ~/.local/run while the setter wrote
    /run/user/<uid> — fan_mode was "auto" forever.
    """
    stats = load(STATS, "system_monitor_stats")
    setter = load_fan_set()

    monkeypatch.setenv("XDG_RUNTIME_DIR", str(tmp_path))
    setter.write_mode("high")

    expected = tmp_path / "omarchy-fan" / "current_fan_mode"
    assert expected.read_text() == "high"
    assert stats._runtime_dir() == tmp_path / "omarchy-fan"
    assert stats.read_fan_mode() == "high"


def test_fan_mode_fallback_path_consistency(tmp_path: Path, monkeypatch) -> None:
    """With no XDG_RUNTIME_DIR both helpers fall back to ~/.local/run."""
    stats = load(STATS, "system_monitor_stats")
    setter = load_fan_set()

    monkeypatch.delenv("XDG_RUNTIME_DIR", raising=False)
    monkeypatch.setenv("HOME", str(tmp_path))
    setter.write_mode("low")

    expected = tmp_path / ".local" / "run" / "omarchy-fan" / "current_fan_mode"
    assert expected.read_text() == "low"
    assert stats.read_fan_mode() == "low"


def test_read_fan_mode_validation(tmp_path: Path) -> None:
    stats = load(STATS, "system_monitor_stats")
    # Missing file -> auto
    assert stats.read_fan_mode(tmp_path / "absent") == "auto"
    # Unrecognized content fails safe to auto
    bad = tmp_path / "bad_mode"
    bad.write_text("ludicrous")
    assert stats.read_fan_mode(bad) == "auto"
    # Forward-compat custom-<name> strings are passed through
    named = tmp_path / "named_mode"
    named.write_text("custom-silent")
    assert stats.read_fan_mode(named) == "custom-silent"


def test_fan_control_gated_on_capability(tmp_path: Path, monkeypatch) -> None:
    """fan_control must reflect real capability, not just helper presence."""
    stats = load(STATS, "system_monitor_stats")
    monkeypatch.setattr(stats, "is_daemon_running", lambda: False)

    # No daemon and no driveable fan hwmon -> read-only
    assert stats.fan_control_available({}) is False
    # A temp-only sensor is not fan control
    sensor = tmp_path / "hwmon_temp"
    sensor.mkdir()
    (sensor / "temp1_input").write_text("42000")
    assert stats.fan_control_available({"coretemp": sensor}) is False

    # macsmc fan*_target the daemon can drive -> control enabled
    macsmc = tmp_path / "hwmon_macsmc"
    macsmc.mkdir()
    (macsmc / "fan1_target").write_text("2000")
    assert stats.fan_control_available({"macsmc_hwmon": macsmc}) is True

    # dell_smm pwm* the daemon can drive -> control enabled
    dell = tmp_path / "hwmon_dell"
    dell.mkdir()
    (dell / "pwm1").write_text("128")
    assert stats.fan_control_available({"dell_smm": dell}) is True

    # A running daemon without a writable fan target is still read-only.
    monkeypatch.setattr(stats, "is_daemon_running", lambda: True)
    assert stats.fan_control_available({}) is False


def test_soc_power_w_heatpipe(tmp_path: Path) -> None:
    stats = load(STATS, "system_monitor_stats")
    macsmc = tmp_path / "hwmon_macsmc"
    macsmc.mkdir()
    (macsmc / "power4_input").write_text("15973271")
    (macsmc / "power4_label").write_text("Heatpipe Power")
    (macsmc / "power2_input").write_text("86718147")
    (macsmc / "power2_label").write_text("AC Input Power")
    assert stats.soc_power_w({"macsmc_hwmon": macsmc}) == 16.0


def test_soc_power_w_absent(tmp_path: Path) -> None:
    stats = load(STATS, "system_monitor_stats")
    macsmc = tmp_path / "hwmon_macsmc"
    macsmc.mkdir()
    (macsmc / "power1_input").write_text("1000000")
    (macsmc / "power1_label").write_text("Total System Power")
    assert stats.soc_power_w({"macsmc_hwmon": macsmc}) is None
    assert stats.soc_power_w({}) is None


def test_gpu_clients_shape() -> None:
    stats = load(STATS, "system_monitor_stats")
    clients = stats.gpu_clients()
    assert isinstance(clients, list)
    for c in clients:
        assert isinstance(c["pid"], int)
        assert isinstance(c["name"], str) and c["name"]


def test_asahi_gpu_load_graceful() -> None:
    """fdinfo counters absent (current asahi kernels) -> None, not a crash."""
    stats = load(STATS, "system_monitor_stats")
    gpu_load = stats._asahi_gpu_load(sample_seconds=0)
    assert gpu_load is None or (isinstance(gpu_load, int) and 0 <= gpu_load <= 100)


def test_collect_gpu_fields() -> None:
    stats = load(STATS, "system_monitor_stats")
    data = stats.collect(sample_seconds=0)
    assert isinstance(data["gpu_load"], int)  # -1 sentinel when unavailable
    assert isinstance(data["gpu_load_reason"], str)
    assert data["gpu_power_w"] is None or isinstance(data["gpu_power_w"], float)
    assert isinstance(data["gpu_clients"], list)
    json.dumps(data)


def test_panel_retains_xdg_runtime_dir() -> None:
    """The collector env must pass XDG_RUNTIME_DIR through, not scrub it."""
    panel = PANEL.read_text()
    assert 'Quickshell.env("XDG_RUNTIME_DIR")' in panel
    assert '"XDG_RUNTIME_DIR": null' not in panel


def test_daemon_does_not_invent_a_target_user(monkeypatch) -> None:
    from importlib.machinery import SourceFileLoader

    daemon_path = ROOT / "plugins/lukedaduke.fan/bin/omarchy-fan-daemon"
    daemon = SourceFileLoader("omarchy_fan_daemon_unknown_uid", str(daemon_path)).load_module()
    monkeypatch.delenv("OMARCHY_FAN_UID", raising=False)
    monkeypatch.delenv("SUDO_UID", raising=False)  # guards that SUDO_UID is ignored
    monkeypatch.setattr(daemon.os, "getuid", lambda: 0)
    monkeypatch.setattr(daemon, "_active_run_user", lambda *_a: None)

    assert daemon.target_uid() == -1


# --- Fan daemon characterization (fixture sysfs trees) ----------------------
#
# These tests characterize the daemon against fixture sysfs trees; each one
# pins the tuned curve, smoothing and hwmon writes.

DAEMON = FAN_DIR / "bin/omarchy-fan-daemon"


def load_daemon(name: str = "omarchy_fan_daemon_fixture"):
    return SourceFileLoader(name, str(DAEMON)).load_module()


def make_macsmc(root: Path, fan_control: str = "N") -> Path:
    hwmon = root / "sys/class/hwmon/hwmon2"
    hwmon.mkdir(parents=True)
    (hwmon / "name").write_text("macsmc_hwmon\n")
    (hwmon / "temp1_input").write_text("35000\n")
    (hwmon / "temp1_label").write_text("GPU Tg04\n")
    for name, value in {
        "fan1_min": "1499", "fan1_max": "4296",
        "fan2_min": "1499", "fan2_max": "4744",
        "fan1_target": "0", "fan2_target": "0",
    }.items():
        (hwmon / name).write_text(value + "\n")
    param = root / "sys/module/macsmc_hwmon/parameters"
    param.mkdir(parents=True)
    (param / "fan_control").write_text(fan_control + "\n")
    return hwmon


def make_dell(root: Path, pwm1_mode: int = 0o644) -> Path:
    hwmon = root / "sys/class/hwmon/hwmon3"
    hwmon.mkdir(parents=True)
    (hwmon / "name").write_text("dell_smm\n")
    for n in (1, 2):
        (hwmon / f"pwm{n}").write_text("128\n")
        (hwmon / f"pwm{n}_enable").write_text("2\n")
    (hwmon / "pwm1").chmod(pwm1_mode)
    return hwmon


def set_temp(root: Path, celsius: int) -> None:
    zone = root / "sys/class/thermal/thermal_zone0"
    zone.mkdir(parents=True, exist_ok=True)
    (zone / "type").write_text("cpu-test\n")
    (zone / "temp").write_text(f"{celsius * 1000}\n")


def fan_control_param(root: Path) -> str:
    return (root / "sys/module/macsmc_hwmon/parameters/fan_control").read_text().strip()


def test_char_auto_curve_points() -> None:
    daemon = load_daemon()
    assert daemon.curve_pwm(35, daemon.AUTO_CURVE) == 0
    assert daemon.curve_pwm(40, daemon.AUTO_CURVE) == 0
    assert daemon.curve_pwm(44, daemon.AUTO_CURVE) == 35
    assert daemon.curve_pwm(50, daemon.AUTO_CURVE) == 92
    assert daemon.curve_pwm(70, daemon.AUTO_CURVE) == 255
    assert daemon.curve_pwm(50, [[60, 200], [40, 100]]) == 150  # unsorted input


def test_char_smoother_ramp_and_deadband() -> None:
    daemon = load_daemon()
    s = daemon.FanSmoother()
    assert s.smooth_temp(70) == 70.0
    assert s.smooth_temp(40) == 70.0 + 0.30 * (40 - 70.0)
    assert s.slew_pwm(255) == 12
    assert s.slew_pwm(255) == 24
    s.pwm = 100
    assert s.slew_pwm(0) == 96          # slow fall
    assert s.slew_pwm(97) == 96         # inside the deadband


def test_char_macsmc_floor_hands_back(tmp_path: Path) -> None:
    daemon = load_daemon()
    hwmon = make_macsmc(tmp_path, fan_control="Y")
    (hwmon / "fan1_target").write_text("3000")
    daemon.set_fan_speed("macsmc", hwmon, 0, root=tmp_path)
    assert fan_control_param(tmp_path) == "N"
    assert (hwmon / "fan1_target").read_text() == "0"
    assert (hwmon / "fan2_target").read_text() == "0"


def test_char_macsmc_ramp_targets(tmp_path: Path) -> None:
    daemon = load_daemon()
    hwmon = make_macsmc(tmp_path, fan_control="N")
    daemon.set_fan_speed("macsmc", hwmon, 12, root=tmp_path)
    assert fan_control_param(tmp_path) == "Y"
    assert (hwmon / "fan1_target").read_text() == "1631"
    assert (hwmon / "fan2_target").read_text() == "1652"


def test_char_dell_manual_write(tmp_path: Path) -> None:
    daemon = load_daemon()
    hwmon = make_dell(tmp_path)
    daemon.set_fan_speed("dell", hwmon, 200, root=tmp_path)
    for n in (1, 2):
        assert (hwmon / f"pwm{n}_enable").read_text() == "1"
        assert (hwmon / f"pwm{n}").read_text() == "200"


# --- Packaged helper behavior: hand-back, heartbeat, status ------------------

def stat_mode(path: Path) -> int:
    return path.stat().st_mode & 0o777


def user_runtime(root: Path, uid: int | None = None) -> Path:
    uid = os.getuid() if uid is None else uid
    rdir = root / f"run/user/{uid}/omarchy-fan"
    rdir.mkdir(parents=True, exist_ok=True)
    return rdir


def request_mode(root: Path, mode: str, heartbeat_age: float | None) -> Path:
    rdir = user_runtime(root)
    (rdir / "current_fan_mode").write_text(mode)
    if heartbeat_age is not None:
        hb = rdir / "heartbeat"
        hb.write_text("1")
        stamp = time.time() - heartbeat_age
        os.utime(hb, (stamp, stamp))
    return rdir


def helper(root: Path):
    daemon = load_daemon("omarchy_fan_daemon_helper")
    return daemon, daemon.FanHelper(root=root, uid=os.getuid())


def status(root: Path) -> dict:
    return json.loads((root / "run/omarchy-fan/status.json").read_text())


def test_auto_curve_floor_at_35c(tmp_path: Path) -> None:
    hwmon = make_macsmc(tmp_path, fan_control="Y")
    (hwmon / "fan1_target").write_text("3000")
    set_temp(tmp_path, 35)
    _, h = helper(tmp_path)
    h.startup()
    h.tick()
    assert fan_control_param(tmp_path) == "N"
    assert (hwmon / "fan1_target").read_text() == "0"
    assert (hwmon / "fan2_target").read_text() == "0"


def test_auto_curve_smoothed_ramp_at_70c(tmp_path: Path) -> None:
    hwmon = make_macsmc(tmp_path, fan_control="N")
    set_temp(tmp_path, 70)
    _, h = helper(tmp_path)
    h.startup()
    h.tick()
    assert fan_control_param(tmp_path) == "Y"
    assert (hwmon / "fan1_target").read_text() == "1631"
    assert (hwmon / "fan2_target").read_text() == "1652"
    h.tick()
    assert (hwmon / "fan1_target").read_text() == "1762"  # pwm 24: still ramping


def test_unclean_exit_marker_hands_back_before_curve(tmp_path: Path) -> None:
    hwmon = make_macsmc(tmp_path, fan_control="Y")
    set_temp(tmp_path, 70)
    state = tmp_path / "run/omarchy-fan"
    state.mkdir(parents=True)
    (state / "running").write_text("1")
    (state / "controlled-targets.json").write_text('["fan1_target", "fan2_target"]')
    _, h = helper(tmp_path)
    h.startup()
    assert fan_control_param(tmp_path) == "N"   # handed back first
    h.tick()
    assert fan_control_param(tmp_path) == "Y"   # then the curve resumes
    assert (hwmon / "fan1_target").read_text() == "1631"


def test_clean_start_does_not_touch_fans(tmp_path: Path) -> None:
    make_macsmc(tmp_path, fan_control="Y")
    _, h = helper(tmp_path)
    h.startup()
    assert fan_control_param(tmp_path) == "Y"
    assert (tmp_path / "run/omarchy-fan/running").is_file()


def test_status_reports_version_mode_controllable(tmp_path: Path) -> None:
    make_macsmc(tmp_path)
    set_temp(tmp_path, 40)
    daemon, h = helper(tmp_path)
    h.startup()
    h.tick()
    data = status(tmp_path)
    assert data["version"] == daemon.HELPER_VERSION
    assert data["mode"] == "auto"
    assert data["controllable"] is True
    assert stat_mode(tmp_path / "run/omarchy-fan/status.json") == 0o644


def test_stale_heartbeat_expires_fixed_preset(tmp_path: Path) -> None:
    hwmon = make_macsmc(tmp_path)
    set_temp(tmp_path, 35)
    request_mode(tmp_path, "high", heartbeat_age=150)
    _, h = helper(tmp_path)
    h.startup()
    h.tick()
    assert status(tmp_path)["mode"] == "auto"
    assert fan_control_param(tmp_path) == "N"      # auto curve floor, not HIGH
    assert (hwmon / "fan1_target").read_text().strip() == "0"


def test_missing_heartbeat_expires_fixed_preset(tmp_path: Path) -> None:
    make_macsmc(tmp_path)
    set_temp(tmp_path, 35)
    request_mode(tmp_path, "med", heartbeat_age=None)
    _, h = helper(tmp_path)
    h.startup()
    h.tick()
    assert status(tmp_path)["mode"] == "auto"


def test_fresh_heartbeat_keeps_preset_while_locked(tmp_path: Path) -> None:
    """Locked screen, shell alive: the heartbeat keeps arriving, so HIGH holds."""
    hwmon = make_macsmc(tmp_path)
    set_temp(tmp_path, 35)
    request_mode(tmp_path, "high", heartbeat_age=25)
    _, h = helper(tmp_path)
    h.startup()
    h.tick()
    assert status(tmp_path)["mode"] == "high"
    assert fan_control_param(tmp_path) == "Y"
    assert (hwmon / "fan1_target").read_text() == "4296"


def test_auto_curve_ignores_stale_heartbeat(tmp_path: Path) -> None:
    hwmon = make_macsmc(tmp_path)
    set_temp(tmp_path, 70)
    request_mode(tmp_path, "auto", heartbeat_age=10_000)
    _, h = helper(tmp_path)
    h.startup()
    h.tick()
    assert status(tmp_path)["mode"] == "auto"
    assert (hwmon / "fan1_target").read_text() == "1631"


def test_custom_curve_ignores_stale_heartbeat(tmp_path: Path) -> None:
    make_macsmc(tmp_path)
    set_temp(tmp_path, 70)
    request_mode(tmp_path, "custom", heartbeat_age=10_000)
    _, h = helper(tmp_path)
    h.startup()
    h.tick()
    assert status(tmp_path)["mode"] == "custom"


def test_dell_read_only_pwm_is_not_controllable(tmp_path: Path) -> None:
    hwmon = make_dell(tmp_path, pwm1_mode=0o444)
    set_temp(tmp_path, 70)
    _, h = helper(tmp_path)
    h.startup()
    h.tick()
    assert status(tmp_path)["controllable"] is False
    assert (hwmon / "pwm1_enable").read_text().strip() == "2"  # never taken over


def test_dell_writable_pwm_is_controllable(tmp_path: Path) -> None:
    hwmon = make_dell(tmp_path)
    set_temp(tmp_path, 70)
    _, h = helper(tmp_path)
    h.startup()
    h.tick()
    assert status(tmp_path)["controllable"] is True
    assert (hwmon / "pwm1_enable").read_text() == "1"
    assert (hwmon / "pwm1").read_text() == "12"


def test_shutdown_hands_back_dell(tmp_path: Path) -> None:
    hwmon = make_dell(tmp_path)
    set_temp(tmp_path, 70)
    _, h = helper(tmp_path)
    h.startup()
    h.tick()
    h.shutdown()
    assert (hwmon / "pwm1_enable").read_text() == "2"
    assert (hwmon / "pwm2_enable").read_text() == "2"
    assert not (tmp_path / "run/omarchy-fan/running").exists()


def test_daemon_never_writes_platform_profile(tmp_path: Path) -> None:
    assert "platform_profile" not in DAEMON.read_text()
    make_macsmc(tmp_path)
    profile = tmp_path / "sys/firmware/acpi/platform_profile"
    profile.parent.mkdir(parents=True)
    profile.write_text("balanced\n")
    _, h = helper(tmp_path)
    h.startup()
    for celsius in (35, 50, 70):
        set_temp(tmp_path, celsius)
        h.tick()
    request_mode(tmp_path, "high", heartbeat_age=1)
    h.tick()
    h.shutdown()
    assert profile.read_text() == "balanced\n"


def test_daemon_never_opens_user_runtime_for_writing(tmp_path: Path, monkeypatch) -> None:
    make_macsmc(tmp_path)
    set_temp(tmp_path, 70)
    rdir = request_mode(tmp_path, "high", heartbeat_age=1)
    daemon, h = helper(tmp_path)
    writes: list[str] = []
    real_open = os.open
    write_flags = os.O_WRONLY | os.O_RDWR | os.O_CREAT | os.O_TRUNC | os.O_APPEND

    def spy(path, flags, *args, dir_fd=None, **kw):
        if flags & write_flags:
            base = os.readlink(f"/proc/self/fd/{dir_fd}") if dir_fd is not None else ""
            writes.append(os.path.join(base, os.fsdecode(path)))
        return real_open(path, flags, *args, dir_fd=dir_fd, **kw)

    monkeypatch.setattr(daemon.os, "open", spy)
    before = sorted(p.name for p in rdir.iterdir())
    h.startup()
    h.tick()
    h.shutdown()
    assert writes, "spy saw no writes at all"
    assert not [w for w in writes if "/run/user/" in w]
    assert sorted(p.name for p in rdir.iterdir()) == before


def _wait_for(predicate, timeout: float = 10.0) -> bool:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if predicate():
            return True
        time.sleep(0.05)
    return False


def _run_daemon_until_sigterm(root: Path, ready) -> int:
    proc = subprocess.Popen(
        [sys.executable, str(DAEMON), "run", "--root", str(root), "--uid", str(os.getuid())],
    )
    try:
        assert _wait_for(ready), "daemon never took control"
        proc.send_signal(signal.SIGTERM)
        return proc.wait(timeout=10)
    finally:
        if proc.poll() is None:
            proc.kill()
            proc.wait()


def test_sigterm_hands_back_macsmc(tmp_path: Path) -> None:
    make_macsmc(tmp_path, fan_control="N")
    set_temp(tmp_path, 70)
    rc = _run_daemon_until_sigterm(tmp_path, lambda: fan_control_param(tmp_path) == "Y")
    assert rc == 0
    assert fan_control_param(tmp_path) == "N"
    assert not (tmp_path / "run/omarchy-fan/running").exists()


def test_sigterm_hands_back_dell(tmp_path: Path) -> None:
    hwmon = make_dell(tmp_path)
    set_temp(tmp_path, 70)
    rc = _run_daemon_until_sigterm(
        tmp_path, lambda: (hwmon / "pwm1_enable").read_text().strip() == "1"
    )
    assert rc == 0
    assert (hwmon / "pwm1_enable").read_text() == "2"
    assert (hwmon / "pwm2_enable").read_text() == "2"


def test_handback_cli_restores_firmware(tmp_path: Path) -> None:
    """ExecStopPost path: a separate process hands back after any exit."""
    hwmon = make_macsmc(tmp_path, fan_control="Y")
    (hwmon / "fan1_target").write_text("3000")
    subprocess.run(
        [sys.executable, str(DAEMON), "handback", "--root", str(tmp_path)], check=True, timeout=30
    )
    assert fan_control_param(tmp_path) == "N"
    assert (hwmon / "fan1_target").read_text() == "0"


def test_setter_refreshes_heartbeat_with_mode(tmp_path: Path, monkeypatch) -> None:
    """Choosing a preset is itself proof of a live shell: no 30 s expiry gap."""
    setter = load_fan_set()
    monkeypatch.setenv("XDG_RUNTIME_DIR", str(tmp_path))
    setter.write_mode("high")
    assert (tmp_path / "omarchy-fan" / "heartbeat").is_file()


# --- Review fixes: macsmc hand-back order, root guard, curve robustness -----

def reject_targets_when_param_off(daemon, monkeypatch, root: Path) -> list[tuple[str, str]]:
    """Model macsmc-hwmon: fanN_target writes fail (-EOPNOTSUPP) once fan_control=N."""
    real = daemon._write_attr
    log: list[tuple[str, str]] = []

    def kernel(path: Path, value: str) -> bool:
        path = Path(path)
        if path.name.endswith("_target") and fan_control_param(root) == "N":
            log.append((path.name, "rejected"))
            return False
        log.append((path.name, value))
        return real(path, value)

    monkeypatch.setattr(daemon, "_write_attr", kernel)
    return log


def test_hand_back_resets_targets_before_dropping_control(tmp_path: Path, monkeypatch) -> None:
    daemon = load_daemon("omarchy_fan_daemon_handback_order")
    hwmon = make_macsmc(tmp_path, fan_control="Y")
    for name in ("fan1_target", "fan2_target"):
        (hwmon / name).write_text("4296")
    log = reject_targets_when_param_off(daemon, monkeypatch, tmp_path)
    daemon.hand_back("macsmc", hwmon, tmp_path)
    assert (hwmon / "fan1_target").read_text() == "0"
    assert (hwmon / "fan2_target").read_text() == "0"
    assert fan_control_param(tmp_path) == "N"
    assert ("fan1_target", "rejected") not in log


def test_hand_back_reenables_control_to_reset_targets(tmp_path: Path, monkeypatch) -> None:
    """Param already N but SMC still manual: flip Y, write 0, flip back to N."""
    daemon = load_daemon("omarchy_fan_daemon_handback_reenable")
    hwmon = make_macsmc(tmp_path, fan_control="N")
    for name in ("fan1_target", "fan2_target"):
        (hwmon / name).write_text("4296")
    reject_targets_when_param_off(daemon, monkeypatch, tmp_path)
    daemon.hand_back("macsmc", hwmon, tmp_path)
    assert (hwmon / "fan1_target").read_text() == "0"
    assert (hwmon / "fan2_target").read_text() == "0"
    assert fan_control_param(tmp_path) == "N"


def test_macsmc_floor_resets_targets_before_dropping_control(tmp_path: Path, monkeypatch) -> None:
    daemon = load_daemon("omarchy_fan_daemon_floor_order")
    hwmon = make_macsmc(tmp_path, fan_control="Y")
    for name in ("fan1_target", "fan2_target"):
        (hwmon / name).write_text("3000")
    reject_targets_when_param_off(daemon, monkeypatch, tmp_path)
    daemon.set_fan_speed("macsmc", hwmon, 0, root=tmp_path)
    assert (hwmon / "fan1_target").read_text() == "0"
    assert (hwmon / "fan2_target").read_text() == "0"
    assert fan_control_param(tmp_path) == "N"


def _root_guard_daemon(monkeypatch, user_owned: bool):
    daemon = load_daemon("omarchy_fan_daemon_root_guard")
    calls: list[str] = []
    monkeypatch.setattr(daemon.os, "geteuid", lambda: 0)
    monkeypatch.setattr(daemon, "_user_owned", lambda *_a: user_owned)
    monkeypatch.setattr(daemon.FanHelper, "release_fans", lambda self: calls.append("release"))
    monkeypatch.setattr(daemon, "run_loop", lambda helper: calls.append("run_loop"))
    monkeypatch.setattr(daemon, "migrate_legacy_unit", lambda *a, **k: calls.append("migrate") or True)
    return daemon, calls


def test_root_from_user_owned_path_refuses_after_hand_back(monkeypatch, capsys) -> None:
    for argv in (["--uid", "1000"], ["run"], ["handback"], ["migrate-legacy-unit"]):
        daemon, calls = _root_guard_daemon(monkeypatch, user_owned=True)
        rc = daemon.main(argv)
        assert rc != 0, argv
        assert calls == ["release"], argv
        assert "refusing to run as root from a user-owned path" in capsys.readouterr().err


def test_root_from_package_path_proceeds(monkeypatch) -> None:
    daemon, calls = _root_guard_daemon(monkeypatch, user_owned=False)
    assert daemon.main(["--uid", "1000"]) == 0
    assert calls == ["run_loop"]


TESTER_HOME = Path("/home") / "tester"


class FakeAccount:
    """Stands in for a pwd entry; only the home directory is read."""

    pw_dir = str(TESTER_HOME)


def fake_home(monkeypatch, root: Path) -> Path:
    import pwd
    monkeypatch.setattr(pwd, "getpwuid", lambda _uid: FakeAccount())
    cdir = root / "home/tester/.config/omarchy"
    cdir.mkdir(parents=True, exist_ok=True)
    return cdir


def test_overflowing_custom_curve_falls_back_to_default(tmp_path: Path, monkeypatch) -> None:
    make_macsmc(tmp_path)
    set_temp(tmp_path, 70)
    (fake_home(monkeypatch, tmp_path) / "fan_curve.json").write_text("[[1e400, 1]]")
    request_mode(tmp_path, "custom", heartbeat_age=1)
    daemon, h = helper(tmp_path)
    assert daemon.load_curve(os.getuid(), tmp_path) == daemon.DEFAULT_CURVE
    h.startup()
    assert h.tick() == "custom"


def test_custom_curve_points_are_clamped(tmp_path: Path, monkeypatch) -> None:
    (fake_home(monkeypatch, tmp_path) / "fan_curve.json").write_text("[[-40, -5], [500, 999]]")
    daemon = load_daemon("omarchy_fan_daemon_clamp")
    assert daemon.load_curve(os.getuid(), tmp_path) == [[0, 0], [120, 255]]


def test_run_loop_survives_a_failing_tick(monkeypatch, capsys) -> None:
    daemon = load_daemon("omarchy_fan_daemon_loop")
    events: list[str] = []

    class Helper:
        ticks = 0

        def startup(self):
            events.append("startup")

        def tick(self):
            self.ticks += 1
            if self.ticks == 1:
                raise RuntimeError("boom")
            raise SystemExit(0)

        def shutdown(self):
            events.append("shutdown")

    monkeypatch.setattr(daemon.signal, "signal", lambda *_a: None)
    monkeypatch.setattr(daemon.time, "sleep", lambda _s: None)
    h = Helper()
    try:
        daemon.run_loop(h)
    except SystemExit:
        pass
    assert h.ticks == 2
    assert events == ["startup", "shutdown"]
    assert len(capsys.readouterr().err.strip().splitlines()) == 1


def rpm1(pwm: int) -> int:
    return round(1499 + (4296 - 1499) * pwm / 255)


def test_preset_expiry_returns_firmware_control(tmp_path: Path) -> None:
    for celsius in (50, 70):
        root = tmp_path / str(celsius)
        hwmon = make_macsmc(root)
        set_temp(root, celsius)
        rdir = request_mode(root, "high", heartbeat_age=1)
        _, h = helper(root)
        h.startup()
        h.tick()
        assert (hwmon / "fan1_target").read_text() == "4296"
        stamp = time.time() - 150
        os.utime(rdir / "heartbeat", (stamp, stamp))
        assert h.tick() == "auto"
        assert int((hwmon / "fan1_target").read_text()) == 0
        assert fan_control_param(root) == "N"


# --- Descriptor guards (fixture trees) --------------------------------------

def test_mode_file_symlink_is_ignored(tmp_path: Path) -> None:
    daemon = load_daemon("omarchy_fan_daemon_guard")
    rdir = user_runtime(tmp_path)
    (tmp_path / "elsewhere").write_text("high")
    (rdir / "current_fan_mode").symlink_to(tmp_path / "elsewhere")
    assert daemon.get_requested_mode(os.getuid(), tmp_path) == "auto"


def test_runtime_dir_symlink_is_ignored(tmp_path: Path) -> None:
    daemon = load_daemon("omarchy_fan_daemon_guard")
    real = tmp_path / "real"
    real.mkdir()
    (real / "current_fan_mode").write_text("high")
    (tmp_path / f"run/user/{os.getuid()}").mkdir(parents=True)
    (tmp_path / f"run/user/{os.getuid()}/omarchy-fan").symlink_to(real)
    assert daemon.get_requested_mode(os.getuid(), tmp_path) == "auto"


def test_foreign_owned_runtime_dir_is_ignored(tmp_path: Path) -> None:
    daemon = load_daemon("omarchy_fan_daemon_guard")
    other = os.getuid() + 1
    rdir = user_runtime(tmp_path, other)   # owned by us, not by ``other``
    (rdir / "current_fan_mode").write_text("high")
    (rdir / "heartbeat").write_text("1")
    assert daemon.get_requested_mode(other, tmp_path) == "auto"
    assert daemon.heartbeat_age(other, tmp_path) is None


def _foreign_regular_files(daemon, monkeypatch) -> None:
    """Report every regular file as owned by someone else (dirs stay ours)."""
    import stat as stat_mod
    real_fstat = os.fstat

    class Foreign:
        def __init__(self, st):
            self._st = st
            self.st_uid = st.st_uid + 1

        def __getattr__(self, name):
            return getattr(self._st, name)

    def fstat(fd):
        st = real_fstat(fd)
        return Foreign(st) if stat_mod.S_ISREG(st.st_mode) else st

    monkeypatch.setattr(daemon.os, "fstat", fstat)


def test_foreign_owned_files_are_ignored(tmp_path: Path, monkeypatch) -> None:
    daemon = load_daemon("omarchy_fan_daemon_guard_foreign")
    rdir = request_mode(tmp_path, "high", heartbeat_age=1)
    (fake_home(monkeypatch, tmp_path) / "fan_curve.json").write_text("[[0, 10], [100, 20]]")
    assert daemon.get_requested_mode(os.getuid(), tmp_path) == "high"   # sanity
    _foreign_regular_files(daemon, monkeypatch)
    assert daemon.get_requested_mode(os.getuid(), tmp_path) == "auto"
    assert daemon.heartbeat_age(os.getuid(), tmp_path) is None
    assert daemon.load_curve(os.getuid(), tmp_path) == daemon.DEFAULT_CURVE
    assert rdir.is_dir()


def test_oversized_mode_file_is_ignored(tmp_path: Path) -> None:
    daemon = load_daemon("omarchy_fan_daemon_guard")
    rdir = user_runtime(tmp_path)
    (rdir / "current_fan_mode").write_text("high" + " " * 70)
    assert daemon.get_requested_mode(os.getuid(), tmp_path) == "auto"


def test_heartbeat_symlink_is_ignored(tmp_path: Path) -> None:
    daemon = load_daemon("omarchy_fan_daemon_guard")
    rdir = user_runtime(tmp_path)
    (tmp_path / "beat").write_text("1")
    (rdir / "heartbeat").symlink_to(tmp_path / "beat")
    assert daemon.heartbeat_age(os.getuid(), tmp_path) is None


def test_fan_curve_symlink_and_oversize_are_ignored(tmp_path: Path, monkeypatch) -> None:
    daemon = load_daemon("omarchy_fan_daemon_guard")
    cdir = fake_home(monkeypatch, tmp_path)
    curve = "[[0, 10], [100, 20]]"
    (cdir / "fan_curve.json").write_text(curve)
    assert daemon.load_curve(os.getuid(), tmp_path) == [[0, 10], [100, 20]]   # sanity
    (cdir / "fan_curve.json").unlink()
    (tmp_path / "curve.json").write_text(curve)
    (cdir / "fan_curve.json").symlink_to(tmp_path / "curve.json")
    assert daemon.load_curve(os.getuid(), tmp_path) == daemon.DEFAULT_CURVE
    (cdir / "fan_curve.json").unlink()
    (cdir / "fan_curve.json").write_text(curve + " " * 70_000)
    assert daemon.load_curve(os.getuid(), tmp_path) == daemon.DEFAULT_CURVE


def test_custom_mode_follows_fixture_curve(tmp_path: Path, monkeypatch) -> None:
    """A flat-zero user curve at 70C floors the fans; AUTO/DEFAULT would ramp."""
    hwmon = make_macsmc(tmp_path, fan_control="Y")
    for name in ("fan1_target", "fan2_target"):
        (hwmon / name).write_text("3000")
    set_temp(tmp_path, 70)
    (fake_home(monkeypatch, tmp_path) / "fan_curve.json").write_text("[[0, 0], [120, 0]]")
    request_mode(tmp_path, "custom", heartbeat_age=None)
    _, h = helper(tmp_path)
    h.startup()
    assert h.tick() == "custom"
    assert fan_control_param(tmp_path) == "N"
    assert (hwmon / "fan1_target").read_text() == "0"


def test_foreign_owned_dirs_are_ignored(tmp_path: Path, monkeypatch) -> None:
    """Directory owner check alone: files look ours, the dirs do not."""
    import stat as stat_mod
    daemon = load_daemon("omarchy_fan_daemon_guard_dirs")
    request_mode(tmp_path, "high", heartbeat_age=1)
    (fake_home(monkeypatch, tmp_path) / "fan_curve.json").write_text("[[0, 10], [100, 20]]")
    real_fstat = os.fstat

    class Foreign:
        def __init__(self, st):
            self._st = st
            self.st_uid = st.st_uid + 1

        def __getattr__(self, name):
            return getattr(self._st, name)

    def fstat(fd):
        st = real_fstat(fd)
        return Foreign(st) if stat_mod.S_ISDIR(st.st_mode) else st

    monkeypatch.setattr(daemon.os, "fstat", fstat)
    assert daemon.get_requested_mode(os.getuid(), tmp_path) == "auto"
    assert daemon.heartbeat_age(os.getuid(), tmp_path) is None
    assert daemon.load_curve(os.getuid(), tmp_path) == daemon.DEFAULT_CURVE


def test_macsmc_missing_control_parameter_is_not_reported_controllable(tmp_path: Path) -> None:
    make_macsmc(tmp_path)
    (tmp_path / "sys/module/macsmc_hwmon/parameters/fan_control").unlink()
    set_temp(tmp_path, 70)
    request_mode(tmp_path, "high", heartbeat_age=1)
    _, h = helper(tmp_path)
    h.startup()
    h.tick()
    assert status(tmp_path)["controllable"] is False
    assert status(tmp_path)["mode"] != "high"
    assert status(tmp_path)["error"] == "Fan control unavailable or target write could not be verified"


def test_fan_target_write_failure_is_not_reported_success(tmp_path: Path, monkeypatch) -> None:
    make_macsmc(tmp_path)
    set_temp(tmp_path, 70)
    request_mode(tmp_path, "high", heartbeat_age=1)
    daemon, h = helper(tmp_path)
    original = daemon._write_attr
    monkeypatch.setattr(daemon, "_write_attr", lambda path, value: False if path.name == "fan1_target" else original(path, value))
    h.startup()
    h.tick()
    assert status(tmp_path)["controllable"] is False
    assert status(tmp_path)["mode"] != "high"


def test_fan_target_readback_mismatch_is_not_reported_success(tmp_path: Path, monkeypatch) -> None:
    make_macsmc(tmp_path)
    set_temp(tmp_path, 70)
    request_mode(tmp_path, "high", heartbeat_age=1)
    daemon, h = helper(tmp_path)
    original = daemon._write_attr
    monkeypatch.setattr(daemon, "_write_attr", lambda path, value: True if path.name == "fan1_target" else original(path, value))
    h.startup()
    h.tick()
    assert status(tmp_path)["controllable"] is False
    assert status(tmp_path)["mode"] != "high"


def test_apple_temperature_reports_hottest_sensor_label(tmp_path: Path) -> None:
    stats = load(STATS, "fan_labeled_temperature")
    hwmon = tmp_path / "macsmc"
    hwmon.mkdir()
    (hwmon / "temp1_input").write_text("45000")
    (hwmon / "temp1_label").write_text("Battery")
    (hwmon / "temp2_input").write_text("69000")
    (hwmon / "temp2_label").write_text("SoC Die Temperature")
    assert stats.temperature_reading({"macsmc_hwmon": hwmon})[1] == "SoC Die Temperature"
    (hwmon / "temp2_label").unlink()
    assert stats.temperature_reading({"macsmc_hwmon": hwmon})[1] == "temp2"


def test_memory_pressure_parses_some_avg10_and_handles_missing(tmp_path: Path) -> None:
    stats = load(STATS, "fan_memory_pressure")
    path = tmp_path / "pressure"
    path.write_text("some avg10=1.25 avg60=2.00 avg300=3.00 total=100\nfull avg10=0.20 avg60=0.00 avg300=0.00 total=50\n")
    assert stats.read_memory_pressure(path) == 1.25
    path.unlink()
    assert stats.read_memory_pressure(path) is None


def test_temperature_threshold_settings_validate_and_default(tmp_path: Path, monkeypatch) -> None:
    stats = load(STATS, "fan_temperature_settings")
    config = tmp_path / "resources.json"
    config.write_text('{"temp_warn_c": 72, "temp_critical_c": 92}')
    monkeypatch.setattr(stats, "CONFIG_PATH", config)
    assert stats._proc_config()["temp_warn_c"] == 72
    assert stats._proc_config()["temp_critical_c"] == 92
    config.write_text('{"temp_warn_c": 100, "temp_critical_c": 50}')
    stats._proc_config_cache = None
    assert stats._proc_config()["temp_warn_c"] == 65
    assert stats._proc_config()["temp_critical_c"] == 85


def test_failed_fan_control_reports_requested_mode_and_reason(tmp_path: Path) -> None:
    make_macsmc(tmp_path)
    (tmp_path / "sys/module/macsmc_hwmon/parameters/fan_control").unlink()
    set_temp(tmp_path, 70)
    request_mode(tmp_path, "high", heartbeat_age=1)
    _, h = helper(tmp_path)
    h.startup()
    h.tick()
    data = status(tmp_path)
    assert data["requested_mode"] == "high"
    assert data["mode"] == "unavailable"
    assert data["error"] == "Fan control unavailable or target write could not be verified"
    assert abs(data["updated_at"] - time.time()) < 10


def test_core_history_is_bounded_and_roundtrips(tmp_path: Path, monkeypatch) -> None:
    stats = load(STATS, "fan_core_history")
    monkeypatch.setattr(stats, "_runtime_dir", lambda: tmp_path)
    state = stats._empty_stats_state()
    for i in range(70):
        stats._update_core_history(state, [{"core": 0, "percent": i}, {"core": 1, "percent": 50}])
    stats._save_stats_state(state)
    restored = stats._load_stats_state()
    assert list(restored["core_history"]["0"]) == list(range(10, 70))
    assert len(restored["core_history"]["1"]) == 60


def test_bar_display_setting_accepts_supported_choices(tmp_path: Path, monkeypatch) -> None:
    stats = load(STATS, "fan_bar_settings")
    config = tmp_path / "resources.json"
    monkeypatch.setattr(stats, "CONFIG_PATH", config)
    config.write_text('{"bar_metric": "cpu"}')
    assert stats._proc_config()["bar_metric"] == "cpu"
    stats._proc_config_cache = None
    config.write_text('{"bar_metric": "unknown"}')
    assert stats._proc_config()["bar_metric"] == "memory_temp"


def test_failed_firmware_handoff_is_reported(tmp_path: Path, monkeypatch) -> None:
    make_macsmc(tmp_path, fan_control="Y")
    set_temp(tmp_path, 35)
    daemon, h = helper(tmp_path)
    original = daemon._write_attr
    monkeypatch.setattr(daemon, "_write_attr", lambda path, value: False if path.name == "fan1_target" and value == "0" else original(path, value))
    h.startup()
    h.tick()
    assert status(tmp_path)["controllable"] is False
    assert status(tmp_path)["mode"] == "unavailable"


def test_single_fan_mac_can_apply_fixed_mode(tmp_path: Path) -> None:
    hwmon = make_macsmc(tmp_path)
    for suffix in ("target", "min", "max"):
        (hwmon / f"fan2_{suffix}").unlink()
    set_temp(tmp_path, 70)
    request_mode(tmp_path, "high", heartbeat_age=1)
    _, h = helper(tmp_path)
    h.startup()
    h.tick()
    assert status(tmp_path)["controllable"] is True
    assert (hwmon / "fan1_target").read_text() == "4296"
    assert not (hwmon / "fan2_target").exists()


def test_failed_control_latches_and_reports_failed_handback(tmp_path: Path, monkeypatch) -> None:
    hwmon = make_macsmc(tmp_path)
    set_temp(tmp_path, 70)
    request_mode(tmp_path, "high", heartbeat_age=1)
    daemon, h = helper(tmp_path)
    original = daemon._write_attr
    attempts = []
    def fail_first_target(path: Path, value: str) -> bool:
        if path.name == "fan1_target":
            attempts.append(value)
            return False
        return original(path, value)
    monkeypatch.setattr(daemon, "_write_attr", fail_first_target)
    h.startup()
    h.tick()
    before = list(attempts)
    h.tick()
    assert all(value == "0" for value in attempts[len(before):])
    assert status(tmp_path)["handback_ok"] is False
    assert "hand-back failed" in status(tmp_path)["error"]


def test_dell_ignored_pwm_write_is_not_reported_success(tmp_path: Path, monkeypatch) -> None:
    make_dell(tmp_path)
    set_temp(tmp_path, 70)
    daemon, h = helper(tmp_path)
    original = daemon._write_attr
    monkeypatch.setattr(daemon, "_write_attr", lambda path, value: True if path.name == "pwm1" else original(path, value))
    h.startup()
    h.tick()
    assert status(tmp_path)["controllable"] is False


def test_empty_core_sample_preserves_history(tmp_path: Path) -> None:
    stats = load(STATS, "fan_core_history_empty")
    state = stats._empty_stats_state()
    stats._update_core_history(state, [{"core": 0, "percent": 50}])
    stats._update_core_history(state, [])
    assert list(state["core_history"]["0"]) == [50]


def test_apple_temperature_value_and_label_use_same_snapshot(tmp_path: Path) -> None:
    stats = load(STATS, "fan_temperature_snapshot")
    hwmon = tmp_path / "macsmc"
    hwmon.mkdir()
    (hwmon / "temp1_input").write_text("68000")
    (hwmon / "temp1_label").write_text("CPU")
    (hwmon / "temp2_input").write_text("70000")
    (hwmon / "temp2_label").write_text("GPU")
    assert stats.temperature_reading({"macsmc_hwmon": hwmon}) == ("70°C", "GPU")


def test_handback_command_fails_when_driver_rejects_release(tmp_path: Path, monkeypatch) -> None:
    daemon = load_daemon("fan_handback_failure")
    monkeypatch.setattr(daemon.FanHelper, "release_fans", lambda self: False)
    assert daemon.main(["handback", "--root", str(tmp_path)]) != 0


def test_dell_handback_requires_automatic_mode_readback(tmp_path: Path, monkeypatch) -> None:
    daemon = load_daemon("fan_dell_handback_readback")
    hwmon = make_dell(tmp_path)
    (hwmon / "pwm1_enable").write_text("1")
    original = daemon._write_attr
    monkeypatch.setattr(daemon, "_write_attr", lambda path, value: True if path.name == "pwm1_enable" else original(path, value))
    assert daemon.hand_back("dell", hwmon, tmp_path) is False


def test_helper_recovers_when_hwmon_appears_after_start(tmp_path: Path) -> None:
    set_temp(tmp_path, 70)
    request_mode(tmp_path, "high", heartbeat_age=1)
    _, h = helper(tmp_path)
    h.startup()
    h.tick()
    assert status(tmp_path)["controllable"] is False
    hwmon = make_macsmc(tmp_path)
    h.tick()
    assert status(tmp_path)["controllable"] is True
    assert (hwmon / "fan1_target").read_text() == "4296"


def test_dell_handback_fails_without_matching_enable(tmp_path: Path) -> None:
    daemon = load_daemon("fan_dell_missing_enable")
    hwmon = make_dell(tmp_path)
    (hwmon / "pwm1_enable").unlink()
    assert daemon.hand_back("dell", hwmon, tmp_path) is False


def test_helper_recovers_when_fan_targets_appear_late(tmp_path: Path) -> None:
    hwmon = make_macsmc(tmp_path)
    saved = {path.name: path.read_text() for path in hwmon.glob("fan*_target")}
    for name in saved:
        (hwmon / name).unlink()
    set_temp(tmp_path, 70)
    request_mode(tmp_path, "high", heartbeat_age=1)
    _, h = helper(tmp_path)
    h.startup()
    h.tick()
    assert status(tmp_path)["controllable"] is False
    for name, value in saved.items():
        (hwmon / name).write_text(value)
    h.tick()
    assert status(tmp_path)["controllable"] is True


def test_dell_control_does_not_write_without_enable(tmp_path: Path) -> None:
    hwmon = make_dell(tmp_path)
    (hwmon / "pwm1_enable").unlink()
    set_temp(tmp_path, 70)
    _, h = helper(tmp_path)
    h.startup()
    h.tick()
    assert status(tmp_path)["controllable"] is False
    assert (hwmon / "pwm1").read_text().strip() == "128"


def test_macsmc_handback_does_not_succeed_without_targets(tmp_path: Path) -> None:
    daemon = load_daemon("fan_no_targets")
    hwmon = make_macsmc(tmp_path)
    for path in hwmon.glob("fan*_target"):
        path.unlink()
    assert daemon.hand_back("macsmc", hwmon, tmp_path) is False


def test_failed_handback_is_retried_without_reapplying_speed(tmp_path: Path, monkeypatch) -> None:
    make_macsmc(tmp_path)
    set_temp(tmp_path, 70)
    request_mode(tmp_path, "high", heartbeat_age=1)
    daemon, h = helper(tmp_path)
    original = daemon._write_attr
    failed = {"speed": False, "release": False}
    def flaky(path: Path, value: str) -> bool:
        if path.name == "fan1_target" and value != "0" and not failed["speed"]:
            failed["speed"] = True
            return False
        if path.name == "fan1_target" and value == "0" and not failed["release"]:
            failed["release"] = True
            return False
        return original(path, value)
    monkeypatch.setattr(daemon, "_write_attr", flaky)
    h.startup()
    h.tick()
    assert status(tmp_path)["handback_ok"] is False
    h.tick()
    assert status(tmp_path)["handback_ok"] is True
    assert status(tmp_path)["controllable"] is False
    assert fan_control_param(tmp_path) == "N"


def test_dell_all_discovered_fans_follow_preset(tmp_path: Path) -> None:
    hwmon = make_dell(tmp_path)
    (hwmon / "pwm3").write_text("128")
    (hwmon / "pwm3_enable").write_text("2")
    set_temp(tmp_path, 70)
    request_mode(tmp_path, "high", heartbeat_age=1)
    _, h = helper(tmp_path)
    h.startup()
    h.tick()
    assert status(tmp_path)["controllable"] is True
    assert (hwmon / "pwm3").read_text() == "255"
    assert (hwmon / "pwm3_enable").read_text() == "1"


def test_partial_control_remembers_missing_target_for_handback(tmp_path: Path, monkeypatch) -> None:
    hwmon = make_macsmc(tmp_path)
    set_temp(tmp_path, 70)
    request_mode(tmp_path, "high", heartbeat_age=1)
    daemon, h = helper(tmp_path)
    original = daemon._write_attr
    def disappearing(path: Path, value: str) -> bool:
        if path.name == "fan1_target" and value != "0":
            (hwmon / "fan2_target").unlink(missing_ok=True)
            return False
        return original(path, value)
    monkeypatch.setattr(daemon, "_write_attr", disappearing)
    h.startup()
    h.tick()
    assert status(tmp_path)["handback_ok"] is False


def test_disappearing_controlled_fan_causes_unverified_handback(tmp_path: Path) -> None:
    hwmon = make_macsmc(tmp_path)
    set_temp(tmp_path, 70)
    request_mode(tmp_path, "high", heartbeat_age=1)
    _, h = helper(tmp_path)
    h.startup()
    h.tick()
    assert status(tmp_path)["controllable"] is True
    (hwmon / "fan2_target").unlink()
    h.tick()
    assert status(tmp_path)["controllable"] is False
    assert status(tmp_path)["handback_ok"] is False


def test_temperature_loss_hands_control_back(tmp_path: Path) -> None:
    hwmon = make_macsmc(tmp_path)
    set_temp(tmp_path, 70)
    request_mode(tmp_path, "auto", heartbeat_age=1)
    _, h = helper(tmp_path)
    h.startup()
    h.tick()
    assert status(tmp_path)["controllable"] is True
    (tmp_path / "sys/class/thermal/thermal_zone0/temp").unlink()
    h.tick()
    assert status(tmp_path)["controllable"] is False
    assert "temperature" in status(tmp_path)["error"].lower()
    assert fan_control_param(tmp_path) == "N"
    assert (hwmon / "fan1_target").read_text() == "0"


def test_lost_hardware_latches_until_handback(tmp_path: Path) -> None:
    hwmon = make_macsmc(tmp_path)
    set_temp(tmp_path, 70)
    request_mode(tmp_path, "high", heartbeat_age=1)
    _, h = helper(tmp_path)
    h.startup()
    h.tick()
    (hwmon / "name").unlink()
    h.tick()
    assert status(tmp_path)["controllable"] is False
    assert status(tmp_path)["handback_ok"] is False
    (hwmon / "name").write_text("macsmc_hwmon\n")
    h.tick()
    assert status(tmp_path)["controllable"] is False
    assert status(tmp_path)["handback_ok"] is True


def test_controlled_targets_survive_new_helper_for_handback(tmp_path: Path) -> None:
    hwmon = make_macsmc(tmp_path)
    set_temp(tmp_path, 70)
    request_mode(tmp_path, "high", heartbeat_age=1)
    daemon, h = helper(tmp_path)
    h.startup()
    h.tick()
    (hwmon / "fan2_target").unlink()
    second = daemon.FanHelper(root=tmp_path, uid=os.getuid())
    assert second.release_fans() is False


def test_cool_battery_does_not_mask_missing_soc_sensor(tmp_path: Path) -> None:
    daemon = load_daemon("fan_primary_sensor")
    hwmon = make_macsmc(tmp_path)
    (hwmon / "temp1_input").write_text("35000")
    (hwmon / "temp1_label").write_text("Battery Hotspot")
    assert daemon.get_max_temp(tmp_path) is None
    (hwmon / "temp2_input").write_text("120000")
    (hwmon / "temp2_label").write_text("SoC Die Temperature")
    assert daemon.get_max_temp(tmp_path) >= 120


def test_new_fan_after_target_snapshot_is_not_controlled(tmp_path: Path, monkeypatch) -> None:
    hwmon = make_macsmc(tmp_path)
    set_temp(tmp_path, 70)
    request_mode(tmp_path, "high", heartbeat_age=1)
    daemon, h = helper(tmp_path)
    original = h._record_targets
    h.startup()
    def record_then_add() -> None:
        original()
        (hwmon / "fan3_target").write_text("0")
        (hwmon / "fan3_min").write_text("1499")
        (hwmon / "fan3_max").write_text("4296")
    monkeypatch.setattr(h, "_record_targets", record_then_add)
    h.tick()
    assert (hwmon / "fan3_target").read_text() == "0"


def test_state_write_failure_releases_previously_controlled_fans(tmp_path: Path, monkeypatch) -> None:
    make_macsmc(tmp_path)
    set_temp(tmp_path, 70)
    request_mode(tmp_path, "high", heartbeat_age=1)
    _, h = helper(tmp_path)
    h.startup()
    h.tick()
    assert fan_control_param(tmp_path) == "Y"
    def fail_record() -> None:
        raise OSError("state storage unavailable")
    monkeypatch.setattr(h, "_record_targets", fail_record)
    h.tick()
    assert fan_control_param(tmp_path) == "N"
    assert status(tmp_path)["controllable"] is False
    assert "state" in status(tmp_path)["error"].lower()


def test_apple_battery_thermal_zone_is_not_a_control_sensor(tmp_path: Path) -> None:
    daemon = load_daemon("fan_battery_zone")
    make_macsmc(tmp_path)
    zone = tmp_path / "sys/class/thermal/thermal_zone0"
    zone.mkdir(parents=True)
    (zone / "type").write_text("macsmc-battery")
    (zone / "temp").write_text("35000")
    assert daemon.get_max_temp(tmp_path) is None


def test_battery_zone_never_masks_missing_cpu_on_dell(tmp_path: Path) -> None:
    daemon = load_daemon("fan_dell_battery_zone")
    make_dell(tmp_path)
    zone = tmp_path / "sys/class/thermal/thermal_zone0"
    zone.mkdir(parents=True)
    (zone / "type").write_text("battery")
    (zone / "temp").write_text("35000")
    assert daemon.get_max_temp(tmp_path) is None


def test_apple_hot_gpu_is_a_control_sensor(tmp_path: Path) -> None:
    daemon = load_daemon("fan_gpu_control_temp")
    hwmon = make_macsmc(tmp_path)
    (hwmon / "temp1_input").write_text("55000")
    (hwmon / "temp1_label").write_text("SoC Die Temperature")
    (hwmon / "temp2_input").write_text("95000")
    (hwmon / "temp2_label").write_text("GPU Tg0D")
    assert daemon.get_max_temp(tmp_path) == 95


def test_unclean_exit_without_target_record_is_unverified(tmp_path: Path) -> None:
    make_macsmc(tmp_path)
    set_temp(tmp_path, 70)
    state = tmp_path / "run/omarchy-fan"
    state.mkdir(parents=True)
    (state / "running").write_text("1")
    _, h = helper(tmp_path)
    h.startup()
    h.tick()
    assert status(tmp_path)["controllable"] is False
    assert status(tmp_path)["handback_ok"] is False


def test_cpu_sensor_loss_is_not_masked_by_cool_gpu(tmp_path: Path) -> None:
    daemon = load_daemon("fan_gpu_only")
    hwmon = make_macsmc(tmp_path)
    (hwmon / "temp1_input").write_text("35000")
    (hwmon / "temp1_label").write_text("GPU Tg04")
    assert daemon.get_max_temp(tmp_path) is None


def test_lost_previously_observed_gpu_sensor_hands_back(tmp_path: Path) -> None:
    hwmon = make_macsmc(tmp_path)
    (hwmon / "temp1_input").write_text("70000")
    (hwmon / "temp1_label").write_text("GPU Tg04")
    set_temp(tmp_path, 70)
    request_mode(tmp_path, "auto", heartbeat_age=1)
    _, h = helper(tmp_path)
    h.startup()
    h.tick()
    assert status(tmp_path)["controllable"] is True
    (hwmon / "temp1_input").unlink()
    h.tick()
    assert status(tmp_path)["controllable"] is False
    assert fan_control_param(tmp_path) == "N"


def test_mac_without_gpu_temperature_does_not_take_control(tmp_path: Path) -> None:
    hwmon = make_macsmc(tmp_path)
    (hwmon / "temp1_input").unlink()
    set_temp(tmp_path, 70)
    request_mode(tmp_path, "high", heartbeat_age=1)
    _, h = helper(tmp_path)
    h.startup()
    h.tick()
    assert status(tmp_path)["controllable"] is False
    assert fan_control_param(tmp_path) == "N"


def test_partial_cpu_sensor_loss_hands_back(tmp_path: Path) -> None:
    hwmon = make_macsmc(tmp_path)
    set_temp(tmp_path, 65)
    (hwmon / "temp2_input").write_text("95000")
    (hwmon / "temp2_label").write_text("SoC Die Temperature")
    request_mode(tmp_path, "auto", heartbeat_age=1)
    _, h = helper(tmp_path)
    h.startup()
    h.tick()
    assert status(tmp_path)["controllable"] is True
    (hwmon / "temp2_input").unlink()
    h.tick()
    assert status(tmp_path)["controllable"] is False
    assert fan_control_param(tmp_path) == "N"


def test_sensor_loss_remains_unavailable_after_restart(tmp_path: Path) -> None:
    hwmon = make_macsmc(tmp_path)
    set_temp(tmp_path, 65)
    (hwmon / "temp2_input").write_text("95000")
    (hwmon / "temp2_label").write_text("SoC Die Temperature")
    request_mode(tmp_path, "auto", heartbeat_age=1)
    daemon, h = helper(tmp_path)
    h.startup()
    h.tick()
    assert status(tmp_path)["controllable"] is True
    h.shutdown()
    (hwmon / "temp2_input").unlink()
    restarted = daemon.FanHelper(root=tmp_path, uid=os.getuid())
    restarted.startup()
    restarted.tick()
    assert status(tmp_path)["controllable"] is False


def test_missing_sensor_state_after_restart_fails_closed(tmp_path: Path) -> None:
    hwmon = make_macsmc(tmp_path)
    set_temp(tmp_path, 65)
    (hwmon / "temp2_input").write_text("95000")
    (hwmon / "temp2_label").write_text("SoC Die Temperature")
    request_mode(tmp_path, "auto", heartbeat_age=1)
    daemon, h = helper(tmp_path)
    h.startup()
    h.tick()
    h.shutdown()
    (hwmon / "temp2_input").unlink()
    (tmp_path / "run/omarchy-fan-sensors/sensors.json").unlink()
    restarted = daemon.FanHelper(root=tmp_path, uid=os.getuid())
    restarted.startup()
    restarted.tick()
    assert status(tmp_path)["controllable"] is False


def test_sensor_state_write_failure_never_enables_fans(tmp_path: Path, monkeypatch) -> None:
    make_macsmc(tmp_path)
    set_temp(tmp_path, 70)
    request_mode(tmp_path, "high", heartbeat_age=1)
    _, h = helper(tmp_path)
    h.startup()
    def fail_record() -> None:
        raise OSError("sensor state unavailable")
    monkeypatch.setattr(h, "_record_sensor_paths", fail_record)
    h.tick()
    h.tick()
    assert status(tmp_path)["controllable"] is False
    assert fan_control_param(tmp_path) == "N"


def test_relabeling_sensor_at_same_path_is_detected(tmp_path: Path) -> None:
    hwmon = make_macsmc(tmp_path)
    set_temp(tmp_path, 65)
    (hwmon / "temp2_input").write_text("95000")
    (hwmon / "temp2_label").write_text("SoC Die Temperature")
    request_mode(tmp_path, "auto", heartbeat_age=1)
    _, h = helper(tmp_path)
    h.startup()
    h.tick()
    assert status(tmp_path)["controllable"] is True
    (hwmon / "temp2_label").write_text("E-cluster Te00")
    (hwmon / "temp2_input").write_text("40000")
    h.tick()
    assert status(tmp_path)["controllable"] is False


def test_deleted_sensor_state_directory_fails_closed(tmp_path: Path) -> None:
    import shutil
    hwmon = make_macsmc(tmp_path)
    set_temp(tmp_path, 65)
    (hwmon / "temp2_input").write_text("95000")
    (hwmon / "temp2_label").write_text("SoC Die Temperature")
    request_mode(tmp_path, "auto", heartbeat_age=1)
    daemon, h = helper(tmp_path)
    h.startup()
    h.tick()
    h.shutdown()
    (hwmon / "temp2_input").unlink()
    shutil.rmtree(tmp_path / "run/omarchy-fan-sensors")
    restarted = daemon.FanHelper(root=tmp_path, uid=os.getuid())
    restarted.startup()
    restarted.tick()
    assert status(tmp_path)["controllable"] is False


def test_partial_cpu_sample_keeps_other_core_history() -> None:
    stats = load(STATS, "fan_partial_core_history")
    state = stats._empty_stats_state()
    stats._update_core_history(state, [{"core": 0, "percent": 10}, {"core": 1, "percent": 20}])
    stats._update_core_history(state, [{"core": 0, "percent": 30}])
    assert list(state["core_history"]["1"]) == [20]


def test_lost_sensor_baseline_does_not_recover_on_second_restart(tmp_path: Path) -> None:
    hwmon = make_macsmc(tmp_path)
    set_temp(tmp_path, 65)
    (hwmon / "temp2_input").write_text("95000")
    (hwmon / "temp2_label").write_text("SoC Die Temperature")
    request_mode(tmp_path, "auto", heartbeat_age=1)
    daemon, h = helper(tmp_path)
    h.startup()
    h.tick()
    h.shutdown()
    (hwmon / "temp2_input").unlink()
    (tmp_path / "run/omarchy-fan-sensors/sensors.json").unlink()
    restarted = daemon.FanHelper(root=tmp_path, uid=os.getuid())
    restarted.startup()
    restarted.tick()
    restarted.shutdown()
    next_restart = daemon.FanHelper(root=tmp_path, uid=os.getuid())
    next_restart.startup()
    next_restart.tick()
    assert status(tmp_path)["controllable"] is False
