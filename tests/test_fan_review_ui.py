from __future__ import annotations

import importlib.util
import os
from pathlib import Path
import shutil
import subprocess

import pytest


ROOT = Path(__file__).resolve().parents[1]


def test_core_history_evicts_an_absent_core() -> None:
    path = ROOT / "plugins/lukedaduke.fan/bin/system_monitor_stats.py"
    spec = importlib.util.spec_from_file_location("fan_review_stats", path)
    assert spec and spec.loader
    stats = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(stats)
    state = stats._empty_stats_state()
    stats._update_core_history(state, [{"core": i, "percent": 10} for i in range(64)])
    current = [{"core": i, "percent": 20} for i in list(range(63)) + [64]]
    stats._update_core_history(state, current)
    assert len(state["core_history"]) == 64
    assert all(str(core["core"]) in state["core_history"] for core in current)
    assert list(state["core_history"]["0"]) == [10, 20]
    assert "63" not in state["core_history"]


def test_panel_status_and_thresholds_in_quickshell(tmp_path: Path) -> None:
    shell = Path("/usr/share/omarchy/shell")
    quickshell = shutil.which("quickshell")
    if os.environ.get("FAN_QML_RUNTIME") != "1":
        pytest.skip("Set FAN_QML_RUNTIME=1 to run the Omarchy Wayland integration test")
    if not quickshell or not (shell / "Ui").is_dir() or not os.environ.get("WAYLAND_DISPLAY"):
        pytest.fail("Quickshell and an Omarchy Wayland session are required")
    for entry in ("Commons", "Ui", "services", "plugins"):
        (tmp_path / entry).symlink_to(shell / entry, target_is_directory=True)
    (tmp_path / "Fan").symlink_to(ROOT / "plugins/lukedaduke.fan", target_is_directory=True)
    shutil.copy(ROOT / "tests/fixtures/fan_panel_review.qml", tmp_path / "shell.qml")
    result = subprocess.run([quickshell, "-p", str(tmp_path)], capture_output=True, text=True, timeout=15)
    assert result.returncode == 0, result.stdout + result.stderr
    assert "FAN_REVIEW_PASS" in result.stdout + result.stderr, result.stdout + result.stderr
