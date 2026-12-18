"""External.js: validates, clamps and maps script-posted live entries to activities (node)."""

from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path

import pytest

PLUGIN = Path(__file__).resolve().parents[1] / "plugins/io.github.duketopceo.island"
pytestmark = pytest.mark.skipif(shutil.which("node") is None, reason="node not installed")

NOW_S = 1_000_000
NOW_MS = NOW_S * 1000


def run(entries, now_ms=NOW_MS):
    script = f"""
    const E = require({json.dumps(str(PLUGIN / "External.js"))});
    const A = require({json.dumps(str(PLUGIN / "Activity.js"))});
    const G = require({json.dumps(str(PLUGIN / "Glyphs.js"))});
    const a = JSON.parse(require("fs").readFileSync(0, "utf8"));
    process.stdout.write(JSON.stringify(E.activities(a.entries, a.now, G.GLYPHS)));
    """
    out = subprocess.run(["node", "-e", script], input=json.dumps({"entries": entries, "now": now_ms}),
                         capture_output=True, text=True, timeout=20, check=True).stdout
    return json.loads(out)


def entry(**kw):
    base = {"id": "build", "text": "Deploy", "priority": "live", "ttl": 300, "updated": NOW_S}
    base.update(kw)
    return base


def test_priority_names_map_to_45_40_30_20():
    got = {p: run([entry(priority=p)])[0]["priority"] for p in ("critical", "live", "timed", "info")}
    assert got == {"critical": 45, "live": 40, "timed": 30, "info": 20}


def test_critical_external_ranks_below_dictation_and_agent_attention():
    script = f"""
    const E = require({json.dumps(str(PLUGIN / "External.js"))});
    const A = require({json.dumps(str(PLUGIN / "Activity.js"))});
    const G = require({json.dumps(str(PLUGIN / "Glyphs.js"))});
    const ext = E.activities([{json.dumps(entry(priority="critical"))}], {NOW_MS}, G.GLYPHS);
    const list = ext.concat([{{id:"agent-attention",active:true,priority:70,text:"1 needs you"}},
                             {{id:"dictation",active:true,priority:90,text:"Listening"}}]);
    const l = A.layout(list, [], false, {NOW_MS});
    process.stdout.write(JSON.stringify([l.top.id, l.second.id, l.rows.map(r => r.id)]));
    """
    out = subprocess.run(["node", "-e", script], capture_output=True, text=True, timeout=20, check=True).stdout
    top, second, rows = json.loads(out)
    assert (top, second) == ("dictation", "agent-attention") and rows == ["agent-attention", "ext:build"]


def test_entry_expires_after_ttl_and_ttl_over_an_hour_is_clamped():
    e = entry(ttl=60)
    assert len(run([e], (NOW_S + 59) * 1000)) == 1
    assert run([e], (NOW_S + 60) * 1000) == []
    big = entry(ttl=999999)
    assert len(run([big], (NOW_S + 3599) * 1000)) == 1
    assert run([big], (NOW_S + 3600) * 1000) == []


def test_missing_ttl_defaults_to_five_minutes():
    e = entry()
    del e["ttl"]
    assert len(run([e], (NOW_S + 299) * 1000)) == 1
    assert run([e], (NOW_S + 300) * 1000) == []


def test_activity_expires_on_its_own_via_until():
    a = run([entry(ttl=60)])[0]
    assert a["until"] == (NOW_S + 60) * 1000 and a["active"] is True


def test_unknown_glyph_falls_back_and_known_glyph_resolves():
    known = run([entry(glyph="bell")])[0]["glyph"]
    default = run([entry()])[0]["glyph"]
    assert known != default
    for bad in ("nonsense", "constructor", "__proto__", "<b>x</b>", 5):
        assert run([entry(glyph=bad)])[0]["glyph"] == default


def test_open_argv_and_url_fields_are_ignored():
    a = run([entry(open="xdg-open /x", argv=["rm", "-rf"], url="https://x.test", command="x", card="Step 2")])[0]
    assert set(a) <= {"id", "active", "priority", "text", "glyph", "card", "until", "progress"}
    assert "xdg-open" not in json.dumps(a) and "https" not in json.dumps(a) and "rm" not in a.get("card", "")


def test_text_is_clamped_and_blank_entries_are_dropped():
    a = run([entry(text="x" * 500, card="y" * 500)])[0]
    assert 0 < len(a["text"]) <= 40 and 0 < len(a["card"]) <= 120
    assert run([entry(text="   ")]) == [] and run([entry(text=None)]) == []


def test_progress_shows_in_card_and_out_of_range_is_dropped():
    assert "40%" in run([entry(progress=0.4)])[0]["card"]
    assert "progress" not in run([entry(progress=7)])[0] and "%" not in run([entry(progress=7)])[0]["card"]


def test_bad_ids_and_non_objects_are_dropped_and_at_most_eight_kept():
    assert run([entry(id="Bad ID"), "x", None, 3, entry(id="")]) == []
    many = [entry(id=f"e{i}", updated=NOW_S - i) for i in range(12)]
    assert len(run(many)) == 8
    assert run("nope") == []
    assert run([entry(id="a", priority="bogus")])[0]["priority"] == 20
