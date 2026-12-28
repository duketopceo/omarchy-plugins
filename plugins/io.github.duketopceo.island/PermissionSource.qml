import QtQuick 6.11
import Quickshell
import Quickshell.Io
import "Permission.js" as Permission

// Claude Code permission requests over a local socket (KTD5). Serves
// $XDG_RUNTIME_DIR/island/permission.sock inside a 0700 directory and holds
// the queue; the wire protocol is described at the top of Permission.js.
// There is no other transport. Nothing is answered unless respond() is called.
Scope {
  id: src

  // The permissions setting is on.
  property bool enabled: false
  // The Island window is hidden (fullscreen): hello answers "hidden".
  property bool hidden: false

  property var model: Permission.initial()
  readonly property var pending: src.model.queue
  readonly property int count: src.model.queue.length

  readonly property string runtime: Quickshell.env("XDG_RUNTIME_DIR") || ""
  property bool dirReady: false

  property var _conns: ({})
  property int _next: 0

  // Answer the queue head: "allow" or "deny". Returns false if refused.
  function respond(id, behavior) {
    var r = Permission.respond(src.model, id, behavior)
    if (!r.ok) return false
    src.model = r.model
    src._send(r.conn, r.line, true)
    return true
  }

  function _send(conn, line, close) {
    var sk = src._conns[conn]
    if (!sk) return
    if (line !== "") { sk.write(line + "\n"); sk.flush() }
    if (close) src._release(conn)
  }

  function _release(conn) {
    var sk = src._conns[conn]
    delete src._conns[conn]
    if (sk) sk.connected = false
  }

  function _line(conn, text) {
    var r = Permission.handleLine(src.model, text, { conn: conn, hidden: src.hidden, now: Date.now() })
    src.model = r.model
    src._send(conn, r.reply, r.close)
  }

  function _gone(conn) {
    delete src._conns[conn]
    src.model = Permission.dropConn(src.model, conn)
  }

  onEnabledChanged: if (!src.enabled) src._reset()
  onHiddenChanged: if (src.hidden) src._reset()

  // Disabled or hidden: nothing stays queued, every peer is closed.
  function _reset() {
    var keys = Object.keys(src._conns)
    for (var i = 0; i < keys.length; i++) src._release(keys[i])
    src.model = Permission.initial()
  }

  Process {
    id: mkdir
    running: src.enabled && src.runtime !== ""
    command: ["sh", "-c", 'umask 077 && mkdir -p -- "$1" && chmod 700 -- "$1"', "sh", src.runtime + "/island"]
    onExited: code => src.dirReady = code === 0
  }

  SocketServer {
    active: src.enabled && src.dirReady
    path: src.runtime + "/island/permission.sock"
    handler: Socket {
      id: sk
      property string conn: ""
      Component.onCompleted: {
        sk.conn = "c" + (++src._next)
        src._conns[sk.conn] = sk
      }
      parser: SplitParser {
        onRead: data => src._line(sk.conn, data)
      }
      onConnectedChanged: if (!sk.connected) src._gone(sk.conn)
    }
  }

  Timer {
    interval: 5000
    running: src.count > 0
    repeat: true
    onTriggered: {
      var r = Permission.prune(src.model, Date.now())
      src.model = r.model
      for (var i = 0; i < r.conns.length; i++) src._release(r.conns[i])
    }
  }
}
