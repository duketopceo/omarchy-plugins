// External live activities for the Island (KTD10, KTD11). ES5, no Qt types;
// node tests load it with require().
//
// A script posts an entry with bin/island-live; the helper writes a small JSON
// file to tmpfs and `island-live list` prints the valid ones. This module
// re-checks every entry (a file can also be written by hand), clamps text,
// maps priority and glyph names and sets an expiry, so a script can show
// information but cannot rank above Island's own attention activities, pick an
// arbitrary glyph or trigger an action. Only the fields below are read; an
// `open`, argv or URL field is never looked at.

var PRIORITY = { critical: 45, live: 40, timed: 30, info: 20 }
var DEFAULT_PRIORITY = "info"
var DEFAULT_GLYPH = "bolt"
var DEFAULT_TTL = 300
var MAX_TTL = 3600
var MAX_ENTRIES = 8
var MAX_TEXT = 40
var MAX_CARD = 120
var ID_RE = /^[a-z0-9._-]{1,40}$/

function _clean(v, max) {
  if (typeof v !== "string") return ""
  var s = v.replace(/[\u0000-\u001f\u007f-\u009f]+/g, " ").replace(/\s+/g, " ").replace(/^ | $/g, "")
  return s.length > max ? s.slice(0, max - 1) + "…" : s
}

function _ttl(v) {
  var n = typeof v === "number" ? v : NaN
  if (!isFinite(n) || n <= 0) return DEFAULT_TTL
  return Math.min(MAX_TTL, Math.floor(n))
}

// `glyphs` is Glyphs.GLYPHS: the allowlist. -> activity objects for Activity.js.
// `now` is in ms; an entry's `updated` is in seconds.
function activities(entries, now, glyphs) {
  var out = []
  if (!Array.isArray(entries)) return out
  var valid = []
  for (var i = 0; i < entries.length; i++) {
    var e = entries[i]
    if (e === null || typeof e !== "object" || Array.isArray(e)) continue
    if (typeof e.id !== "string" || !ID_RE.test(e.id)) continue
    var text = _clean(e.text, MAX_TEXT)
    if (text === "") continue
    var updated = typeof e.updated === "number" && isFinite(e.updated) ? e.updated * 1000 : NaN
    if (!isFinite(updated)) continue
    var until = updated + _ttl(e.ttl) * 1000
    if (!(now < until) || updated > now + 60000) continue
    valid.push({ e: e, text: text, updated: updated, until: until })
  }
  // The newest entries survive the cap.
  valid.sort(function (x, y) { return y.updated - x.updated })
  valid = valid.slice(0, MAX_ENTRIES)
  for (var j = 0; j < valid.length; j++) {
    var v = valid[j], src = v.e
    var pname = typeof src.priority === "string" && PRIORITY.hasOwnProperty(src.priority) ? src.priority : DEFAULT_PRIORITY
    var gname = typeof src.glyph === "string" && glyphs && Object.prototype.hasOwnProperty.call(glyphs, src.glyph) ? src.glyph : DEFAULT_GLYPH
    var card = _clean(src.card, MAX_CARD) || v.text
    var a = { id: "ext:" + src.id, active: true, priority: PRIORITY[pname], text: v.text,
              glyph: glyphs ? glyphs[gname] : "", card: card, until: v.until }
    if (typeof src.progress === "number" && src.progress >= 0 && src.progress <= 1) {
      a.progress = src.progress
      a.card = card + " · " + Math.round(src.progress * 100) + "%"
    }
    out.push(a)
  }
  return out
}

if (typeof module !== "undefined") module.exports = { activities: activities, PRIORITY: PRIORITY }
