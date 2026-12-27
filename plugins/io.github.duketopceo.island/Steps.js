// Claude step lines for the Agents page (KTD7). ES5, no Qt types; node tests
// load it with require().
//
// bin/island-claude-hook already stores only a redacted verb and target per
// step, but a step file is a plain file a same-user process could write, so
// display never trusts it: clean() re-applies the same redaction. The program
// name rule mirrors program_of() in bin/island-claude-hook; keep the two in
// step (tests/test_island_steps.py runs both on one table).

var MAX_STEPS = 4
var MAX_TARGET = 60
// Python's str.isspace() set, so this module splits words exactly as the helper does.
var WS = "[ \\t\\n\\r\\x0b\\x0c\\x1c-\\x1f\\x85\\xa0\\u1680\\u2000-\\u200a\\u2028\\u2029\\u202f\\u205f\\u3000]"
var CD_PREFIX = new RegExp("^" + WS + "*cd" + WS + "+[^ \\t\\n\\r\\x0b\\x0c\\x1c-\\x1f\\x85\\xa0\\u1680\\u2000-\\u200a\\u2028\\u2029\\u202f\\u205f\\u3000]+" + WS + "*(?:&&|;)" + WS + "*")
var WS_RUN = new RegExp(WS + "+")
var WS_EDGE = new RegExp("^" + WS + "+|" + WS + "+$", "g")
var CONTROL = /[\x00-\x1f\x7f-\x9f]/g
var PROGRAM = /^[A-Za-z0-9._+-]{1,32}$/
var HOST = /^[A-Za-z0-9.-]{1,80}$/
var ASSIGN = /^[A-Za-z_][A-Za-z0-9_]*=/
// The options each wrapper is known to take: `flag` stands alone, `arg` takes the
// next word (or is written -Xvalue / --name=value). Any other option gives
// "a command", so an option's argument is never shown as the program.
var WRAPPERS = {
  env: { flag: "- -i --ignore-environment -0 --null -v --debug", arg: "-u --unset -C --chdir -a --argv0" },
  time: { flag: "-p --portability -v --verbose -a --append -q --quiet", arg: "-f --format -o --output" },
  nohup: { flag: "-p", arg: "" },
  sudo: { flag: "-A --askpass -b --background -B --bell -E --preserve-env -H --set-home -i --login -k --reset-timestamp -n --non-interactive -N --no-update -P --preserve-groups -S --stdin -s --shell",
          arg: "-u --user -g --group -C --close-from -D --chdir -h --host -p --prompt -r --role -t --type -T --command-timeout -U --other-user -R --chroot" }
}

// verb -> what its target is: "file", "program", "host" or "none".
var VERBS = {
  "Edits": "file", "Writes": "file", "Reads": "file", "Runs": "program", "Fetches": "host",
  "Searches": "none", "Searches the web": "none", "Delegates": "none", "Plans": "none", "Uses a tool": "none"
}

function _str(v) { return typeof v === "string" ? v : "" }

function _strip(s) { return s.replace(WS_EDGE, "") }

// At most n code points (the helper slices Python strings the same way).
function _cut(s, n) {
  var out = "", count = 0
  for (var i = 0; i < s.length && count < n; i++) {
    var c = s.charCodeAt(i)
    out += s.charAt(i)
    if (c >= 0xd800 && c <= 0xdbff && i + 1 < s.length) out += s.charAt(++i)
    count++
  }
  return out
}

function _tidy(s) { return _cut(_strip(s.replace(CONTROL, " ")), MAX_TARGET) }

function _lastPart(s) {
  var t = s.replace(/\/+$/, "")
  return t.substring(t.lastIndexOf("/") + 1)
}

// A word that opens a quote, an escape or a substitution may continue past the
// next space, so nothing after it can be told apart from its value.
var OPEN = /["'\\`]|\$[({]/

function _has(list, word) { return (" " + list + " ").indexOf(" " + word + " ") >= 0 }

// The index after the options that start at words[i] for one wrapper, or -1 for
// an option it is not known to take.
function _skipOptions(words, i, opts) {
  while (i < words.length && words[i].charAt(0) === "-") {
    var w = words[i]
    var eq = w.indexOf("=")
    if (w === "--") return i + 1
    if (OPEN.test(w)) return -1
    if (_has(opts.flag, w)) i++
    else if (_has(opts.arg, w)) { if (OPEN.test(words[i + 1] || "")) return -1; i += 2 }
    else if (w.substring(0, 2) === "--" && eq > 0 && (_has(opts.arg, w.substring(0, eq)) || _has(opts.flag, w.substring(0, eq)))) i++
    else if (w.charAt(1) !== "-" && _has(opts.arg, w.substring(0, 2))) i++
    else return -1
  }
  return i
}

// The program a shell command runs, or "a command" when there is no safe name:
// leading "cd dir &&" steps, NAME=value and the WRAPPERS (with their options)
// are skipped; the next word's basename must match PROGRAM. Nothing else of the
// command is ever returned.
function programOf(command) {
  var cmd = _str(command)
  var prev = null
  while (prev !== cmd) { prev = cmd; cmd = cmd.replace(CD_PREFIX, "") }
  var words = _strip(cmd) === "" ? [] : _strip(cmd).split(WS_RUN)
  var i = 0
  while (i < words.length) {
    var w = words[i]
    if (ASSIGN.test(w)) {
      if (OPEN.test(w)) return "a command"
      i++
    } else if (Object.prototype.hasOwnProperty.call(WRAPPERS, w)) {
      i = _skipOptions(words, i + 1, WRAPPERS[w])
      if (i < 0) return "a command"
    } else {
      break
    }
  }
  if (i >= words.length) return "a command"
  var name = words[i].substring(words[i].lastIndexOf("/") + 1)
  return PROGRAM.test(name) && name.charAt(0) !== "-" ? name : "a command"
}

// One untrusted step -> { verb, target } holding only known fields, or null.
// An unknown verb shows as "Uses a tool"; each target is reduced by its verb's
// rule, so a rewritten file cannot put a command line or a URL on screen.
function cleanStep(step) {
  if (!step || typeof step !== "object" || Array.isArray(step)) return null
  var verb = _str(step.verb), target = _str(step.target)
  if (VERBS[verb] === undefined || !Object.prototype.hasOwnProperty.call(VERBS, verb)) return { verb: "Uses a tool", target: "" }
  var kind = VERBS[verb]
  if (kind === "file") return { verb: verb, target: _tidy(_lastPart(target)) }
  // The helper's own fallback is two plain words, not a command line to reduce.
  if (kind === "program") return { verb: verb, target: target === "a command" ? target : programOf(target) }
  if (kind === "host") {
    var host = target.toLowerCase()
    return { verb: verb, target: HOST.test(host) ? host : "" }
  }
  return { verb: verb, target: "" }
}

// An untrusted list -> at most four clean steps, newest first.
function clean(steps) {
  var out = []
  var list = Array.isArray(steps) ? steps : []
  for (var i = 0; i < list.length && out.length < MAX_STEPS; i++) {
    var s = cleanStep(list[i])
    if (s) out.push(s)
  }
  return out
}

// "Edits Island.qml", "Runs pytest", "Searches".
function line(step) {
  var s = cleanStep(step)
  if (!s) return ""
  return s.target === "" ? s.verb : s.verb + " " + s.target
}

// Display lines for an untrusted list, newest first, at most `max` (default four).
function lines(steps, max) {
  var cap = max === undefined ? MAX_STEPS : Math.max(0, Math.min(MAX_STEPS, max | 0))
  var cs = clean(steps), out = []
  for (var i = 0; i < cs.length && out.length < cap; i++) out.push(line(cs[i]))
  return out
}

if (typeof module !== "undefined") module.exports = {
  MAX_STEPS: MAX_STEPS, programOf: programOf, cleanStep: cleanStep, clean: clean, line: line, lines: lines
}
