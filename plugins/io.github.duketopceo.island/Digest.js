// Island's Digest page (0.8.0 U7): states and schedule. The spend gate is
// bin/island-digest's alone (plan KTD9); nothing here decides spending.
// ES5, no Qt types; node tests load it.

var HOUR_MS = 3600000

// The schedule's interval in hours, or null for manual or an invalid value
// (below the 1 hour floor).
function scheduleHours(schedule, everyHours) {
  if (schedule !== "every_hours") return null
  var h = Number(everyHours)
  return isFinite(h) && h >= 1 ? h : null
}

// True when a scheduled digest is due: lastMs is the last run (0 = never).
function due(lastMs, schedule, everyHours, nowMs) {
  var h = scheduleHours(schedule, everyHours)
  if (h === null) return false
  return Number(nowMs) - Number(lastMs || 0) >= h * HOUR_MS
}

// The events that fall on nowMs's local day; one running over from yesterday
// counts, one starting tomorrow does not.
function today(events, nowMs) {
  if (!events || !events.length) return []
  var d = new Date(Number(nowMs))
  var from = new Date(d.getFullYear(), d.getMonth(), d.getDate()).getTime()
  var to = new Date(d.getFullYear(), d.getMonth(), d.getDate() + 1).getTime()
  var out = []
  for (var i = 0; i < events.length; i++) {
    var e = events[i]
    if (e && e.start < to && e.end > from) out.push(e)
  }
  return out
}

// The page state from the helper's last reply and whether a run is going.
var REASONS = { cap: "cap", key: "key", empty: "empty", failed: "failed" }
function state(reply, generating) {
  if (generating === true) return "generating"
  if (!reply) return "never"
  if (reply.ok === true) return "ready"
  return REASONS[reply.reason] || "failed"
}

// One line per state for the page (DESIGN.md Page: digest).
var MESSAGES = {
  never: "No digest yet",
  generating: "Making a digest...",
  empty: "Nothing to summarise",
  key: "OpenRouter key unavailable (omaseal locked or missing)",
  cap: "Daily spend cap reached",
  failed: "Digest failed; showing the previous one"
}
function message(st) { return MESSAGES[st] || "" }

// The digest options from the plugin's shell.json entry (`"digest": {...}`),
// validated; defaults for anything missing. cap is dollars per day (max 1).
var DEFAULT_MODEL = "google/gemini-2.5-flash-lite"
function config(shellJson, id) {
  var root = null
  try { root = typeof shellJson === "string" ? JSON.parse(shellJson) : shellJson } catch (e) { root = null }
  var list = root && root.plugins && root.plugins.length ? root.plugins : []
  var entry = null
  for (var i = 0; i < list.length; i++) if (list[i] && list[i].id === id) entry = list[i]
  var d = entry && entry.digest && typeof entry.digest === "object" ? entry.digest : {}
  var cap = Number(d.cap)
  var hours = Number(d.everyHours)
  var apps = []
  if (d.excludeApps && d.excludeApps.length) for (var j = 0; j < d.excludeApps.length; j++)
    if (typeof d.excludeApps[j] === "string" && d.excludeApps[j] !== "") apps.push(d.excludeApps[j])
  return {
    cap: isFinite(cap) && cap >= 0 ? Math.min(1, cap) : 0.05,
    model: typeof d.model === "string" && /^[A-Za-z0-9._:\/-]{1,120}$/.test(d.model) ? d.model : DEFAULT_MODEL,
    account: typeof d.account === "string" && /^[A-Za-z0-9._-]{1,64}$/.test(d.account) ? d.account : "island",
    schedule: d.schedule === "every_hours" ? "every_hours" : "manual",
    everyHours: isFinite(hours) ? Math.max(1, hours) : 6,
    excludeApps: apps
  }
}

if (typeof module !== "undefined") module.exports = { scheduleHours: scheduleHours, due: due, state: state, message: message, config: config, today: today, HOUR_MS: HOUR_MS }
