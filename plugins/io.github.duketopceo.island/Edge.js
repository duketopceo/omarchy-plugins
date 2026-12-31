// Edge light state (KTD10, DESIGN.md "Edge light"). Pure transition, ES5, no Qt types.
//
// step(input) -> { mode: "off" | "breathe" | "fill" | "sweep", progress, alertId }
//   input = { top, working, alertId, prevAlertId, enabled }
//     top          the top activity ({ id, progress? }) or null; progress is 0..1
//     working      count of working agents (breathe; not a pill activity)
//     alertId      the current alert's id (0 or missing: none)
//     prevAlertId  the alert id returned by the previous step (the id to remember)
//     enabled      the `edgeLight` setting
// Precedence: a new alert sweeps once, then progress fills, then working agents breathe.
// The returned alertId is always remembered, even while disabled, so turning the light
// on later never sweeps an old alert. The same id again is never a sweep.

var GLASS_ALPHA = 0.78    // KTD9: floor that keeps text readable over a bright wallpaper

function _id(v) { return typeof v === "number" && isFinite(v) && v > 0 ? v : 0 }

function step(input) {
  var inp = input || {}
  var prev = _id(inp.prevAlertId)
  var cur = _id(inp.alertId)
  var remember = cur > 0 ? cur : prev
  var out = { mode: "off", progress: 0, alertId: remember }
  if (inp.enabled !== true) return out
  if (cur > 0 && cur !== prev) { out.mode = "sweep"; return out }
  var p = inp.top ? inp.top.progress : undefined
  if (typeof p === "number" && p >= 0 && p <= 1) { out.mode = "fill"; out.progress = p; return out }
  if (typeof inp.working === "number" && inp.working > 0) out.mode = "breathe"
  return out
}

// Elapsed share (0..1) of a running or paused Timer.js model at `now` (ms epoch), else null.
function timerProgress(model, now) {
  if (!model || (model.state !== "running" && model.state !== "paused")) return null
  if (!(model.totalMs > 0)) return null
  var remaining = model.state === "running" ? model.endsAt - now : model.remainingMs
  return Math.min(1, Math.max(0, 1 - remaining / model.totalMs))
}

// Surface alpha for the body fill. Background blur lowers it on every screen
// (0.8.0 U6: the card drops from the bar, not over the camera); only a body
// fused to the camera cutout stays opaque so it merges with the notch (KTD9).
function surfaceAlpha(glass, fusedToCutout) {
  return glass === true && !fusedToCutout ? GLASS_ALPHA : 1
}

if (typeof module !== "undefined") module.exports = { step: step, timerProgress: timerProgress, surfaceAlpha: surfaceAlpha, GLASS_ALPHA: GLASS_ALPHA }
