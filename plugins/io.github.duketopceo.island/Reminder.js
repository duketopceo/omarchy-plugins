// Pure omarchy-reminder countdown logic for the Island. ES5, no Qt types; node
// tests load it with require().
//
// Input: `omarchy-reminder show --json`:
//   { count, active, tooltip, reminders: [{ unit, minutes, message, label,
//     remaining, remainingSeconds, at, atTime }] }
// `at` is the fire time in epoch SECONDS. The countdown is computed from `at`
// and `now`, never from `remainingSeconds`, which is stale between polls.
// Island only displays reminders; it never sets or clears one.

var PRIORITY = 60
var DEFAULT_LABEL = "Reminder"
// The activity outlives the fire time by this long, so it ends on its own
// even if the next poll is late.
var GRACE_MS = 1000
// The extra poll after the next `at` runs this long past it.
var POLL_AFTER_MS = 500

function _cp(n) {
  n -= 0x10000
  return String.fromCharCode(0xD800 + (n >> 10), 0xDC00 + (n & 0x3FF))
}
var GLYPHS = { bell: _cp(0xF009A) } // nf-md-bell

// The JSON as an object with a reminders array, or null.
function parse(text) {
  var d = null
  try { d = JSON.parse(String(text)) } catch (e) { return null }
  if (!d || typeof d !== "object" || !Array.isArray(d.reminders)) return null
  return d
}

// Pending reminders (finite `at` after now), earliest first.
function _pending(data, now) {
  var out = []
  var list = data && Array.isArray(data.reminders) ? data.reminders : []
  for (var i = 0; i < list.length; i++) {
    var r = list[i]
    if (r && typeof r === "object" && typeof r.at === "number" && isFinite(r.at) && r.at * 1000 > now) out.push(r)
  }
  out.sort(function (a, b) { return a.at - b.at })
  return out
}

// Ear text for a whole number of seconds left:
//   under 10 min: m:ss   (299 -> 4:59)
//   10 min to 1 h: Nm    (720 -> 12m, minutes rounded down)
//   1 h and up:   Nh Mm  (3660 -> 1h 1m; the minutes are dropped when 0)
function fmt(seconds) {
  var s = Math.max(0, Math.floor(seconds))
  if (s < 600) return Math.floor(s / 60) + ":" + (s % 60 < 10 ? "0" : "") + (s % 60)
  if (s < 3600) return Math.floor(s / 60) + "m"
  var h = Math.floor(s / 3600)
  var m = Math.floor((s % 3600) / 60)
  return m > 0 ? h + "h " + m + "m" : h + "h"
}

function _clock(at) {
  var d = new Date(at * 1000)
  return d.getHours() + ":" + (d.getMinutes() < 10 ? "0" : "") + d.getMinutes()
}

function _label(r) {
  var l = typeof r.label === "string" && r.label.trim() !== "" ? r.label.trim() : ""
  if (l === "" && typeof r.message === "string") l = r.message.trim()
  return l !== "" ? l : DEFAULT_LABEL
}

function activity(data, now) {
  var next = _pending(data, now)[0]
  if (!next) return { id: "reminder", priority: PRIORITY, active: false, text: "", glyph: "", card: "" }
  var at = typeof next.atTime === "string" && next.atTime !== "" ? next.atTime : _clock(next.at)
  return {
    id: "reminder", priority: PRIORITY, active: true,
    text: fmt(Math.ceil((next.at * 1000 - now) / 1000)),
    glyph: GLYPHS.bell,
    card: _label(next) + " · " + at,
    until: next.at * 1000 + GRACE_MS
  }
}

// Milliseconds until the extra poll just after the next fire time; 0 = none.
function nextPollMs(data, now) {
  var next = _pending(data, now)[0]
  return next ? Math.ceil(next.at * 1000 - now) + POLL_AFTER_MS : 0
}

if (typeof module !== "undefined") {
  module.exports = {
    PRIORITY: PRIORITY, GLYPHS: GLYPHS, parse: parse, fmt: fmt, activity: activity, nextPollMs: nextPollMs
  }
}
