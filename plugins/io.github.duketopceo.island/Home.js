// Live-first Home composition (KTD6). Pure function, ES5, no Qt types.
//
// compose(input) -> { hero, tiles, rows, quick, idle }
//   input = {
//     layout:  Activity.layout(list, [], false, now): plain priority, no held slots
//     unread:  unread notifications (0 when the Island does not own them)
//     agents:  { needs, working, done, idle, text } (Agents.countsText wording)
//     agenda:  Calendar.agenda() items { title, time, live, url }
//     glance:  Status.glance() rows
//     dayflow: the Dayflow page is enabled
//   }
// Every item is { kind, id, title, detail, glyph, action, ... }; action is the
// page id it opens ("agents", "inbox", "music", "dayflow") or "" for none.
// Home never approves or dismisses anything inline.
//
// Hero: the top of the layout; else the unread summary; else the idle summary.
// Tiles (at most MAX_TILES, only sources with content): items that need the
// owner and are not the hero first, then unread, media, agenda, glance.
// Rows: the other live activities, for the page's committed row count.

var MAX_TILES = 3
var QUICK = ["dnd", "mic", "timer"]

var LABELS = { agents: "Agents", inbox: "Inbox", music: "Music", dayflow: "Dayflow" }

// The page name for an item's action, for hints and the hero's "open" caption.
function openLabel(action) { return LABELS[action] || "" }

function _num(n) { return typeof n === "number" && n > 0 ? n : 0 }

function _actionFor(id, dayflow) {
  if (id === "agent-attention") return "agents"
  if (id === "media") return "music"
  if (id === "calendar") return dayflow === true ? "dayflow" : ""
  return ""
}

function _kindFor(id) {
  if (id === "agent-attention") return "agents"
  if (id === "media") return "media"
  if (id === "calendar") return "agenda"
  return "activity"
}

function _item(a, agents, dayflow) {
  var id = String(a.id)
  var kind = _kindFor(id)
  return {
    kind: kind, id: id, glyph: a.glyph || "", title: a.card || a.text || "",
    detail: kind === "agents" ? String(agents && agents.text ? agents.text : "") : String(a.subtitle || ""),
    action: _actionFor(id, dayflow), activity: a
  }
}

function _live(layout) {
  var out = []
  if (!layout) return out
  if (layout.top) out.push(layout.top)
  var rows = Array.isArray(layout.rows) ? layout.rows : []
  for (var i = 0; i < rows.length; i++) if (rows[i]) out.push(rows[i])
  return out
}

function compose(input) {
  var inp = input || {}
  var dayflow = inp.dayflow === true
  var unread = _num(inp.unread)
  var agents = inp.agents || null
  var agenda = Array.isArray(inp.agenda) ? inp.agenda : []
  var glance = Array.isArray(inp.glance) ? inp.glance : []
  var live = _live(inp.layout)

  var hero
  var heroId = ""
  var idle = false
  if (live.length > 0) {
    hero = _item(live[0], agents, dayflow)
    heroId = hero.id
  } else if (unread > 0) {
    hero = { kind: "unread", id: "unread", glyph: "", title: unread + " unread", detail: "", action: "inbox", count: unread }
    heroId = "unread"
  } else {
    idle = true
    hero = {
      kind: "idle", id: "idle", glyph: "", title: "", detail: "",
      action: agenda.length > 0 && dayflow ? "dayflow" : "",
      next: agenda.length > 0 ? agenda[0] : null, glance: glance,
      agents: agents && agents.text ? String(agents.text) : "", unread: unread
    }
  }

  var tiles = []
  var tiled = {}
  function add(t) {
    if (tiles.length >= MAX_TILES) return
    tiles.push(t)
    if (t.activity) tiled[t.id] = true
  }
  if (!idle) {
    // Needs the owner, not the hero: first.
    for (var i = 0; i < live.length; i++) {
      var a = live[i]
      if (String(a.id) === heroId) continue
      if (a.id === "agent-attention") add(_item(a, agents, dayflow))
      else if (a.id === "permission") add({ kind: "permission", id: "permission", glyph: a.glyph || "", title: a.card || a.text || "", detail: "", action: "", activity: a })
    }
    if (unread > 0 && heroId !== "unread") {
      add({ kind: "unread", id: "unread", glyph: "", title: "Inbox", detail: unread + " unread", action: "inbox", count: unread })
    }
    for (var m = 0; m < live.length; m++) {
      if (live[m].id === "media" && heroId !== "media") add(_item(live[m], agents, dayflow))
    }
    if (agenda.length > 0 && heroId !== "calendar") {
      add({ kind: "agenda", id: "agenda", glyph: "", title: "Up next", detail: "", action: dayflow ? "dayflow" : "", items: agenda })
    }
    if (glance.length > 0) add({ kind: "glance", id: "glance", glyph: "", title: "Glance", detail: "", action: "", rows: glance })
  }

  var rows = []
  for (var r = 0; r < live.length; r++) {
    var id = String(live[r].id)
    if (id === heroId || tiled[id]) continue
    if (id === "calendar" && agenda.length > 0 && tiles.some(function (t) { return t.kind === "agenda" })) continue
    rows.push(_item(live[r], agents, dayflow))
  }

  return { hero: hero, tiles: tiles, rows: rows, quick: QUICK.slice(), idle: idle }
}

if (typeof module !== "undefined") module.exports = { compose: compose, openLabel: openLabel, MAX_TILES: MAX_TILES, QUICK: QUICK }
