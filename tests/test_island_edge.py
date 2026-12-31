"""Island 0.7.0 U8: Edge.js (pure edge-light mapping), glass alpha, edge line in the window, README, version."""
import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
PLUGIN = ROOT / "plugins/io.github.duketopceo.island"
NODE = shutil.which("node")
needs_node = pytest.mark.skipif(NODE is None, reason="node not installed")


def edge(expr: str):
    script = f"const M=require({json.dumps(str(PLUGIN / 'Edge.js'))});console.log(JSON.stringify({expr}));"
    r = subprocess.run([NODE, "-e", script], capture_output=True, text=True, timeout=20, check=True)
    return json.loads(r.stdout)


def step(**kw):
    base = {"top": None, "working": 0, "alertId": 0, "prevAlertId": 0, "enabled": True}
    base.update(kw)
    return edge(f"M.step({json.dumps(base)})")


# ---- Edge.js ----

@needs_node
def test_working_agents_with_a_plain_top_activity_breathe():
    r = step(top={"id": "media"}, working=2)
    assert r["mode"] == "breathe"


@needs_node
def test_timer_progress_fills():
    r = step(top={"id": "timer", "progress": 0.4})
    assert r["mode"] == "fill" and r["progress"] == pytest.approx(0.4)


@needs_node
def test_new_alert_id_sweeps_once_then_the_same_id_is_off():
    first = step(alertId=3, prevAlertId=2)
    assert first["mode"] == "sweep" and first["alertId"] == 3
    again = step(alertId=3, prevAlertId=first["alertId"])
    assert again["mode"] == "off" and again["alertId"] == 3


@needs_node
def test_nothing_live_or_setting_off_is_off():
    assert step()["mode"] == "off"
    assert step(top={"id": "timer", "progress": 0.4}, working=2, alertId=5, prevAlertId=4, enabled=False)["mode"] == "off"


@needs_node
def test_disabled_still_remembers_the_alert_so_enabling_later_does_not_sweep():
    r = step(alertId=5, prevAlertId=4, enabled=False)
    assert r["alertId"] == 5
    assert step(alertId=5, prevAlertId=r["alertId"])["mode"] == "off"


@needs_node
def test_progress_out_of_range_is_not_a_fill_and_timer_progress_is_elapsed_share():
    assert step(top={"id": "x", "progress": 1.5})["mode"] == "off"
    m = {"state": "running", "endsAt": 160000, "remainingMs": 0, "totalMs": 100000}
    assert edge(f"M.timerProgress({json.dumps(m)}, 100000)") == pytest.approx(0.4)
    assert edge('M.timerProgress({"state":"idle","totalMs":0,"endsAt":0,"remainingMs":0}, 5)') is None


@needs_node
def test_glass_alpha_is_078_unless_the_body_is_fused_to_the_camera():
    # 0.8.0 U6: the second argument is "fused to the camera cutout", not "screen has a cutout".
    assert edge("M.surfaceAlpha(true, false)") == pytest.approx(0.78)
    assert edge("M.surfaceAlpha(true, true)") == 1
    assert edge("M.surfaceAlpha(false, false)") == 1


# ---- IslandWindow.qml ----

def window() -> str:
    return (PLUGIN / "IslandWindow.qml").read_text()


def test_window_draws_a_two_px_edge_line_from_edge_js():
    t = window()
    assert 'import "Edge.js" as Edge' in t
    assert "Edge.step(" in t and "Edge.timerProgress(" in t
    block = t.split("id: edgeLine", 1)[1]
    assert re.search(r"height:\s*(2\b|Tokens\.EDGE_LIGHT_H\b)", block)   # Tokens pins EDGE_LIGHT_H == 2
    assert "Commons.Color.accent" in block and "Commons.Color.urgent" in block


def test_edge_animation_runs_only_in_breathe_or_sweep_while_visible_and_is_static_under_reduce_motion():
    t = window()
    block = t.split("id: edgeLine", 1)[1]
    runs = re.findall(r"running:\s*([^\n]+)", block)
    assert len(runs) >= 2
    assert any("breathe" in r and "edgeVisible" in r and "reduceMotion" in r for r in runs)
    assert any("sweep" in r and "edgeVisible" in r for r in runs)
    assert "reduceMotion" in t and "Commons.Style.duration(1) === 0" in t


def test_edge_line_sits_inside_the_rim_and_is_hidden_when_off():
    block = window().split("id: edgeLine", 1)[1]
    assert "normalBorderWidth" in block
    assert re.search(r"visible:\s*win\.edgeVisible", block)


def test_glass_reaches_the_card_on_cutout_screens_and_only_the_notch_body_stays_opaque():
    t = window()
    args = t.split("Edge.surfaceAlpha(", 1)[1].split(")", 1)[0]
    assert "win.bodyNotch" in args and "hasCutout" not in args
    fill = t.split("ShapePath {", 1)[1].split("strokeWidth: -1", 1)[0]
    assert "Qt.alpha(" in fill and "surfaceAlpha" in fill
    assert "Qt.rgba(0, 0, 0, 1)" in fill   # the notch body stays pure black


def test_window_never_touches_hyprland_config():
    t = window()
    assert "layer_rule" not in t and "hyprctl" not in t


# ---- README, version, scorecard ----

def test_readme_documents_edge_light_blur_rule_and_changes():
    t = (PLUGIN / "README.md").read_text()
    assert "hl.layer_rule" in t and "omarchy-island" in t
    assert re.search(r"never (changes|writes|edits)[^\n]*Hyprland", t)
    assert "0.7.0" in t and "edge light" in t.lower() and "background blur" in t.lower()


def test_version_is_080_in_manifest_and_catalog():
    assert json.loads((PLUGIN / "manifest.json").read_text())["version"] == "0.8.0"
    cat = json.loads((ROOT / "catalog.json").read_text())
    entry = [p for p in cat["plugins"] if p["id"] == "io.github.duketopceo.island"][0]
    assert entry["version"] == "0.8.0"
    assert entry["kinds"] == ["service", "bar-widget"]


def test_review_scorecard_records_070():
    assert "(0.7.0)" in (ROOT / "docs/reviews/io.github.duketopceo.island.md").read_text()
