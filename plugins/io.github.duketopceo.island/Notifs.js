// Pure notification-inbox logic for the Island (KTD9). ES5, no Qt types.
//
// The inbox exists only while the owner has switched Omarchy's notification
// service off AND turned the Island inbox on (ownership()); the Island never
// changes either switch itself. This module normalizes what a sender said into
// plain text, dedupes, keeps the newest 100, holds non-urgent notifications
// while focus is on and releases them as one digest per app when it ends.
//
// Model: { items: [entry], held: [entry], quiet, focus }.
//   items  newest first, at most 100; held oldest first, at most 100.
//   quiet  the owner's manual focus switch (persisted).
//   focus  the effective focus: quiet or an automatic condition (recording,
//          fullscreen). Recomputed by setFocus(); never persisted.
// Entry: { id, appName, title, body, urgency: "low"|"normal"|"critical", at,
//          read, hasDefault, count?, digest? }.
// Every function returns a new model and never mutates its argument.

var MAX_ITEMS = 100
var MAX_APP = 80
var MAX_TITLE = 200
var MAX_BODY = 600
var BANNER_TEXT = 40
var PRIORITY = 85
var DIGEST_TITLES = 3
var SET_COMMAND = "omarchy plugin disable omarchy.notifications"
var UNSET_COMMAND = "omarchy plugin enable omarchy.notifications"

// nf-md-bell (U+F009A), plane 15, built as a surrogate pair.
var GLYPH = String.fromCharCode(0xDB80, 0xDC9A)

function initial() { return { items: [], held: [], quiet: false, focus: false } }

// The four ownership states (High-Level Technical Design). `inboxOn` is the
// Island setting; `omarchyDisabled` is whether shell.json disables
// omarchy.notifications. Only "island" opens the gate (no server otherwise).
function ownership(inboxOn, omarchyDisabled) {
  var on = inboxOn === true
  var off = omarchyDisabled === true
  if (on && off) return { state: "island", gateOpen: true, warning: false, command: UNSET_COMMAND,
    text: "The Island owns notifications. To give them back to Omarchy, run:" }
  if (on) return { state: "waiting", gateOpen: false, warning: false, command: SET_COMMAND,
    text: "Waiting for Omarchy to let go of notifications. Run:" }
  if (off) return { state: "nobody", gateOpen: false, warning: true, command: UNSET_COMMAND,
    text: "Nobody shows notifications: Omarchy's service is off and the Inbox is off. Run:" }
  return { state: "omarchy", gateOpen: false, warning: false, command: "",
    text: "Omarchy shows notifications. Turn the Inbox on to let the Island take over." }
}

// ---- text ----

var ENTITIES = { amp: "&", lt: "<", gt: ">", quot: "\"", apos: "'", nbsp: " " }
var TAG = /<\/?[A-Za-z][^<>]*>/g

function _decodeOnce(text) {
  return text
    .replace(/&#(\d{1,7});/g, function (w, n) {
      var c = parseInt(n, 10)
      return c > 0 && c < 0x110000 ? String.fromCodePoint(c) : w
    })
    .replace(/&#x([0-9a-f]{1,6});/gi, function (w, n) {
      var c = parseInt(n, 16)
      return c > 0 && c < 0x110000 ? String.fromCodePoint(c) : w
    })
    .replace(/&([a-z]+);/gi, function (w, name) {
      var key = String(name).toLowerCase()
      return Object.prototype.hasOwnProperty.call(ENTITIES, key) ? ENTITIES[key] : w
    })
}

// Notification text is untrusted: markup is removed, entities decoded, control
// characters and runs of space collapsed, and the result bounded. The UI draws
// it as plain text only.
function plain(value, max) {
  var s = String(value === null || value === undefined ? "" : value).slice(0, max * 8)
  s = s.replace(/<\s*br\s*\/?\s*>/gi, " ").replace(/<(script|style)[^>]*>[\s\S]*?<\/\1\s*>/gi, " ")
  s = s.replace(TAG, "")
  for (var i = 0; i < 3; i++) {
    var once = _decodeOnce(s)
    if (once === s) break
    s = once
  }
  s = s.replace(TAG, "").replace(/[\u0000-\u001f\u007f-\u009f]+/g, " ").replace(/\s+/g, " ").trim()
  return s.length > max ? s.slice(0, max) : s
}

function _urgency(u) {
  if (u === 2 || u === "critical" || u === "high") return "critical"
  if (u === 0 || u === "low") return "low"
  return "normal"
}

// A sender's payload -> an entry, or null when it is not an object.
// payload: { id, replacesId, appName, summary, body, urgency, hasDefault }.
function normalize(p, now) {
  if (p === null || typeof p !== "object" || Array.isArray(p)) return null
  var id = p.id === undefined || p.id === null || p.id === 0 || p.id === "" ? "" : String(p.id).slice(0, 64)
  var rep = p.replacesId === undefined || p.replacesId === null || p.replacesId === 0 || p.replacesId === "" ? "" : String(p.replacesId).slice(0, 64)
  return {
    id: id,
    replacesId: rep,
    appName: plain(p.appName, MAX_APP) || "Notification",
    title: plain(p.summary, MAX_TITLE),
    body: plain(p.body, MAX_BODY),
    urgency: _urgency(p.urgency),
    at: now,
    read: false,
    hasDefault: p.hasDefault === true
  }
}

// ---- list helpers ----

function _copy(model) {
  return { items: model.items.slice(), held: model.held.slice(), quiet: model.quiet === true, focus: model.focus === true }
}

function _indexOf(list, id) {
  if (id === "") return -1
  for (var i = 0; i < list.length; i++) if (list[i].id === id) return i
  return -1
}

// Puts `entry` into `list` (newest first when `front`): an entry with the same
// id, or the one it replaces, is updated in place; otherwise it is added.
function _put(list, entry, front) {
  var at = _indexOf(list, entry.id)
  var rep = _indexOf(list, entry.replacesId)
  if (at < 0) at = rep
  else if (rep >= 0 && rep !== at) {
    list.splice(rep, 1)
    at = _indexOf(list, entry.id)
  }
  var clean = { id: entry.id, appName: entry.appName, title: entry.title, body: entry.body, urgency: entry.urgency,
                at: entry.at, read: false, hasDefault: entry.hasDefault === true }
  if (at >= 0) list[at] = clean
  else if (front) list.unshift(clean)
  else list.push(clean)
}

function _trim(model) {
  if (model.items.length > MAX_ITEMS) model.items = model.items.slice(0, MAX_ITEMS)
  if (model.held.length > MAX_ITEMS) model.held = model.held.slice(model.held.length - MAX_ITEMS)
  return model
}

var _seq = 0
function _fresh(entry) {
  if (entry.id === "") { _seq += 1; entry.id = "n" + entry.at + "." + _seq }
  return entry
}

// A notification arrives. Normal and low urgency are held while focus is on;
// critical always passes. -> { model, entry, held }; entry is null for junk.
function receive(model, payload, now) {
  var e = normalize(payload, now)
  if (!e) return { model: model, entry: null, held: false }
  _fresh(e)
  var m = _copy(model)
  var hold = m.focus === true && e.urgency !== "critical"
  if (hold) {
    _put(m.held, e, false)
    // A held id that also sits in the inbox is the same notification: updated there too.
    var at = _indexOf(m.items, e.id)
    if (at >= 0) m.items.splice(at, 1)
  } else {
    _put(m.items, e, true)
    var h = _indexOf(m.held, e.id)
    if (h >= 0) m.held.splice(h, 1)
  }
  return { model: _trim(m), entry: e, held: hold }
}

// ---- focus ----

function _digests(held, now) {
  var order = []
  // No prototype: an app may call itself "constructor".
  var by = Object.create(null)
  for (var i = 0; i < held.length; i++) {
    var a = held[i].appName
    if (!by[a]) { by[a] = []; order.push(a) }
    by[a].push(held[i])
  }
  var out = []
  for (var j = 0; j < order.length; j++) {
    var list = by[order[j]]
    var titles = []
    for (var k = 0; k < list.length && titles.length < DIGEST_TITLES; k++) if (list[k].title !== "") titles.push(list[k].title)
    out.push({ id: "digest:" + now + ":" + j, appName: order[j],
               title: list.length === 1 ? order[j] : order[j] + " · " + list.length + " notifications",
               body: titles.join(", "), urgency: "normal", at: now, read: false, hasDefault: false,
               count: list.length, digest: true })
  }
  return out
}

// Sets the manual switch and the automatic condition. Focus is on when either
// is. Whenever focus is off, what was held is released as one digest per app
// (counts, app names and titles only; nothing leaves the machine). That covers
// focus ending and held entries restored after a restart with focus already off.
function setFocus(model, quiet, auto, now) {
  var m = _copy(model)
  m.quiet = quiet === true
  m.focus = m.quiet || auto === true
  if (!m.focus && m.held.length > 0) {
    var d = _digests(m.held, now)
    for (var i = d.length - 1; i >= 0; i--) m.items.unshift(d[i])
    m.held = []
  }
  return _trim(m)
}

function heldCount(model) { return model.held.length }

// ---- inbox state ----

function unreadCount(model) {
  var n = 0
  for (var i = 0; i < model.items.length; i++) if (model.items[i].read !== true) n++
  return n
}

function live(model) { return unreadCount(model) > 0 }

function markRead(model) {
  if (unreadCount(model) === 0) return model
  var m = _copy(model)
  m.items = m.items.map(function (e) {
    var c = {}
    for (var k in e) c[k] = e[k]
    c.read = true
    return c
  })
  return m
}

function dismiss(model, id) {
  var at = _indexOf(model.items, String(id))
  if (at < 0) return model
  var m = _copy(model)
  m.items.splice(at, 1)
  return m
}

function clearAll(model) {
  if (model.items.length === 0 && model.held.length === 0) return model
  var m = _copy(model)
  m.items = []
  m.held = []
  return m
}

// An entry whose sender can no longer be answered loses its default action.
function noAction(model, id) {
  var at = _indexOf(model.items, String(id))
  if (at < 0 || model.items[at].hasDefault !== true) return model
  var m = _copy(model)
  var c = {}
  for (var k in m.items[at]) c[k] = m.items[at][k]
  c.hasDefault = false
  m.items[at] = c
  return m
}

// ---- banner ----

// The pill activity for a just-arrived notification: priority 85, ending
// `durationMs` after `now` (the caller passes Alert.js's duration).
function banner(entry, now, durationMs) {
  if (!entry) return null
  var text = entry.title || entry.appName
  return { id: "notification", active: true, priority: PRIORITY,
           text: text.length > BANNER_TEXT ? text.slice(0, BANNER_TEXT) : text,
           glyph: GLYPH, card: entry.appName + (entry.title ? ": " + entry.title : ""),
           until: now + durationMs }
}

// ---- stored form (~/.local/state/omarchy/island/inbox.json) ----

function serialize(model) {
  return JSON.stringify({ v: 1, quiet: model.quiet === true, items: model.items.slice(0, MAX_ITEMS),
                          held: model.held.slice(-MAX_ITEMS) })
}

// How long to wait before retrying a save after `fails` failures in a row; 0 = stop.
var SAVE_RETRY_MS = [1000, 5000, 30000]
function saveRetryMs(fails) { return fails >= 1 && fails <= SAVE_RETRY_MS.length ? SAVE_RETRY_MS[fails - 1] : 0 }

// `id`, or `id` with the first free "~N" suffix when it is taken; marks it used.
// Entry 5 of an earlier run and entry 5 of the last run both restore as "r:5".
function _unique(id, used) {
  var out = id
  for (var n = 2; used[out] === true; n++) out = id.slice(0, 56) + "~" + n
  used[out] = true
  return out
}

function _entry(e) {
  if (e === null || typeof e !== "object" || typeof e.id !== "string" || e.id === "") return null
  // Stored ids get an "r:" prefix (once): a restarted server numbers notifications from 1 again,
  // and a new id 5 must not overwrite yesterday's stored entry 5. Live ids are uints, never "r:".
  var id = e.id.indexOf("r:") === 0 ? e.id.slice(0, 64) : ("r:" + e.id).slice(0, 64)
  var out = { id: id, appName: plain(e.appName, MAX_APP) || "Notification",
              title: plain(e.title, MAX_TITLE), body: plain(e.body, MAX_BODY), urgency: _urgency(e.urgency),
              at: typeof e.at === "number" && isFinite(e.at) ? e.at : 0, read: e.read === true,
              // A reloaded entry has no live sender, so it has no action to run.
              hasDefault: false }
  if (e.digest === true) { out.digest = true; out.count = Math.max(1, Math.floor(Number(e.count) || 1)) }
  return out
}

// Whether stored text can be read as an inbox. An empty file holds no history.
function readable(text) {
  if (String(text).trim() === "") return true
  try { var o = JSON.parse(String(text)); return o !== null && typeof o === "object" && !Array.isArray(o) } catch (err) { return false }
}

function parse(text) {
  var o
  try { o = JSON.parse(String(text === undefined || text === null ? "" : text)) } catch (err) { return initial() }
  if (o === null || typeof o !== "object" || Array.isArray(o)) return initial()
  var m = initial()
  var used = Object.create(null)
  var items = Array.isArray(o.items) ? o.items : []
  var held = Array.isArray(o.held) ? o.held : []
  for (var i = 0; i < items.length && m.items.length < MAX_ITEMS; i++) {
    var a = _entry(items[i])
    if (a) { a.id = _unique(a.id, used); m.items.push(a) }
  }
  for (var j = Math.max(0, held.length - MAX_ITEMS); j < held.length; j++) {
    var b = _entry(held[j])
    if (b) { b.id = _unique(b.id, used); m.held.push(b) }
  }
  m.quiet = o.quiet === true
  return m
}

if (typeof module !== "undefined") module.exports = {
  MAX_ITEMS: MAX_ITEMS, PRIORITY: PRIORITY, GLYPH: GLYPH, SET_COMMAND: SET_COMMAND, UNSET_COMMAND: UNSET_COMMAND,
  initial: initial, ownership: ownership, plain: plain, normalize: normalize, receive: receive, setFocus: setFocus,
  heldCount: heldCount, unreadCount: unreadCount, live: live, markRead: markRead, dismiss: dismiss, clearAll: clearAll,
  noAction: noAction, banner: banner, saveRetryMs: saveRetryMs, serialize: serialize, readable: readable, parse: parse
}
