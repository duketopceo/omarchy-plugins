from importlib.machinery import SourceFileLoader
from pathlib import Path

DAEMON = Path(__file__).resolve().parents[1] / 'plugins/lukedaduke.fan/bin/omarchy-fan-daemon'

def load():
    return SourceFileLoader('fan_capability', str(DAEMON)).load_module()

def fan_tree(root):
    hw = root / 'sys/class/hwmon/hwmon1'
    hw.mkdir(parents=True)
    for n in (1, 2):
        for suffix, value in [('target', '1500'), ('min', '1499'), ('max', '5000')]:
            (hw / f'fan{n}_{suffix}').write_text(value)
    return hw

def test_new_kernel_without_manual_opt_in_is_read_only(tmp_path):
    d = load(); hw = fan_tree(tmp_path)
    for node in ('fan-F0Ac', 'fan-F1Ac'):
        (hw / 'device/of_node' / node).mkdir(parents=True)
    assert not d.is_controllable('macsmc', hw, tmp_path)

def test_new_kernel_with_both_manual_flags_is_controllable(tmp_path):
    d = load(); hw = fan_tree(tmp_path)
    for node in ('fan-F0Ac', 'fan-F1Ac'):
        p = hw / 'device/of_node' / node
        p.mkdir(parents=True); (p / 'apple,fan-manual-control').touch()
    assert d.is_controllable('macsmc', hw, tmp_path)

def test_rejected_fan_target_write_is_not_reported_as_success(tmp_path, monkeypatch):
    d = load(); hw = fan_tree(tmp_path)
    monkeypatch.setattr(d, '_write_attr', lambda path, value: False)
    assert d.set_fan_speed('macsmc', hw, 255, tmp_path) is False

def test_tick_reports_read_only_when_write_fails(tmp_path, monkeypatch):
    d = load(); hw = fan_tree(tmp_path); state = {}
    monkeypatch.setattr(d, 'get_hwmon', lambda root: ('macsmc', hw))
    monkeypatch.setattr(d, 'target_uid', lambda *args: -1)
    monkeypatch.setattr(d, 'get_requested_mode', lambda *args, **kwargs: 'auto')
    monkeypatch.setattr(d, 'get_max_temp', lambda root: 80)
    monkeypatch.setattr(d, 'is_controllable', lambda *args: True)
    monkeypatch.setattr(d, 'set_fan_speed', lambda *args: False)
    helper = d.FanHelper(root=tmp_path)
    monkeypatch.setattr(helper, 'write_status', lambda mode, controllable, hw_type: state.update(controllable=controllable))
    helper.tick()
    assert state['controllable'] is False


def test_partial_write_hands_both_fans_back(tmp_path, monkeypatch):
    daemon = load()
    hw = fan_tree(tmp_path)
    writes = []

    def write(path, value):
        writes.append((path.name, value))
        return not (path.name == "fan2_target" and value != "0")

    monkeypatch.setattr(daemon, "_write_attr", write)
    assert daemon.set_fan_speed("macsmc", hw, 255, tmp_path) is False
    assert ("fan1_target", "0") in writes
    assert ("fan2_target", "0") in writes


def test_single_macsmc_fan_is_supported(tmp_path):
    daemon = load()
    hw = fan_tree(tmp_path)
    for path in hw.glob("fan2_*"):
        path.unlink()
    assert daemon.set_fan_speed("macsmc", hw, 255, tmp_path)
    assert (hw / "fan1_target").read_text() == "5000"


def test_failed_release_is_reported(tmp_path, monkeypatch):
    daemon = load()
    hw = fan_tree(tmp_path)
    monkeypatch.setattr(daemon, "_write_attr", lambda *args: False)
    assert not daemon.set_fan_speed("macsmc", hw, 0, tmp_path)


def test_dell_failure_hands_back_manual_fans(tmp_path, monkeypatch):
    daemon = load()
    hw = tmp_path / "hwmon"
    hw.mkdir()
    for name in ("pwm1", "pwm1_enable", "pwm2", "pwm2_enable"):
        (hw / name).touch()
    writes = []
    def write(path, value):
        writes.append((path.name, value))
        return path.name != "pwm2"
    monkeypatch.setattr(daemon, "_write_attr", write)
    assert not daemon.set_fan_speed("dell", hw, 200, tmp_path)
    assert ("pwm1_enable", "2") in writes
    assert ("pwm2_enable", "2") in writes


def test_auto_curve_balances_noise_and_hot_temperature():
    daemon = load()
    assert daemon.curve_pwm(60, daemon.AUTO_CURVE) == 145
    assert daemon.curve_pwm(80, daemon.AUTO_CURVE) == 230
    assert daemon.curve_pwm(88, daemon.AUTO_CURVE) == 255
    assert daemon.curve_pwm(95, daemon.AUTO_CURVE) == 255
