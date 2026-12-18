"""Island 0.7.0 U3: Shape.js path builder (node). KTD4: ears on cutout screens, capsule otherwise."""
import json
import math
import os
import shutil
import subprocess
from pathlib import Path

import pytest

PLUGIN = Path(__file__).resolve().parents[1] / "plugins/io.github.duketopceo.island"
NODE = shutil.which("node")
pytestmark = pytest.mark.skipif(NODE is None, reason="node not installed")


def shape(expr: str):
    path = PLUGIN / "Shape.js"
    script = f"const S=require({json.dumps(str(path))});console.log(JSON.stringify({expr}));"
    r = subprocess.run([NODE, "-e", script], capture_output=True, text=True, timeout=20, check=True,
                       env={**os.environ})
    return json.loads(r.stdout)


def points(segs):
    out = []
    for s in segs:
        if s["t"] == "C":
            out += [(s["c1x"], s["c1y"]), (s["c2x"], s["c2y"]), (s["x"], s["y"])]
        elif s["t"] in ("M", "L"):
            out.append((s["x"], s["y"]))
    return out


def curves(segs):
    """Each C segment with its start point."""
    cur, out = None, []
    for s in segs:
        if s["t"] in ("M", "L"):
            cur = (s["x"], s["y"])
        elif s["t"] == "C":
            out.append((cur, s))
            cur = (s["x"], s["y"])
    return out


def mid(start, c):
    return tuple((start[i] + 3 * c[f"c1{a}"] + 3 * c[f"c2{a}"] + c[a]) / 8 for i, a in enumerate("xy"))


def test_cutout_has_a_concave_ear_at_each_top_corner_and_a_flat_top():
    g = shape("S.build(298, 76, 19, 16, true)")
    assert g["ear"] == 16 and g["inset"] == 16
    segs = g["fill"]
    assert segs[0] == {"t": "M", "x": 0, "y": 0} and segs[-1] == {"t": "Z"}
    # the top edge is one straight line across body plus both ears
    assert segs[1] == {"t": "L", "x": 298 + 32, "y": 0}
    cs = curves(segs)
    ears = [(s, c) for s, c in cs if min(s[1], c["y"]) == 0]   # curves that touch the top edge
    assert len(ears) == 2
    for start, c in ears:
        chord = ((start[0] + c["x"]) / 2, (start[1] + c["y"]) / 2)
        m = mid(start, c)
        # concave toward the body corner: the curve midpoint is nearer the corner than the chord midpoint
        corner = (16, 0) if max(start[0], c["x"]) < 100 else (298 + 16, 0)
        assert math.dist(m, corner) < math.dist(chord, corner)


def test_ear_clamps_so_it_never_overlaps_the_bottom_corner():
    g = shape("S.build(298, 28, 14, 16, true)")      # compact: 28 high, radius 14
    assert g["ear"] == 14
    assert g["ear"] + g["radius"] <= 28


def test_cutout_rim_has_sides_and_bottom_but_no_top_segment():
    g = shape("S.build(298, 76, 19, 16, true)")
    rim = g["rim"]
    assert rim[0]["t"] == "M" and all(s["t"] != "Z" for s in rim)
    ys = [p[1] for p in points(rim)]
    assert min(ys) == g["ear"]                      # starts below the ears
    assert max(ys) == 76                            # reaches the bottom edge
    assert not any(s["t"] == "L" and s["y"] == 0 for s in rim)


def test_capsule_is_a_closed_shape_with_four_corners_and_no_ears():
    g = shape("S.build(272, 28, 14, 16, false)")
    assert g["ear"] == 0 and g["inset"] == 0
    segs = g["fill"]
    assert segs[0]["t"] == "M" and segs[-1] == {"t": "Z"}
    assert len(curves(segs)) == 4
    xs = [p[0] for p in points(segs)]
    ys = [p[1] for p in points(segs)]
    assert (min(xs), max(xs), min(ys), max(ys)) == (0, 272, 0, 28)
    assert g["rim"] == segs                         # a capsule carries its rim all round


@pytest.mark.parametrize("w,h", [(0, 0), (0, 28), (28, 0), (3, 3), (10, 5), (298, 4)])
@pytest.mark.parametrize("cutout", [True, False])
def test_tiny_sizes_stay_well_formed(w, h, cutout):
    g = shape(f"S.build({w}, {h}, 14, 16, {str(cutout).lower()})")
    for key in ("fill", "rim"):
        for x, y in points(g[key]):
            assert math.isfinite(x) and math.isfinite(y)
    assert 0 <= g["ear"] <= 16
    assert g["ear"] + g["radius"] <= max(h, 0) or not cutout
    svg = shape(f"S.svg(S.build({w}, {h}, 14, 16, {str(cutout).lower()}).fill)")
    assert "NaN" not in svg and "Infinity" not in svg


def test_non_finite_input_is_treated_as_zero():
    g = shape("S.build(NaN, undefined, Infinity, NaN, true)")
    for x, y in points(g["fill"]):
        assert math.isfinite(x) and math.isfinite(y)


@pytest.mark.parametrize("w,h,r", [(298, 28, 40), (28, 28, 14), (28, 200, 32), (10, 380, 32), (720, 380, 32)])
def test_radius_never_exceeds_half_the_smaller_side(w, h, r):
    g = shape(f"S.build({w}, {h}, {r}, 16, false)")
    assert g["radius"] <= min(w, h) / 2 + 1e-9
    assert g["radius"] == pytest.approx(min(r, w / 2, h / 2))


def test_svg_string_matches_segments():
    svg = shape("S.svg(S.build(100, 40, 10, 0, false).fill)")
    assert svg.startswith("M ") and svg.endswith("Z")
    assert svg.count("C ") == 4 and svg.count("L ") == 4
    rim = shape("S.svg(S.build(100, 40, 10, 16, true).rim)")
    assert rim.startswith("M ") and "Z" not in rim
