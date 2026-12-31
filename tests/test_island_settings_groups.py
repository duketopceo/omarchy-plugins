"""U7: Settings in grouped sections (SettingsGroups.js, SettingsPage.qml static checks)."""

from __future__ import annotations

import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

PLUGIN = Path(__file__).resolve().parents[1] / "plugins/io.github.duketopceo.island"
pytestmark = pytest.mark.skipif(shutil.which("node") is None, reason="node not installed")

# The toggle keys that were inline in SettingsPage.qml before U7.
LEGACY_KEYS = [
    "dictation", "media", "charging", "hud", "screenRecording", "privacy", "dnd", "bluetooth",
    "calendar", "reminders", "alerts", "weather", "sansFont", "agents", "steps", "messages",
    "dayflow", "shots", "live", "shelf", "clipboard", "digests", "notifications", "permissions",
]


def node(module: str, expr: str):
    script = f"const M=require({json.dumps(str(PLUGIN / module))});console.log(JSON.stringify({expr}));"
    r = subprocess.run(["node", "-e", script], capture_output=True, text=True, timeout=20, check=True)
    return json.loads(r.stdout)


def groups():
    return node("SettingsGroups.js", "M.GROUPS")


def all_keys():
    return [t["key"] for g in groups() for t in g["toggles"]]


def test_group_order():
    assert [g["title"] for g in groups()] == ["Activities", "Agents", "Pages", "Appearance"]


def test_every_legacy_key_in_exactly_one_group():
    keys = all_keys()
    for k in LEGACY_KEYS:
        assert keys.count(k) == 1, k
    assert sorted(keys) == sorted(LEGACY_KEYS + ["edgeLight", "glass"])


def test_group_membership():
    by = {g["title"]: [t["key"] for t in g["toggles"]] for g in groups()}
    assert by["Agents"] == ["agents", "steps", "permissions"]
    assert by["Pages"] == ["messages", "dayflow", "shots", "shelf", "clipboard", "notifications", "digests"]
    assert by["Appearance"] == ["sansFont", "edgeLight", "glass"]
    assert len(by["Activities"]) == 13 and "live" in by["Activities"]


def test_every_key_exists_in_settings_defaults():
    defaults = node("Settings.js", "M.DEFAULTS")
    for k in all_keys():
        assert k in defaults, k
        assert isinstance(defaults[k], bool), k


def test_off_by_default_is_exactly_the_false_defaults_among_grouped_keys():
    defaults = node("Settings.js", "M.DEFAULTS")
    off = node("SettingsGroups.js", "M.OFF_BY_DEFAULT")
    assert {k for k in off if off[k]} == {k for k in all_keys() if defaults[k] is False}


def test_new_defaults():
    d = node("Settings.js", "M.DEFAULTS")
    assert d["edgeLight"] is True and d["glass"] is False


def test_glass_row_has_helper_text_naming_the_readme_rule():
    glass = [t for g in groups() for t in g["toggles"] if t["key"] == "glass"][0]
    assert "README" in glass["helper"] and "capsule" in glass["helper"]


def test_every_toggle_has_a_label():
    for g in groups():
        for t in g["toggles"]:
            assert t["label"].strip(), t["key"]


def test_page_is_a_flickable_fed_by_the_groups_module():
    qml = (PLUGIN / "SettingsPage.qml").read_text()
    assert 'import "SettingsGroups.js"' in qml
    assert "Flickable" in qml
    assert "56" in qml  # wheel step per notch


def test_page_has_overflow_fade_cue_on_both_edges():
    qml = (PLUGIN / "SettingsPage.qml").read_text()
    assert "topFade" in qml and "bottomFade" in qml
    assert "atYBeginning" in qml and "atYEnd" in qml


def test_page_resets_scroll_on_reopen():
    qml = (PLUGIN / "SettingsPage.qml").read_text()
    assert re.search(r"onVisibleChanged[^\n]*", qml) and "contentY = 0" in qml


def test_page_no_longer_holds_inline_toggle_array():
    qml = (PLUGIN / "SettingsPage.qml").read_text()
    assert "property var toggles" not in qml
    assert 'key: "dictation"' not in qml


def test_settings_wheel_ignores_zero_delta_and_follows_touchpad_pixels():
    src = (PLUGIN / "SettingsPage.qml").read_text()
    assert "if (event.angleDelta.y === 0) return" in src
    assert "event.pixelDelta.y !== 0" in src
