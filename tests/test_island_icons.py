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


def used_code_points():
    """Every glyph code point the plugin's .js modules name: cp()/_cp() calls,
    String.fromCharCode surrogate pairs and literal plane-15 characters."""
    found = {}
    for f in sorted(PLUGIN.glob("*.js")):
        if f.name == "Icons.js":
            continue
        src = f.read_text()
        cps = [int(h, 16) for h in re.findall(r"\b_?cp\(\s*(0x[0-9A-Fa-f]{5})\s*\)", src)]
        for hi, lo in re.findall(r"fromCharCode\(\s*(0x[Dd][89ABab][0-9A-Fa-f]{2})\s*,\s*(0x[Dd][C-Fc-f][0-9A-Fa-f]{2})\s*\)", src):
            cps.append((int(hi, 16) - 0xD800) * 0x400 + int(lo, 16) - 0xDC00 + 0x10000)
        cps += [ord(c) for c in src if ord(c) >= 0xF0000]
        for c in cps:
            found.setdefault(c, f.name)
    return found


def test_every_glyph_the_modules_use_is_drawn():
    used = used_code_points()
    assert len(used) >= 49, "the scan stopped finding glyphs"
    drawn = set(js("Object.keys(I.ICONS).map(Number)"))
    missing = {hex(c): used[c] for c in sorted(used) if c not in drawn}
    assert not missing, f"{len(missing)} fall back to the font: {missing}"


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
    assert js("[I.lookup(''), I.lookup('Join'), I.lookup('+1 min'), I.lookup(null), I.lookup('A')]") == [None] * 5


def test_code_point_decodes_surrogate_pairs():
    assert js("[I.codePoint(G.GLYPHS.play), I.codePoint('A'), I.codePoint('ab')]") == [0xF040A, 65, -1]


def test_icon_keeps_stroke_constant_and_theme_coloured():
    src = (PLUGIN / "Icon.qml").read_text()
    assert "Icons.STROKE * Icons.GRID / Math.max(1, icon.size)" in src
    assert "Commons.Color.popups.text" in src
    assert "visible: !icon.drawn" in src


def test_no_qml_draws_a_glyph_as_plain_text():
    # R7: every glyph renders through Icon.qml; `text:` bound to a glyph value would bypass it.
    bad = []
    pat = re.compile(r"^\s*text:\s*(Glyphs\.GLYPHS|Glyphs\.profileGlyph|Dnd\.GLYPH|[A-Za-z.]*\bGLYPH\b)")
    for f in sorted(PLUGIN.glob("*.qml")):
        for n, line in enumerate(f.read_text().splitlines(), 1):
            if pat.search(line):
                bad.append(f"{f.name}:{n}")
    assert bad == []


def test_icon_blocks_set_only_icon_properties():
    # Icon.qml has glyph/size/color/pixelSize/weight; a Txt-only property left over
    # from a Txt -> Icon swap fails at load ("Cannot assign to non-existent property")
    # and takes the whole card down with it.
    allowed_bad = ("icon:", "kind:", "text:", "muted:", "horizontalAlignment:", "font.", "wrap:", "elide:")
    bad = []
    for f in sorted(PLUGIN.glob("*.qml")):
        s = f.read_text()
        for m in re.finditer(r"\bIcon \{", s):
            i, depth = m.end(), 1
            while depth:
                depth += {"{": 1, "}": -1}.get(s[i], 0)
                i += 1
            for line in s[m.start():i].splitlines()[1:]:
                if line.strip().startswith(allowed_bad):
                    bad.append(f"{f.name}: {line.strip()}")
    assert bad == []
