// Pure permission-request logic for the Island (KTD5). ES5, no Qt types.
//
// WIRE PROTOCOL (for the hook helper, U3). Island serves a Unix stream socket
// at $XDG_RUNTIME_DIR/island/permission.sock. One JSON object per line
// (UTF-8, "\n" terminated), one connection per request:
//
//   client -> {"type":"hello"}
//   island -> {"type":"hello","state":"ready"}    answer the prompt here
//          or {"type":"hello","state":"hidden"}   fall through to the terminal
//   client -> {"type":"request","id":"<8-64 chars of A-Za-z0-9_->","tool":"Bash",
//              "command":"rm -rf build/","cwd":"/work/island"}
//             Bash and WebFetch send "command"; the built-in file tools
//             (FILE_TOOLS) send "path". Any other tool, a tool sending the
//             other key, or text longer than SHOW_MAX is dropped: the card
//             must show everything an Allow approves. So is text holding a
//             control, bidi, line-separator or zero-width character (UNSAFE):
//             one line on the card could hide a second command.
//   island -> {"type":"reply","id":"<same id>","behavior":"allow"|"deny"}
//
// A request is queued only while the window is not hidden. Island never
// replies to a request it dropped (malformed, duplicate id, hidden, expired):
// it just closes the connection. The helper must treat EOF, a bad line, a wrong
// id or any behavior other than allow/deny as "no answer" and print nothing.
// Island expires a request after TTL_MS; the helper's own deadline is shorter.

var TTL_MS = 95000
var CAP = 300
var SHOW_MAX = 200
var COMMAND_TOOLS = ["Bash", "WebFetch"]
var FILE_TOOLS = ["Edit", "MultiEdit", "NotebookEdit", "Write", "Read"]
var ID = /^[A-Za-z0-9_-]{8,64}$/

// Characters the card cannot show truthfully: controls (a newline separates two
// commands), bidi marks and overrides, line separators, zero-width and blank-looking
// characters, tag characters (U+E0000 to U+E007F).
var UNSAFE = /[\u0000-\u001f\u007f-\u009f\u00ad\u034f\u061c\u115f\u1160\u180e\u200b-\u200f\u2028-\u202e\u2060-\u206f\u2800\u3164\ufeff\uffa0\ufff9-\ufffb]|\udb40[\udc00-\udc7f]/

function _json(text) {
  try { return JSON.parse(String(text === undefined || text === null ? "" : text)) } catch (e) { return null }
}
function _obj(o) { return !!o && typeof o === "object" && !Array.isArray(o) }

// Control characters (and bidi overrides, which can reorder text on screen)
// become spaces; runs of spaces collapse. Then the text is capped.
function clean(text) {
  var s = String(text === undefined || text === null ? "" : text)
  s = s.replace(/[\u0000-\u001f\u007f-\u009f‎‏‪-‮⁦-⁩]/g, " ")
  s = s.replace(/ {2,}/g, " ").replace(/^ | $/g, "")
  return s.length > CAP ? s.slice(0, CAP - 1) + "…" : s
}

function folderOf(cwd) {
  var parts = String(cwd === undefined || cwd === null ? "" : cwd).split("/")
  for (var i = parts.length - 1; i >= 0; i--) if (parts[i] !== "") return clean(parts[i])
  return ""
}

// A request object -> a queue entry (without conn and expiry), or null.
function normalize(o) {
  if (!_obj(o) || o.type !== "request") return null
  if (typeof o.id !== "string" || !ID.test(o.id)) return null
  if (typeof o.tool !== "string") return null
  var tool = clean(o.tool)
  if (tool === "") return null
  var key = COMMAND_TOOLS.indexOf(o.tool) >= 0 ? "command" : FILE_TOOLS.indexOf(o.tool) >= 0 ? "path" : ""
  if (key === "" || typeof o[key] !== "string") return null
  // Never elide or rewrite: what the card cannot show whole and as it is, is dropped
  // (the terminal asks instead).
  if (UNSAFE.test(o[key])) return null
  // The text itself, not clean(): collapsing spaces would show a different path.
  var summary = o[key]
  if (summary.trim() === "" || summary.length > SHOW_MAX) return null
  return { id: o.id, tool: tool, summary: summary, folder: folderOf(o.cwd) }
}

function initial() { return { queue: [] } }
function count(model) { return model.queue.length }
function head(model) { return model.queue.length > 0 ? model.queue[0] : null }

function _line(o) { return JSON.stringify(o) }

// One line from a connection. ctx: { conn, hidden, now }.
// Returns { model, reply, close }; reply is a JSON line without its newline
// ("" for none); close asks the source to drop the connection.
function handleLine(model, line, ctx) {
  var o = _json(line)
  if (_obj(o) && o.type === "hello")
    return { model: model, reply: _line({ type: "hello", state: ctx.hidden ? "hidden" : "ready" }), close: false }
  var e = ctx.hidden ? null : normalize(o)
  if (e) for (var i = 0; i < model.queue.length; i++) if (model.queue[i].id === e.id) e = null
  if (!e) return { model: model, reply: "", close: true }
  e.conn = ctx.conn
  e.expires = ctx.now + TTL_MS
  return { model: { queue: model.queue.concat([e]) }, reply: "", close: false }
}

// The owner's answer. Only the queue head can be answered, and only with
// allow or deny. Returns { model, ok, conn, line }.
function respond(model, id, behavior) {
  var h = head(model)
  var no = { model: model, ok: false, conn: "", line: "" }
  if (!h || h.id !== id || (behavior !== "allow" && behavior !== "deny")) return no
  return { model: { queue: model.queue.slice(1) }, ok: true, conn: h.conn,
           line: _line({ type: "reply", id: id, behavior: behavior }) }
}

// The peer went away: its request leaves the queue.
function dropConn(model, conn) {
  var q = model.queue.filter(function (e) { return e.conn !== conn })
  return q.length === model.queue.length ? model : { queue: q }
}

// Drops requests past their expiry. conns lists the connections to close.
function prune(model, now) {
  var keep = [], conns = []
  for (var i = 0; i < model.queue.length; i++) {
    var e = model.queue[i]
    if (e.expires <= now) conns.push(e.conn); else keep.push(e)
  }
  return conns.length === 0 ? { model: model, conns: [] } : { model: { queue: keep }, conns: conns }
}

// ---- the pill activity and the card's click guard (U4) ----

var PRIORITY = 95
// A click is ignored this long after the displayed request first renders or changes,
// so a click aimed at the previous request or at the page underneath cannot answer this one.
var GUARD_MS = 400

// The one "permission" activity for Activity.layout(): "Allow?" with a count above one.
// It never opens the card; the owner opens it with the normal hover.
function activity(model, glyph) {
  var n = count(model), h = head(model)
  return {
    id: "permission", active: n > 0, priority: PRIORITY,
    text: n > 1 ? "Allow? " + n : "Allow?",
    glyph: glyph === undefined ? "" : glyph,
    card: h ? "Claude wants to use " + h.tool + (n > 1 ? " (" + n + " waiting)" : "") : ""
  }
}

function position(model) { return model.queue.length > 0 ? "1 of " + model.queue.length : "" }

function guardInitial() { return { id: "", since: 0 } }
// The displayed request id at `now`; the guard restarts only when the id changes.
function guardSeen(g, id, now) { return g.id === id ? g : { id: id, since: now } }
// A click may answer `id` only if it is the displayed request and the guard window has passed.
function clickOk(g, id, now) { return id !== "" && g.id === id && now - g.since >= GUARD_MS }
// The request a press is aimed at, or "" when the press may not answer it.
function armPress(g, id, now) { return clickOk(g, id, now) ? id : "" }
// A release answers `id` only when the press was armed on that same request.
function releaseOk(armed, g, id, now) { return armed !== "" && armed === id && clickOk(g, id, now) }

if (typeof module !== "undefined") module.exports = {
  PRIORITY: PRIORITY, GUARD_MS: GUARD_MS, activity: activity, position: position,
  guardInitial: guardInitial, guardSeen: guardSeen, clickOk: clickOk, armPress: armPress, releaseOk: releaseOk,
  TTL_MS: TTL_MS, SHOW_MAX: SHOW_MAX, clean: clean, folderOf: folderOf, normalize: normalize, initial: initial, count: count, head: head,
  handleLine: handleLine, respond: respond, dropConn: dropConn, prune: prune
}
