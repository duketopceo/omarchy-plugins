"""Island 0.7.0 U2: Tokens.js sizes, type roles, window margin, contrast floor (node)."""
import json
import os
import re
import shutil
import subprocess
from pathlib import Path

import pytest

PLUGIN = Path(__file__).resolve().parents[1] / "plugins/io.github.duketopceo.island"
NODE = shutil.which("node")
pytestmark = pytest.mark.skipif(NODE is None, reason="node not installed")
STYLE_QML = Path("/usr/share/omarchy/shell/Commons/Style.qml")
THEMES = Path("/usr/share/omarchy/themes")


def js(module: str, expr: str):
    path = PLUGIN / module
    script = f"const M=require({json.dumps(str(path))});console.log(JSON.stringify({expr}));"
    r = subprocess.run([NODE, "-e", script], capture_output=True, text=True, timeout=20, check=True,
                       env={**os.environ})
    return json.loads(r.stdout)


def tok(expr):
    return js("Tokens.js", expr)


def test_radius_for_compact_height_is_half_the_height():
    assert tok("M.radius(28)") == 14 == 28 / 2


def test_radius_values_from_design():
    assert tok("M.radius(76)") == pytest.approx(18.8)
    assert tok("M.radius(208)") == 32 and tok("M.radius(380)") == 32


def test_card_radius_larger_than_compact_and_never_over_half_height():
    assert tok("M.radius(380)") > tok("M.radius(28)")
    for h in (1, 10, 28, 40, 76, 136, 208, 380):
        assert tok(f"M.radius({h})") <= h / 2


def test_inner_radius_is_outer_minus_inset_never_below_zero():
    assert tok("M.innerRadius(32, 18)") == 14
    assert tok("M.innerRadius(14, 18)") == 0
    assert tok("M.innerRadius(0, 5)") == 0
    assert tok("M.plateRadius(32, 18)") == 14 and tok("M.plateRadius(14, 18)") == 8


def test_grid_and_tile_heights():
    assert tok("M.spacing") == {"hair": 1, "sm": 4, "lg": 8, "xxl": 12, "huge": 18, "control": 28}
    assert tok("[M.tileHeight(1), M.tileHeight(2), M.tileHeight(3), M.tileHeight(4)]") == [28, 64, 100, 136]


def test_card_height_formula_caps_at_380():
    assert tok("M.cardHeight(280)") == 380
    assert tok("M.cardHeight(100)") == 28 + 18 + 100 + 8 + 28 + 18


def test_edge_light_size():
    assert tok("M.EDGE_LIGHT_H") == 2


def test_window_margin_covers_ear_overshoot_and_rim():
    m = tok("M.windowMargin()")
    assert m["side"] == 20 and m["bottom"] == 4
    assert m["top"] == {"cutout": 0, "capsule": 4}
    assert m["side"] >= tok("M.EAR_MAX") + tok("M.OPEN_OVERSHOOT_PX") + tok("M.spacing.hair")


def test_window_margin_overshoot_covers_motion_overshoot():
    over = js("Motion.js", 'M.maxOvershoot(M.preset("open"), 422)')
    assert tok("M.OPEN_OVERSHOOT_PX") >= over


def test_largest_ear_is_not_below_geom_ear_cap_rule():
    # DESIGN.md: fillet 16 px is the largest ear
    assert tok("M.EAR_MAX") == 16


def _style_font_keys():
    src = STYLE_QML.read_text()
    block = src[src.index("readonly property QtObject font"):]
    block = block[:block.index("\n  }\n")]
    return set(re.findall(r"readonly property (?:int|real|string) (\w+):", block))


def test_type_roles_name_real_style_font_keys():
    roles = tok("M.typeRoles")
    assert set(roles) == {"largeTitle", "headline", "display", "title", "body", "label", "caption", "pill", "pillCaption"}
    assert roles["largeTitle"] == {"font": "display", "weight": "bold", "colour": "text"}
    assert roles["headline"] == {"font": "heading", "weight": "semibold", "colour": "text"}
    # card roles never fall under body size (R12); label and caption differ from body by weight/colour
    assert roles["label"]["font"] == "body" and roles["caption"]["font"] == "body"
    assert roles["label"]["weight"] == "semibold" and roles["caption"]["colour"] == "muted"
    assert roles["pill"]["font"] == "bodySmall" and roles["pillCaption"]["font"] == "caption"
    if not STYLE_QML.exists():
        pytest.skip("Omarchy Style.qml not installed")
    keys = _style_font_keys()
    assert {"body", "bodySmall", "caption", "heading", "display"} <= keys   # parser sanity
    for name, r in roles.items():
        assert r["font"] in keys, f"{name} -> {r['font']}"
    for k in tok("[M.icon.control, M.icon.tileHead, M.icon.pill]"):
        assert k in keys


def test_tokens_hold_no_colours():
    src = (PLUGIN / "Tokens.js").read_text()
    assert not re.search(r"#[0-9a-fA-F]{3,8}\b|rgba?\(|Qt\.", src)


# ---- contrast ----

def _parse_colors(path):
    out = {}
    for line in path.read_text().splitlines():
        m = re.match(r'\s*(\w+)\s*=\s*"(#[0-9a-fA-F]{6})"', line)
        if m:
            out[m.group(1)] = m.group(2)
    return out


def _themes():
    if not THEMES.is_dir():
        return []
    return sorted(p for p in THEMES.glob("*/colors.toml"))


def _rgb(h):
    return [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]


@pytest.mark.skipif(not _themes(), reason="no Omarchy themes installed")
def test_caption_colour_meets_4_5_on_every_theme_and_both_surfaces():
    # Color.qml: muted = colors.toml muted || color8 || foreground; popups.background = background,
    # popups.text = foreground. Cutout screens draw pure black instead of the popups background.
    raw_fail = []
    for p in _themes():
        c = _parse_colors(p)
        fg, bg = c["foreground"], c["background"]
        muted = c.get("muted") or c.get("color8") or fg
        for surface_name, surface in (("popups.background", bg), ("black", "#000000")):
            raw = js("Tokens.js", f"M.contrast({json.dumps(_rgb(muted))}, {json.dumps(_rgb(surface))})")
            if raw < 4.5:
                raw_fail.append((p.parent.name, surface_name, round(raw, 2)))
            cap = js("Tokens.js", f"M.captionColor({json.dumps(_rgb(muted))}, {json.dumps(_rgb(fg))}, "
                                  f"{json.dumps(_rgb(surface))})")
            ratio = js("Tokens.js", f"M.contrast({json.dumps(cap)}, {json.dumps(_rgb(surface))})")
            assert ratio >= 4.5, f"{p.parent.name} on {surface_name}: caption {ratio:.2f}"
    names = sorted({n for n, _, _ in raw_fail})
    print(f"\nthemes whose raw Color.muted is under 4.5:1 ({len(names)}/{len(_themes())}): {names}")
    for r in raw_fail:
        print("  ", r)


def test_caption_colour_keeps_muted_when_it_already_passes():
    assert tok("M.captionColor([0.8,0.8,0.8],[1,1,1],[0,0,0])") == [0.8, 0.8, 0.8]


def test_caption_colour_blends_text_toward_surface_just_far_enough():
    cap = tok("M.captionColor([0.1,0.1,0.1],[1,1,1],[0,0,0])")
    ratio = tok(f"M.contrast({json.dumps(cap)}, [0,0,0])")
    assert 4.5 <= ratio < 4.6
