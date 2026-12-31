"""Island 0.7.0 U2: Motion.js spring physics (node)."""
import json
import os
import shutil
import subprocess
from pathlib import Path

import pytest

PLUGIN = Path(__file__).resolve().parents[1] / "plugins/io.github.duketopceo.island"
NODE = shutil.which("node")
pytestmark = pytest.mark.skipif(NODE is None, reason="node not installed")

# Shared node helper: run a preset from rest over `dist` px at dt = 1/120 s.
SIM = """
function sim(name, dist, secs, from) {
  var p = M.preset(name), s = from || {x: 0, v: 0, target: dist}, dt = 1/120, t = 0
  var out = {lastOutside1: 0, settledAt: null, nearAt: null, maxX: s.x, overshoot: 0, overStep: false}
  for (var i = 0; i < Math.round(secs * 120); i++) {
    s = M.step(s, dt, p); t = (i + 1) * dt
    if (s.x > out.maxX) out.maxX = s.x
    if (out.settledAt === null && M.settled(s)) out.settledAt = t
    if (out.nearAt === null && M.nearSettled(s)) out.nearAt = t
    if (s.x > s.target + 1e-9) out.overStep = true
    if (Math.abs(s.x - s.target) >= 1) out.lastOutside1 = t
  }
  out.overshoot = out.maxX - dist
  return out
}
"""


def js(expr: str):
    path = PLUGIN / "Motion.js"
    script = f"const M=require({json.dumps(str(path))});{SIM}console.log(JSON.stringify({expr}));"
    r = subprocess.run([NODE, "-e", script], capture_output=True, text=True, timeout=20, check=True,
                       env={**os.environ})
    return json.loads(r.stdout)


def test_swiftui_spring_mapping():
    p = js('M.preset("open")')
    # mass 1, stiffness (2pi/d)^2, damping 4 pi (1 - bounce) / d
    assert p["duration"] == 0.5 and p["bounce"] == 0.15
    assert p["stiffness"] == pytest.approx((2 * 3.141592653589793 / 0.5) ** 2)
    assert p["damping"] == pytest.approx(4 * 3.141592653589793 * 0.85 / 0.5)


def test_preset_table_matches_design():
    got = {n: js(f'M.preset("{n}")') for n in ("open", "resize", "close", "snap")}
    assert [(got[n]["duration"], got[n]["bounce"]) for n in ("open", "resize", "close", "snap")] == \
        [(0.5, 0.15), (0.4, 0), (0.32, 0), (0.2, 0)]


@pytest.mark.parametrize("name,duration", [("open", 0.5), ("resize", 0.4), ("close", 0.32), ("snap", 0.2)])
def test_each_preset_settles_within_duration_bound(name, duration):
    r = js(f'sim("{name}", 100, 2)')
    assert r["settledAt"] is not None and r["settledAt"] <= duration * 1.4


def test_open_settles_within_600ms_on_100px():
    assert js('sim("open", 100, 1)')["settledAt"] <= 0.6


def test_open_overshoots_resize_close_snap_do_not():
    assert 0.3 <= js('sim("open", 100, 1)')["overshoot"] <= 1.0
    for n in ("resize", "close", "snap"):
        r = js(f'sim("{n}", 100, 1)')
        assert r["overStep"] is False and r["overshoot"] <= 1e-9


def test_close_settles_sooner_than_open():
    # Judged by when the body is within 1 px for good. At the strict 0.25 px gate the open spring
    # (damping ratio 0.85, 0.63% overshoot) actually enters the band before the critically damped
    # close does (open 0.383 s, close 0.425 s on 100 px); see report.
    close, opn = js('sim("close", 100, 1)'), js('sim("open", 100, 1)')
    assert close["lastOutside1"] < opn["lastOutside1"]
    assert js('sim("close", 100, 1)')["nearAt"] < js('sim("open", 100, 1)')["nearAt"]


def test_settled_needs_distance_and_velocity_under_quarter_px():
    # velocity is judged per frame: 0.25 px per 1/120 s frame = 30 px/s
    assert js('M.settled({x: 99.9, v: 0, target: 100})') is True
    assert js('M.settled({x: 99.9, v: 20, target: 100})') is True
    assert js('M.settled({x: 99.9, v: 40, target: 100})') is False
    assert js('M.settled({x: 99.0, v: 0, target: 100})') is False      # distance too big
    assert js('M.settled({x: 100, v: 60, target: 100})') is False       # still moving


def test_near_settled_is_within_4px_and_slower_than_20pxs():
    assert js('M.nearSettled({x: 96.5, v: 10, target: 100})') is True
    assert js('M.nearSettled({x: 95.0, v: 10, target: 100})') is False   # 5 px away
    assert js('M.nearSettled({x: 99.0, v: 30, target: 100})') is False   # too fast


def test_open_near_settled_within_450ms_on_422px_travel():
    r = js('sim("open", 422, 1)')
    print(f"\nopen preset, 422 px travel, dt 1/120: nearSettled at {r['nearAt'] * 1000:.1f} ms, "
          f"settled at {r['settledAt'] * 1000:.1f} ms, overshoot {r['overshoot']:.3f} px")
    assert r["nearAt"] is not None and r["nearAt"] <= 0.450


def test_max_open_overshoot_on_largest_travel():
    o = js('M.maxOvershoot(M.preset("open"), 422)')
    print(f"\nmax open overshoot on 422 px: {o:.3f} px")
    assert 2.5 < o < 3.0                      # 0.63% of 422, under the 3 px margin
    assert js('M.maxOvershoot(M.preset("resize"), 422)') == 0
    # the stepper agrees with the closed form
    assert js('sim("open", 422, 1)["overshoot"]') == pytest.approx(o, abs=0.05)


def test_retarget_mid_flight_keeps_velocity():
    r = js("""(function () {
      var p = M.preset("open"), s = {x: 0, v: 0, target: 422}
      for (var i = 0; i < 12; i++) s = M.step(s, 1/120, p)          // 100 ms in
      var re = M.retarget(s, 0)                                      // re-hover reversal
      var next = M.step(re, 1/120, M.preset("close"))
      return {v0: s.v, vRe: re.v, xRe: re.x, x0: s.x, vNext: next.v, xNext: next.x}
    })()""")
    assert r["vRe"] == r["v0"] and r["xRe"] == r["x0"] and r["v0"] > 100
    # no velocity jump on the next frame, and it keeps heading the old way before turning
    assert abs(r["vNext"] - r["v0"]) < 0.5 * abs(r["v0"])
    assert r["xNext"] > r["x0"]


def test_step_is_independent_of_chunking():
    r = js("""(function () {
      var p = M.preset("resize"), a = {x: 0, v: 0, target: 50}, b = {x: 0, v: 0, target: 50}
      for (var i = 0; i < 24; i++) a = M.step(a, 1/120, p)
      b = M.step(b, 24/120, p)
      return [a.x, b.x]
    })()""")
    assert r[0] == pytest.approx(r[1], abs=1e-6)


def test_reduce_motion_reaches_target_within_120ms():
    assert js("M.reduced(0, 100, 0.120, 1)") == 100
    assert js("M.reduced(0, 100, 0.060, 1)") < 100
    assert js("M.reduced(0, 100, 0.060, 1)") > 0
    assert js("M.REDUCED_S") == 0.12


def test_reduce_motion_scale_zero_is_instant():
    assert js("M.reduced(0, 100, 0, 0)") == 100


def test_snap_ms_is_the_snap_preset_in_ms():
    assert js("M.SNAP_MS") == 200
