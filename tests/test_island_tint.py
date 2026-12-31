"""Tint.js: WCAG contrast and most-saturated accessible colour pick."""

from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
MOD = ROOT / "plugins/io.github.duketopceo.island/Tint.js"

pytestmark = pytest.mark.skipif(shutil.which("node") is None, reason="node not installed")


def js(fn: str, *args):
    script = f"""
    const M = require({json.dumps(str(MOD))});
    const a = JSON.parse(require("fs").readFileSync(0, "utf8"));
    process.stdout.write(JSON.stringify(M[a.fn].apply(null, a.args)));
    """
    out = subprocess.run(
        ["node", "-e", script],
        input=json.dumps({"fn": fn, "args": list(args)}),
        capture_output=True, text=True, timeout=20, check=True,
    ).stdout
    return json.loads(out)


def c(r, g, b):
    return {"r": r, "g": g, "b": b}


BLACK = c(0, 0, 0)
WHITE = c(1, 1, 1)


def test_contrast_extremes_and_symmetry():
    assert js("contrast", WHITE, BLACK) == pytest.approx(21.0)
    assert js("contrast", BLACK, WHITE) == pytest.approx(21.0)
    assert js("contrast", WHITE, WHITE) == pytest.approx(1.0)


def test_contrast_mid_grey_vs_black():
    assert js("contrast", c(0.5, 0.5, 0.5), BLACK) == pytest.approx(5.28, abs=0.01)


def test_pick_highest_saturation_among_qualifying():
    dull = c(0.6, 0.6, 0.65)
    vivid = c(1, 0.2, 0.2)
    dark = c(0.05, 0, 0)  # saturated but fails contrast on black
    assert js("pick", [dull, dark, vivid], BLACK) == vivid


def test_pick_none_qualify_or_bad_input():
    assert js("pick", [c(0.02, 0.02, 0.02)], BLACK) is None
    assert js("pick", [], BLACK) is None
    assert js("pick", None, BLACK) is None
    assert js("pick", "red", BLACK) is None


def dimmed(colour, alpha):
    """The colour under a black overlay of this alpha."""
    return c(*(colour[k] * (1 - alpha) for k in "rgb"))


def test_wash_dim_brings_white_text_on_bright_yellow_to_aa():
    yellow = c(1, 0.92, 0.1)
    alpha = js("washDim", yellow, WHITE)
    assert 0 < alpha < 1
    assert js("contrast", dimmed(yellow, alpha), WHITE) >= 4.5
    # the smallest dim that does it, not a blackout
    assert js("contrast", dimmed(yellow, alpha), WHITE) < 4.6


def test_wash_dim_is_zero_when_text_already_reads():
    assert js("washDim", c(32 / 255, 32 / 255, 64 / 255), WHITE) == 0


def test_wash_dim_says_so_when_a_dark_overlay_cannot_help_dark_text():
    assert js("washDim", c(0.2, 0.2, 0.2), BLACK) == -1
    # white surface, grey ink, black art at the wash's top alpha
    assert js("washDim", c(0.74, 0.74, 0.74), c(0.4, 0.4, 0.4)) == -1


def test_wash_dim_protects_the_dimmer_of_two_inks():
    surface, text, caption = c(0.1, 0.1, 0.1), c(0.9, 0.9, 0.9), c(0.6, 0.6, 0.6)
    washed = c(*(surface[k] * 0.74 + 0.26 for k in "rgb"))
    assert js("washDim", washed, text) == 0
    alpha = js("washDim", washed, [text, caption])
    assert 0 < alpha < 1
    assert js("contrast", dimmed(washed, alpha), caption) >= 4.5


def test_behind_composites_glass_over_the_worst_backdrop():
    assert js("behind", BLACK, 0.78, WHITE)["r"] == pytest.approx(0.22)
    assert js("behind", WHITE, 0.78, BLACK)["r"] == pytest.approx(0.78)
    assert js("behind", c(0.3, 0.3, 0.3), 1, WHITE)["r"] == pytest.approx(0.3)


def test_wash_dim_covers_the_weak_end_of_the_gradient():
    # Grey glass at alpha 0.78 under black art: the top stop reads, the bottom does not.
    glass = 0.4 * 0.78 + 0.22
    top, bottom = ({k: glass * (1 - a) for k in "rgb"} for a in (0.26, 0.06))
    assert js("washDim", top, WHITE) == 0
    dim = js("washDimStops", [top, bottom], WHITE)
    assert dim > 0
    assert js("contrast", {k: v * (1 - dim) for k, v in bottom.items()}, WHITE) >= 4.5
