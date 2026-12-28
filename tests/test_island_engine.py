"""The engine gives the answers Island's JavaScript gives today.

`Geom.js`, `Presentation.js`, `Activity.js`, `Timer.js` and `Motion.js` are the
reference for what they cover, and `dateutil` for repeats. Room, fit and todo
order are new, so they are checked against their rules written out here.
"""

from __future__ import annotations

import hashlib
import json
import math
import os
import random
import shutil
import struct
import subprocess
from datetime import date, datetime, timedelta
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
HOST = ROOT / "engine/host"
PLUGIN = ROOT / "plugins/io.github.duketopceo.island"
WASM = HOST / "core.wasm"
EPOCH = date(1970, 1, 1)
STATES = ["idle", "running", "paused", "done"]

MISSING = [tool for tool in ("cargo", "node") if shutil.which(tool) is None]
try:
    from dateutil import rrule
except ImportError:
    MISSING.append("dateutil")
if MISSING and os.environ.get("REQUIRE_ENGINE") == "1":
    raise RuntimeError(f"the engine tests need {', '.join(MISSING)}")
pytestmark = pytest.mark.skipif(bool(MISSING), reason=f"not installed: {', '.join(MISSING)}")


@pytest.fixture(scope="module")
def engine():
    env = {**os.environ, "CARGO_TARGET_DIR": str(HOST / "target")}
    subprocess.run(["cargo", "build", "--locked", "--quiet"], cwd=HOST, check=True, timeout=600, env=env)
    return HOST / "target/debug/island-engine"


def ask(engine, method, cases, core=None):
    """One reply per case: the result, or the error."""
    lines = "".join(
        json.dumps({"id": i, "method": method, "params": p}) + "\n" for i, p in enumerate(cases)
    )
    args = [engine] + (["--core", core] if core else [])
    out = subprocess.run(args, input=lines, capture_output=True, text=True, timeout=120, check=True)
    replies = [json.loads(line) for line in out.stdout.splitlines()]
    assert [r["id"] for r in replies] == list(range(len(cases)))
    return [r.get("result", r.get("error")) for r in replies]


def js(module, body, cases):
    """`body` is a function of (M, c), run for every case."""
    script = f"""
    const M = require({json.dumps(str(PLUGIN / module))});
    const f = (M, c) => {{ {body} }};
    const cases = JSON.parse(require("fs").readFileSync(0, "utf8"));
    process.stdout.write(JSON.stringify(cases.map(c => f(M, c))));
    """
    out = subprocess.run(
        ["node", "-e", script], input=json.dumps(cases), capture_output=True, text=True, timeout=60, check=True
    )
    return json.loads(out.stdout)


def differences(cases, got, want):
    return [(c, g, w) for c, g, w in zip(cases, got, want, strict=True) if g != w]


# ---- layout ----


def geom_cases():
    r = random.Random(1)
    known = "314 316 414 416 504 514 516 604 614 616 413 415 613 615 713 715 293 313 493"
    models = [f"j{n}" for n in known.split()] + ["j999", "", "imac", "J316"]
    panels = [(3024, 1964), (3456, 2234), (2560, 1664), (2880, 1864), (1920, 1080), (3000, 2000)]
    cases = []

    def off():
        return r.choice([0, 0, 0, 0, 1, 4, 5, -4, -5])

    for _ in range(3000):
        pw, ph = r.choice(panels)
        scale = r.choice([1, 1.25, 1.5, 1.6, 2, 3, 9, 11, 13])
        w, h = pw / scale, ph / scale
        if r.random() < 0.15:
            w, h = h, w
        connector = r.choice(["eDP", "eDP-1", "HDMI", ""])
        cases.append(
            {
                "model": r.choice(models),
                "cutouts": [
                    {"connector": connector, "width": pw + off(), "height": ph + off(), "top": r.choice([0, 32, 74])}
                    for _ in range(r.randint(0, 3))
                ],
                "screen": {
                    "name": r.choice(["eDP-1", "HDMI-A-1", "DP-2"]),
                    "width": w,
                    "height": h,
                    "physicalWidth": pw,
                    "physicalHeight": ph,
                },
                "cameraWidth": r.choice([0, 0, 0, 180, 200.5, -3]),
            }
        )
    zero = {"name": "", "width": 0, "height": 0, "physicalWidth": 0, "physicalHeight": 0}
    cases.append({"model": "", "cutouts": [], "screen": zero, "cameraWidth": 0})
    return cases


def geom_js(cases):
    return js("Geom.js", "return M.compute({cutouts: c.cutouts, model: c.model}, c.screen, c.cameraWidth)", cases)


def test_geom_matches_the_javascript(engine):
    cases = geom_cases()
    want = geom_js(cases)
    assert {w["hasCutout"] for w in want} == {True, False}
    assert differences(cases, ask(engine, "geom", cases), want) == []


def test_pill_matches_the_javascript(engine):
    r = random.Random(2)
    cases = [
        {
            "cameraWidth": r.choice([0, 160, 186, 248, 300]),
            "compactHeight": r.choice([28, 32]),
            "hasCutout": r.random() < 0.5,
            "wantEar": r.choice([0, 20, 36, 56, 57.5, 94, 120, 400, r.uniform(0, 200)]),
            "dots": r.randint(0, 3),
            "media": r.random() < 0.5,
            "bubble": r.random() < 0.5,
            "screenWidth": r.choice([None, 0, 200, 300, 390, 1512, 2560]),
        }
        for _ in range(4000)
    ]
    want = js("Presentation.js", "return M.compact(c, c.wantEar, c)", cases)
    assert differences(cases, ask(engine, "pill", cases), want) == []


def test_card_height_matches_the_javascript(engine):
    r = random.Random(3)
    keys = ["band", "pad", "content", "gap", "pageRowH"]
    cases = []
    for _ in range(1000):
        most = r.choice([20, 200])
        cases.append({**{k: r.uniform(0, most) for k in keys}, "max": 380, "min": r.choice([0, 120])})
    want = js("Presentation.js", "return {height: M.cardHeight(c)}", cases)
    assert {120, 380} <= {w["height"] for w in want}
    assert differences(cases, ask(engine, "cardHeight", cases), want) == []


def test_room_and_fit_never_overlap_a_neighbour(engine):
    r = random.Random(4)
    rooms = [
        {"center": r.uniform(0, 3000), "left": r.uniform(0, 3000), "right": r.uniform(0, 3000), "gap": r.uniform(0, 20)}
        for _ in range(1000)
    ]
    forms = ["hidden", "icon", "short", "full"]
    cases, want = [], []
    for spot, reply in zip(rooms, ask(engine, "room", rooms), strict=True):
        side = min(spot["center"] - spot["left"], spot["right"] - spot["center"]) - spot["gap"]
        assert reply == {"room": max(0, 2 * side)}
        icon = r.uniform(20, 60)
        short = icon + r.uniform(0, 100)
        full = short + r.uniform(0, 200)
        now = r.choice([None, *forms])
        margin = r.choice([0, 12, r.uniform(0, 30)])
        room = r.choice([reply["room"], r.uniform(0, 400), icon, short, full, full + margin])
        cases.append({"room": room, "form": now, "full": full, "short": short, "icon": icon, "margin": margin})
        widths = [0, icon, short, full]
        at = 3 if now is None else forms.index(now)
        fits = [i for i in range(4) if i == 0 or widths[i] + (margin if i > at else 0) <= room]
        want.append({"form": forms[max(fits)], "width": widths[max(fits)]})
    assert differences(cases, ask(engine, "fit", cases), want) == []


# ---- ranking ----


def test_rank_matches_the_javascript(engine):
    r = random.Random(5)
    ids = ["media", "timer", "hud", "charging", "agent", "dictation"]
    cases = []
    for _ in range(5000):
        chosen = [r.choice(ids) for _ in range(r.randint(0, 6))] if r.random() < 0.2 else r.sample(ids, r.randint(0, 6))
        cases.append(
            {
                "list": [
                    {
                        "id": i,
                        "active": r.random() < 0.85,
                        "text": r.choice(["x", "x", "x", ""]),
                        "until": r.choice([None, None, 99, 100, 101]),
                        "priority": r.choice([10, 50, 50, 70, 90]),
                        "cardOnly": r.random() < 0.25,
                    }
                    for i in chosen
                ],
                "held": [r.choice([*ids, "", "gone"]) for _ in range(r.randint(0, 4))],
                "cardShown": r.random() < 0.75,
                "now": 100,
            }
        )
    many = [{"id": f"a{i}", "active": True, "text": "x", "priority": i % 5, "cardOnly": False} for i in range(64)]
    cases.append({"list": many, "held": ["a9", "a63", "a0"], "cardShown": True, "now": 100})
    body = """
    const at = a => a ? c.list.indexOf(a) : null;
    const l = M.layout(c.list, c.held, c.cardShown, c.now);
    return {top: at(l.top), second: at(l.second), rows: l.rows.map(at), held: l.held};
    """
    assert differences(cases, ask(engine, "rank", cases), js("Activity.js", body, cases)) == []


def test_todo_order(engine):
    r = random.Random(6)

    def key(task):
        group = 2 if task["done"] else 0 if task["due"] is not None else 1
        return group, task["due"] if group == 0 else 0, -task["added"]

    cases = [
        {
            "tasks": [
                {"done": r.random() < 0.3, "due": r.choice([None, 1, 2, 3]), "added": r.randint(1, 9)}
                for _ in range(r.randint(0, 25))
            ]
        }
        for _ in range(500)
    ]
    cases.append({"tasks": [{"done": i % 3 == 0, "due": i * 7 % 50, "added": i} for i in range(2000)]})
    want = [{"order": sorted(range(len(c["tasks"])), key=lambda i: key(c["tasks"][i]))} for c in cases]
    assert differences(cases, ask(engine, "todoOrder", cases), want) == []


# ---- timer ----


def timer_model(r, *odd):
    return {
        "state": r.choice(STATES),
        "endsAt": r.choice([0, 999, 1000, 1001, 61_000, 3_700_500]),
        "remainingMs": r.choice([*odd, 0, 1, 1000, 59_999, 86_400_000]),
        "totalMs": r.choice([0, 5000, 86_400_000]),
        "doneUntil": r.choice([0, 1000, 1001, 9000]),
    }


def test_timer_moves_match_the_javascript(engine):
    r = random.Random(7)
    ops = ["start", "pause", "resume", "add", "cancel", "tick"]
    cases = [
        {
            "op": r.choice(ops),
            "ms": r.choice([0, 1, 60_000]),
            "now": r.choice([999, 1000, 1001]),
            "model": timer_model(r),
        }
        for _ in range(4000)
    ]
    body = """
    const takesMs = c.op === "start" || c.op === "add";
    return takesMs ? M[c.op](c.model, c.ms, c.now) : M[c.op](c.model, c.now);
    """
    assert differences(cases, ask(engine, "timer", cases), js("Timer.js", body, cases)) == []


def test_timer_view_matches_the_javascript(engine):
    r = random.Random(8)
    cases = [{"now": r.choice([0, 999, 1000, 1001, 5400]), "model": timer_model(r, -5)} for _ in range(4000)]
    body = """
    const a = M.activity(c.model, c.now);
    const left = M.remaining(c.model, c.now);
    return {active: a.active, state: a.state, left, text: M.fmt(left), nextTickMs: M.nextTickMs(c.model, c.now)};
    """

    def shown(v):
        h, m, s = int(v["hours"]), int(v["minutes"]), int(v["seconds"])
        text = f"{h}:{m:02}:{s:02}" if h else f"{m}:{s:02}"
        return {k: v[k] for k in ("active", "state", "nextTickMs")} | {"left": v["remainingMs"], "text": text}

    got = [shown(v) for v in ask(engine, "timerView", cases)]
    assert differences(cases, got, js("Timer.js", body, cases)) == []


# ---- motion ----


def spring_cases(n, seed):
    r = random.Random(seed)
    presets = [(0.5, 0.15), (0.4, 0), (0.32, 0), (0.2, 0)]
    cases = []
    for _ in range(n):
        duration, bounce = r.choice(presets)
        cases.append(
            {
                "x": r.uniform(0, 720),
                "v": r.choice([0, r.uniform(-4000, 4000)]),
                "target": r.uniform(0, 720),
                "dt": r.choice([0, 1 / 120, 1 / 60, r.uniform(0, 1)]),
                "duration": duration,
                "bounce": bounce,
            }
        )
    return cases


STEP = """
const w = 2 * Math.PI / c.duration;
const p = {stiffness: w * w, ratio: 1 - c.bounce};
"""


def test_spring_matches_the_javascript(engine):
    cases = spring_cases(4000, 9)
    body = STEP + "const s = M.step(c, c.dt, p); return {...s, settled: M.settled(s), nearSettled: M.nearSettled(s)}"
    for case, got, want in zip(cases, ask(engine, "spring", cases), js("Motion.js", body, cases), strict=True):
        assert math.isclose(got["x"], want["x"], rel_tol=1e-9, abs_tol=1e-9), case
        assert math.isclose(got["v"], want["v"], rel_tol=1e-9, abs_tol=1e-6), case
        assert (got["settled"], got["nearSettled"]) == (want["settled"], want["nearSettled"]), case


def test_curve_is_the_javascript_spring_frame_by_frame(engine):
    cases = [{**c, "dt": 1 / 120} for c in spring_cases(200, 10)]
    body = (
        STEP
        + """
    const out = [];
    for (let i = 1; ; i++) {
      const s = M.step(c, i * c.dt, p);
      if (M.settled(s)) { out.push(c.target); return out }
      out.push(s.x);
    }
    """
    )
    cases.append({**cases[0], "x": 0, "v": 0, "target": 720, "dt": 0.001, "duration": 1})
    for case, got, want in zip(cases, ask(engine, "curve", cases), js("Motion.js", body, cases), strict=True):
        assert got["positions"] == pytest.approx(want, rel=1e-9, abs=1e-9), case


# ---- repeats ----


def test_repeats_match_dateutil(engine):
    r = random.Random(11)
    freq = {"day": rrule.DAILY, "week": rrule.WEEKLY, "month": rrule.MONTHLY, "year": rrule.YEARLY}
    starts = [date(2026, 1, 31), date(2024, 2, 29), date(2096, 2, 29), date(2026, 12, 31), date(2027, 1, 4)]
    midnight = datetime.min.time()
    cases, want = [], []
    for _ in range(1500):
        every = r.choice(list(freq))
        first = r.choice(starts) if r.random() < 0.4 else EPOCH + timedelta(days=r.randint(0, 40_000))
        start = first + timedelta(days=r.choice([-20, 0, 0, 1, 45, 400, 4000]))
        start = max(start, EPOCH)
        interval = r.choice([1, 1, 2, 3, 5, 13])
        weekdays = sorted(r.sample(range(7), r.randint(0, 4))) if every == "week" else []
        ending = r.choice(["never", "count", "until"])
        count = r.randint(1, 60) if ending == "count" else None
        until = first + timedelta(days=r.randint(0, 3000)) if ending == "until" else None
        rule = rrule.rrule(
            freq[every],
            dtstart=datetime.combine(first, midnight),
            interval=interval,
            count=count,
            until=until and datetime.combine(until, midnight),
            byweekday=weekdays or None,
        )
        days = []
        for when in rule.xafter(datetime.combine(start, midnight), count=12, inc=True):
            days.append((when.date() - EPOCH).days)
        want.append({"days": days})
        cases.append(
            {
                "every": every,
                "interval": interval,
                "count": count,
                "until": until and (until - EPOCH).days,
                "weekdays": weekdays,
                "first": (first - EPOCH).days,
                "from": (start - EPOCH).days,
                "limit": 12,
            }
        )
    assert differences(cases, ask(engine, "repeat", cases), want) == []


def test_the_longest_repeats_stay_inside_the_time_limit(engine):
    base = {"interval": 1, "first": 0, "from": 2_900_000, "limit": 400}
    cases = [{**base, "every": e, "count": c} for e in ("day", "week", "month", "year") for c in (None, 10_000)]
    cases.append({**base, "every": "week", "count": 10_000, "interval": 999})
    lengths = [len(r["days"]) for r in ask(engine, "repeat", cases)]
    assert lengths == [400, 0, 400, 0, 400, 0, 90, 90, 5]


def test_requests_outside_the_limits_are_refused(engine):
    week = {"every": "week", "interval": 1, "weekdays": [], "first": 1, "from": 1, "limit": 5}
    fit = {"room": 100, "form": None, "full": 90, "short": 50, "icon": 20, "margin": 5}
    move = {"x": 0, "v": 0, "target": 9, "dt": 1 / 120, "duration": 0.5, "bounce": 0}
    many = [{"id": f"a{i}", "active": True, "text": "x", "priority": 1} for i in range(65)]
    wrong = {
        "repeat": [
            {**week, **change}
            for change in (
                {"interval": 0},
                {"interval": 1.5},
                {"interval": 1000},
                {"count": 0},
                {"count": 10_001},
                {"count": 2, "until": 9},
                {"weekdays": [7]},
                {"first": -1},
                {"from": 2_932_897},
                {"limit": 0},
                {"limit": 401},
            )
        ],
        "fit": [{**fit, **change} for change in ({"icon": 0}, {"short": 10}, {"full": 40}, {"margin": -1})],
        "curve": [{**move, **change} for change in ({"dt": 0}, {"duration": 11}, {"duration": 0}, {"bounce": 1})],
        "rank": [{"list": many, "cardShown": False, "now": 0}],
    }
    for method, cases in wrong.items():
        replies = ask(engine, method, cases)
        assert [c for c, reply in zip(cases, replies, strict=True) if reply.get("code") != "bad_params"] == []


# ---- the module itself ----


def test_the_committed_module_was_built_from_these_sources():
    recorded = {}
    for line in (HOST / "core.wasm.sha256").read_text().splitlines():
        digest, name = line.split()
        recorded[(HOST / name).resolve()] = digest
    files = [WASM, *(ROOT / "engine/blood").rglob("*.blood")]
    assert recorded == {f.resolve(): hashlib.sha256(f.read_bytes()).hexdigest() for f in files if f.is_file()}


def test_a_wrong_module_is_noticed(engine, tmp_path):
    """The width of a pill with no camera changed from 160 to 161 inside the module: the comparison must see it."""
    right, wrong = (struct.pack("<d", w) for w in (160.0, 161.0))
    wasm = WASM.read_bytes()
    assert wasm.count(right) == 1
    changed = tmp_path / "wrong.wasm"
    changed.write_bytes(wasm.replace(right, wrong))
    cases = geom_cases()[:50]
    got = ask(engine, "geom", cases, core=changed)
    assert {reply["cameraWidth"] for reply in got} >= {161}
    assert differences(cases, got, geom_js(cases))
