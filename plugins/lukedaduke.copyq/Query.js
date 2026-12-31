// Pure filter-query logic for the clipboard picker.
// ES5, no Qt types: Overlay.qml imports it (`import "Query.js" as Query`) and
// node tests load it with require().
//
// The filter accepts plain text plus leading `<name>:<value>` operators:
//
//   tag:<name>    row carries the CopyQ item tag <name> (case-insensitive)
//   pinned:true   row is pinned (pinned:false for the inverse)
//   type:text     row type is text, image, or empty
//   hot:true      row lives in the hot vault
//
// A token that is not a recognised operator — a half-typed `tag:`, a bad value
// like `pinned:maybe`, an unknown name like `nonsense:thing` — stays free text,
// so a row the user is looking at does not vanish mid-keystroke.
//
// parse(raw) -> { ok, text, tags, pinned, type, hot, operators }
// matches(entry, query) -> bool
// tagsOf(entry) -> [lowercased tag]
// tagsText(entry) -> "#review #work" (display only)

var TRUTHY = { "true": 1, "1": 1, "yes": 1, "on": 1 }
var FALSY = { "false": 1, "0": 1, "no": 1, "off": 1 }
var TYPES = { "text": 1, "image": 1, "empty": 1 }
var OPERATOR = /^(tag|pinned|type|hot):(\S+)$/i

function has(table, key) {
  return Object.prototype.hasOwnProperty.call(table, key)
}

function parse(raw) {
  var q = { ok: true, text: "", tags: [], pinned: null, type: null, hot: null, operators: 0 }
  var source = raw === undefined || raw === null ? "" : String(raw)
  var tokens = source.split(/\s+/)
  var free = []
  for (var i = 0; i < tokens.length; i++) {
    var token = tokens[i]
    if (token === "") continue
    var m = OPERATOR.exec(token)
    if (m === null) { free.push(token); continue }

    var name = m[1].toLowerCase()
    var value = m[2]
    if (name === "tag") {
      var tag = value.toLowerCase()
      if (tag === "") { free.push(token); continue }
      if (q.tags.indexOf(tag) === -1) q.tags.push(tag)
      q.operators++
    } else if (name === "pinned" || name === "hot") {
      var word = value.toLowerCase()
      var flag
      if (has(TRUTHY, word)) flag = true
      else if (has(FALSY, word)) flag = false
      else { free.push(token); continue }
      if (name === "pinned") q.pinned = flag
      else q.hot = flag
      q.operators++
    } else {
      var kind = value.toLowerCase()
      if (!has(TYPES, kind)) { free.push(token); continue }
      q.type = kind
      q.operators++
    }
  }
  q.text = free.join(" ")
  return q
}

function tagsOf(entry) {
  var raw = entry && entry.tags
  var out = []
  if (!raw || !raw.length) return out
  for (var i = 0; i < raw.length; i++) out.push(String(raw[i]).toLowerCase())
  return out
}

function tagsText(entry) {
  var tags = tagsOf(entry)
  var out = []
  for (var i = 0; i < tags.length; i++) out.push("#" + tags[i])
  return out.join(" ")
}

function isHot(entry) {
  return !!(entry && (entry.hot || entry.hotId))
}

function rowType(entry) {
  var base = String((entry && entry.type) || "text")
  if (base === "image") return "image"
  var text = entry && entry.text !== undefined && entry.text !== null ? String(entry.text) : ""
  var preview = entry && entry.preview ? String(entry.preview) : ""
  if (text === "" && preview === "") return "empty"
  return base
}

function isEmpty(q) {
  if (!q) return true
  return !q.text && (!q.tags || q.tags.length === 0) &&
    (q.pinned === null || q.pinned === undefined) &&
    (q.type === null || q.type === undefined) &&
    (q.hot === null || q.hot === undefined)
}

function matches(entry, query) {
  if (!entry) return false
  if (isEmpty(query)) return true
  var i
  if (query.tags && query.tags.length > 0) {
    var have = tagsOf(entry)
    for (i = 0; i < query.tags.length; i++) {
      if (have.indexOf(query.tags[i]) === -1) return false
    }
  }
  if (query.pinned !== null && query.pinned !== undefined && !!entry.pinned !== query.pinned) return false
  if (query.hot !== null && query.hot !== undefined && isHot(entry) !== query.hot) return false
  if (query.type !== null && query.type !== undefined && rowType(entry) !== query.type) return false
  if (!query.text) return true

  var q = String(query.text).toLowerCase()
  // Full clip text is searchable, not just the 160-char preview.
  var hay = String(entry.text || entry.preview || entry.type || "").toLowerCase()
  if (hay.indexOf(q) !== -1) return true
  hay = String(entry.preview || "").toLowerCase()
  if (entry.pinned) hay = "pin " + hay
  if (isHot(entry)) hay = "hot key api " + hay
  return hay.indexOf(q) !== -1
}

if (typeof module !== "undefined") {
  module.exports = {
    parse: parse,
    matches: matches,
    tagsOf: tagsOf,
    tagsText: tagsText,
    rowType: rowType
  }
}
