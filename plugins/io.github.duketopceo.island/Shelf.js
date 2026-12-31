// Pure file-shelf logic for the Island (KTD12). ES5, no Qt types.
//
// The shelf holds references to files dropped on the pill: absolute paths,
// nothing copied, in memory only. It keeps at most 30, drops each an hour
// after it was last dropped, and never holds a duplicate path. Every function
// takes `now` (ms epoch) and returns a new model.
//
// Model: { items: [{ path, at }] }, oldest first.

var MAX_ITEMS = 30
var TTL_MS = 3600 * 1000
var PRIORITY = 10

// nf-md-folder (U+F024B), plane 15, built as a surrogate pair.
var GLYPH = String.fromCharCode(0xDB80, 0xDE4B)

function initial() { return { items: [] } }

// A dropped file:// URI -> its absolute path, or "" when it is not a local
// file. Accepts file:///p and file://localhost/p; any other host, any other
// scheme, a relative path and bad percent-encoding are rejected.
function parseUri(uri) {
  var s = String(uri === null || uri === undefined ? "" : uri).trim()
  var m = /^file:\/\/([^\/]*)(\/.*)$/i.exec(s)
  if (!m) return ""
  if (m[1] !== "" && m[1].toLowerCase() !== "localhost") return ""
  var p
  try { p = decodeURIComponent(m[2]) } catch (e) { return "" }
  if (p.indexOf("\u0000") >= 0) return ""
  while (p.length > 1 && p.charAt(p.length - 1) === "/") p = p.slice(0, -1)
  return p
}

function _name(path) {
  var i = path.lastIndexOf("/")
  return i < 0 ? path : path.slice(i + 1)
}

function _dir(path) {
  var i = path.lastIndexOf("/")
  return i <= 0 ? "/" : path.slice(0, i)
}

function prune(model, now) {
  var keep = []
  for (var i = 0; i < model.items.length; i++)
    if (now - model.items[i].at < TTL_MS) keep.push(model.items[i])
  return keep.length === model.items.length ? model : { items: keep }
}

// Adds every file URI in `uris`. A path already on the shelf moves to the
// newest slot with a fresh hour. -> { model, accepted, rejected }.
function add(model, uris, now) {
  var items = prune(model, now).items.slice()
  var accepted = 0
  var rejected = 0
  var list = Array.isArray(uris) ? uris : []
  for (var i = 0; i < list.length; i++) {
    var p = parseUri(list[i])
    if (p === "") { rejected++; continue }
    accepted++
    for (var j = 0; j < items.length; j++) {
      if (items[j].path === p) { items.splice(j, 1); break }
    }
    items.push({ path: p, at: now })
    if (items.length > MAX_ITEMS) items.shift()
  }
  return { model: { items: items }, accepted: accepted, rejected: rejected }
}

function remove(model, path) {
  var keep = []
  for (var i = 0; i < model.items.length; i++)
    if (model.items[i].path !== path) keep.push(model.items[i])
  return keep.length === model.items.length ? model : { items: keep }
}

// Live items, newest first, as { path, name, dir }.
function rows(model, now) {
  var items = prune(model, now).items
  var out = []
  for (var i = items.length - 1; i >= 0; i--)
    out.push({ path: items[i].path, name: _name(items[i].path), dir: _dir(items[i].path) })
  return out
}

// Ms until the next item expires, or 0 when the shelf is empty.
function nextExpiryMs(model, now) {
  var best = 0
  for (var i = 0; i < model.items.length; i++) {
    var left = Math.max(1, model.items[i].at + TTL_MS - now)
    if (best === 0 || left < best) best = left
  }
  return best
}

function live(model) { return model.items.length > 0 }

// The card-only "N on shelf" activity; null while the shelf is empty. It
// never takes a pill slot (Activity.js).
function activity(model) {
  var n = model.items.length
  if (n < 1) return null
  return { id: "shelf", active: true, cardOnly: true, priority: PRIORITY,
           text: n + " on shelf", glyph: GLYPH,
           card: n + (n === 1 ? " file" : " files") + " on the shelf" }
}

if (typeof module !== "undefined") module.exports = {
  MAX_ITEMS: MAX_ITEMS, TTL_MS: TTL_MS, GLYPH: GLYPH, initial: initial, parseUri: parseUri,
  prune: prune, add: add, remove: remove, rows: rows, nextExpiryMs: nextExpiryMs,
  live: live, activity: activity
}
