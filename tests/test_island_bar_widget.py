"""Island 0.8.0 U1/U2: the pill lives in the Omarchy bar as a bar widget backed by the plugin service."""
import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

PLUGIN = Path(__file__).resolve().parents[1] / "plugins/io.github.duketopceo.island"
NODE = shutil.which("node")


def code(name):
    """Source without // comments."""
    return "\n".join(re.sub(r"//.*", "", line) for line in (PLUGIN / name).read_text().splitlines())


def geom(expr):
    if NODE is None:
        pytest.skip("node not installed")
    prog = f"const G = require({json.dumps(str(PLUGIN / 'Geom.js'))}); console.log(JSON.stringify({expr}))"
    out = subprocess.run([NODE, "-e", prog], capture_output=True, text=True, check=True, timeout=20)
    return json.loads(out.stdout)


def test_manifest_pairs_service_and_bar_widget():
    m = json.loads((PLUGIN / "manifest.json").read_text())
    assert m["kinds"] == ["service", "bar-widget"]
    assert "panel" not in m["entryPoints"]
    for key in ("service", "barWidget"):
        assert (PLUGIN / m["entryPoints"][key]).is_file()
    assert m["barWidget"]["defaultSection"] == "center"
    assert m["barWidget"]["allowMultiple"] is False


def test_bar_widget_reads_only_through_the_service():
    src = code("IslandBar.qml")
    assert "bar.shell.serviceFor(w.pluginId)" in src
    # No sources of its own: no polling, processes or file watches in the widget.
    for banned in ("Process {", "FileView", "PollSource", "execDetached"):
        assert banned not in src, banned


def test_bar_widget_exposes_the_summon_contract_and_popout_coordination():
    src = code("IslandBar.qml")
    assert re.search(r"readonly property bool opened:", src)
    assert re.search(r"function open\(\)", src) and re.search(r"function close\(\)", src)
    assert "requestPopout(w)" in src and "releasePopout(w)" in src


def test_bar_widget_draws_a_plain_capsule_without_camera_ears():
    src = code("IslandBar.qml")
    assert "cameraWidth: 0" in src
    assert "hasCutout: false" in src


def test_bar_widget_accepts_file_drops_for_the_shelf():
    assert "shelfDrop(" in code("IslandBar.qml")


def test_window_no_longer_draws_or_taps_the_pill():
    src = code("IslandWindow.qml")
    pill = src.split("Pill {", 1)[1].split("}", 1)[0]
    assert "visible: false" in pill
    assert "onTapped: win.clickOpening" not in src
    # The window takes input only while the card is open.
    assert 'win.zone === "card" ? win.shifted(win.zoneRaw)' in src


def test_window_merges_bar_and_card_hover():
    src = code("IslandWindow.qml")
    assert "hoverHandler.hovered || win.barHovered" in src
    assert "hovered: win.anyHover" in src


def test_alerts_need_a_bar_widget_on_the_screen():
    assert "var blocked = win.barItem === null" in code("IslandWindow.qml")


def test_service_registers_bar_widgets_by_screen():
    src = code("Island.qml")
    for fn in ("function registerBar(", "function unregisterBar(", "function barFor("):
        assert fn in src


def test_anchor_centers_the_card_under_the_widget():
    # 760 px window under a widget centred at x=960 on a 1920 screen.
    assert geom("G.anchorLeft(960, 760, 1920)") == 580


def test_anchor_follows_a_widget_beside_the_right_section():
    # Notched laptop screen: the center box sits beside the right section.
    assert geom("G.anchorLeft(1300, 760, 1728)") == 920


def test_anchor_clamps_to_the_screen_edges():
    assert geom("G.anchorLeft(1700, 760, 1728)") == 968
    assert geom("G.anchorLeft(40, 760, 1728)") == 0


def test_anchor_falls_back_to_the_screen_center():
    assert geom("G.anchorLeft(NaN, 760, 1920)") == 580


def test_hover_over_the_second_capsule_does_not_open_the_card():
    src = code("IslandBar.qml")
    assert "!(w.slots.second && hover.point.position.x >= body.secondX)" in src
    assert "w.win.barHover(w.overMain)" in src


def test_surface_handoff_debounces_only_the_leave_edge():
    src = code("IslandWindow.qml")
    beat = src.split("id: leaveBeat", 1)[1].split("}", 2)[0] + src.split("id: leaveBeat", 1)[1].split("}", 2)[1]
    assert "hoverHandler.hovered || win.barHovered" in beat


def test_art_tint_reads_art_while_the_card_is_closed():
    src = code("IslandWindow.qml")
    body = src.split("id: body", 1)[1]
    assert "id: artTint" not in body          # not inside the body, which hides at rest
    assert src.index("id: artTint") < src.index("id: body")


def test_bar_edge_light_animates_breathe_and_sweep():
    src = code("IslandBar.qml")
    assert "SequentialAnimation on level" in src and "loops: Animation.Infinite" in src
    assert 'running: parent.m === "sweep"' in src


def test_settings_shows_the_placement_command_without_a_bar_widget():
    src = code("SettingsPage.qml")
    assert "Object.keys(page.island.barItems || {}).length === 0" in src
    assert "omarchy bar put io.github.duketopceo.island center" in src


def test_leave_cancels_arming_at_once_and_only_an_open_card_waits():
    src = code("IslandWindow.qml")
    assert re.search(r"if \(!h\) \{\s*if \(win\.cardShown\) leaveBeat\.restart\(\)\s*else win\.dropHover\(\)\s*return", src)


def test_bar_pointer_motion_feeds_the_intent_sampler():
    assert "w.win.barMotion(point.position.x, point.position.y)" in code("IslandBar.qml")
    src = code("IslandWindow.qml")
    body = src.split("function barMotion(", 1)[1].split("\n  }", 1)[0]
    assert 'win.model.state === "arming"' in body and "Intent.add(" in body
    assert src.count("Intent.add(") == 1


def test_either_capsule_tap_opens_the_activity_page():
    src = code("IslandWindow.qml")
    body = src.split("function clickOpening(", 1)[1].split("\n  }", 1)[0]
    assert "Presentation.splitTarget(activity)" in body


@pytest.mark.parametrize("args,inset", [
    ("'top',false,26", 26), ("'top',false,32.4", 32), ("'top',true,26", 0),
    ("'bottom',false,26", 0), ("'left',false,28", 0),
])
def test_only_a_shown_top_bar_pushes_the_window_down(args, inset):
    assert geom(f"G.barInset({args})") == inset


@pytest.mark.parametrize("position,x,y", [
    ("top", 900, 2), ("bottom", 900, 1056), ("right", 2794, 2), ("left", 900, 2),
])
def test_bar_rect_moves_to_screen_coordinates(position, x, y):
    r = geom(f"G.barRect('{position}',1920,1080,26,{{x:900,y:2,width:220,height:22}})")
    assert r == {"x": x, "y": y, "width": 220, "height": 22}


def test_window_starts_below_the_bar_and_reports_its_real_placement():
    src = code("IslandWindow.qml")
    assert "margins.top: win.barInset" in src and "Geom.barInset(" in src
    body = src.split("function snapshot()", 1)[1].split("\n  }", 1)[0]
    assert "var ox = win.leftMargin + win.zoneDX" in body
    assert "win.screen.x + ox" in body and "win.screen.y + win.barInset" in body
    assert "win.barPillRect(ox, win.barInset)" in body
