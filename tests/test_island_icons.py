"""Island 0.7.0: the drawn icon set (Icons.js) and its Icon.qml renderer."""
import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

PLUGIN = Path(__file__).resolve().parents[1] / "plugins/io.github.duketopceo.island"

pytestmark = pytest.mark.skipif(shutil.which("node") is None, reason="node not installed")


def js(expr):
    prog = (f"const I = require({json.dumps(str(PLUGIN / 'Icons.js'))});"
            f"const G = require({json.dumps(str(PLUGIN / 'Glyphs.js'))});"
            f"console.log(JSON.stringify({expr}))")
    return json.loads(subprocess.run(["node", "-e", prog], capture_output=True, text=True, check=True).stdout)


FIRST_SET = {"play", "pause", "next", "previous", "stop", "record", "close", "check", "mic", "bell", "folder", "music",
             "timer", "timer-paused", "bell-off"}


def test_first_set_is_drawn():
    names = js("Object.keys(I.ICONS).map(k => I.ICONS[k].name)")
    assert set(names) == FIRST_SET


def test_paths_stay_on_the_24_grid():
    paths = js("Object.keys(I.ICONS).map(k => I.ICONS[k].d)")
    for d in paths:
        assert re.fullmatch(r"[MmLlHhVvAaZzCc0-9 .,\-]+", d), d
        for n in re.findall(r"-?\d+(?:\.\d+)?", d):
            assert -24 <= float(n) <= 24, (d, n)


def test_glyph_strings_resolve_by_code_point():
    got = js("['play','pause','next','previous','stop','cancel','check','bell','folder','music']"
             ".map(n => I.lookup(G.GLYPHS[n]) && I.lookup(G.GLYPHS[n]).name)")
    assert got == ["play", "pause", "next", "previous", "stop", "close", "check", "bell", "folder", "music"]


def test_unknown_and_words_fall_back_to_text():
    assert js("[I.lookup(''), I.lookup('Join'), I.lookup('+1 min'), I.lookup(null), I.lookup(G.GLYPHS.wifi)]") == [None] * 5


def test_code_point_decodes_surrogate_pairs():
    assert js("[I.codePoint(G.GLYPHS.play), I.codePoint('A'), I.codePoint('ab')]") == [0xF040A, 65, -1]


def test_icon_keeps_stroke_constant_and_theme_coloured():
    src = (PLUGIN / "Icon.qml").read_text()
    assert "Icons.STROKE * Icons.GRID / Math.max(1, icon.size)" in src
    assert "Commons.Color.popups.text" in src
    assert "visible: !icon.drawn" in src
