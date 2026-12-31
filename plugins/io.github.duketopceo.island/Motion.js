// Spring physics for the Island, SwiftUI duration/bounce model. ES5, no Qt types.
// A state is { x, v, target } in px and px/s. Springs retarget from their current
// x and v (retarget), never from rest. Values come from DESIGN.md "Motion".
//
//   stiffness k = (2 pi / duration)^2, damping c = 4 pi (1 - bounce) / duration, mass 1
//   damping ratio z = 1 - bounce

var TWO_PI = 2 * Math.PI

var PRESETS = {
  open:   { duration: 0.5,  bounce: 0.15 },   // compact to card, compact to alert, re-hover
  resize: { duration: 0.4,  bounce: 0 },      // page change while open, alert to card
  close:  { duration: 0.32, bounce: 0 },      // card to compact, alert to compact
  snap:   { duration: 0.2,  bounce: 0 }       // crossfade, press-scale release
}

var SNAP_MS = Math.round(PRESETS.snap.duration * 1000)   // snap crossfade length in ms

var SETTLE_EPS = 0.25        // px: settled when within this of target and moving under this per frame
var FRAME_S = 1 / 120        // frame the velocity test is measured over
var NEAR_PX = 4              // within 4 px of target ...
var NEAR_V = 20              // ... and slower than 20 px/s: near-settled (content may reveal)
var REDUCED_S = 0.12         // reduce-motion ease length

function preset(name) {
  var d = PRESETS[name]
  if (!d) throw new Error("unknown motion preset: " + name)
  var w = TWO_PI / d.duration
  return {
    name: name, duration: d.duration, bounce: d.bounce,
    stiffness: w * w,
    damping: 2 * TWO_PI * (1 - d.bounce) / d.duration,   // 4 pi (1 - bounce) / duration
    ratio: 1 - d.bounce
  }
}

// Exact closed-form advance of a damped spring by dt seconds (no integration
// error, so a fixed 1/120 s frame and any other dt agree).
function step(state, dt, p) {
  var w0 = Math.sqrt(p.stiffness), z = p.ratio
  var e0 = state.x - state.target, v0 = state.v
  var e, v
  if (dt <= 0) return { x: state.x, v: state.v, target: state.target }
  if (z >= 1) {
    var b = v0 + w0 * e0, ex = Math.exp(-w0 * dt)
    e = (e0 + b * dt) * ex
    v = (b - w0 * (e0 + b * dt)) * ex
  } else {
    var wd = w0 * Math.sqrt(1 - z * z), a = z * w0
    var c = (v0 + a * e0) / wd
    var cs = Math.cos(wd * dt), sn = Math.sin(wd * dt), env = Math.exp(-a * dt)
    e = env * (e0 * cs + c * sn)
    v = env * (-a * (e0 * cs + c * sn) + (-e0 * wd * sn + c * wd * cs))
  }
  return { x: state.target + e, v: v, target: state.target }
}

// New target, same position and velocity (the interrupt rule).
function retarget(state, target) {
  return { x: state.x, v: state.v, target: target }
}

// Distance under 0.25 px AND the next frame (default 1/120 s) would move it under 0.25 px.
function settled(state, frame) {
  var f = frame || FRAME_S
  return Math.abs(state.x - state.target) < SETTLE_EPS && Math.abs(state.v) * f < SETTLE_EPS
}

function nearSettled(state) {
  return Math.abs(state.x - state.target) <= NEAR_PX && Math.abs(state.v) < NEAR_V
}

// Peak overshoot past the target for a move of `travel` px from rest.
function maxOvershoot(p, travel) {
  if (p.ratio >= 1) return 0
  return Math.abs(travel) * Math.exp(-Math.PI * p.ratio / Math.sqrt(1 - p.ratio * p.ratio))
}

// Reduce-motion path: every preset becomes a 120 ms ease-out; a duration scale
// of 0 (Style.duration() returning 0) is an instant set. No spring, no overshoot.
function reduced(from, to, elapsed, scale) {
  if (scale === 0 || elapsed >= REDUCED_S * scale) return to
  var t = elapsed / (REDUCED_S * scale)
  var k = 1 - Math.pow(1 - t, 3)
  return from + (to - from) * k
}

if (typeof module !== "undefined") {
  module.exports = {
    PRESETS: PRESETS, SNAP_MS: SNAP_MS, SETTLE_EPS: SETTLE_EPS, FRAME_S: FRAME_S, NEAR_PX: NEAR_PX, NEAR_V: NEAR_V, REDUCED_S: REDUCED_S,
    preset: preset, step: step, retarget: retarget, settled: settled, nearSettled: nearSettled,
    maxOvershoot: maxOvershoot, reduced: reduced
  }
}
