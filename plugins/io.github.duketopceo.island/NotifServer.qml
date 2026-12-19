import QtQuick 6.11
import Quickshell
import Quickshell.Io
import Quickshell.Services.Notifications
import "Notifs.js" as Notifs

// The opt-in notification inbox (KTD9). The D-Bus NotificationServer exists
// only inside the Loader below, and the Loader is active only while `gate` is
// open: the owner turned the Island inbox on AND disabled omarchy.notifications
// through Omarchy (Notifs.ownership). The Island never changes either switch.
// When the gate closes the server is destroyed, which releases the bus name.
//
// Notifs.js holds every rule (plain text, dedupe, cap, focus, digest). This
// keeps the model, reads and saves ~/.local/state/omarchy/island/inbox.json
// (through bin/island-inbox, which writes it 0600 by tmp-and-rename; the text
// goes over stdin, never argv), and keeps live Notification objects in a JS
// map, never the model, so a destroyed object is never read.
Scope {
  id: src

  // The ownership gate is open (see above).
  property bool gate: false
  // An automatic focus condition is true: screen recording or fullscreen.
  property bool autoFocus: false
  // How long a banner shows (Alert.js's duration).
  property int bannerMs: 3000
  property string helperDir: ""

  property var model: Notifs.initial()
  // The inbox file has been read; the server loads only after that.
  property bool ready: false
  // The pill activity for a fresh notification, or null.
  property var banner: null
  property var refs: ({})

  readonly property var rows: src.model.items
  readonly property int heldCount: Notifs.heldCount(src.model)
  readonly property bool quiet: src.model.quiet === true
  readonly property bool focusOn: src.model.focus === true
  readonly property bool live: src.gate && src.ready && Notifs.live(src.model)

  readonly property string inboxPath: Quickshell.env("HOME") + "/.local/state/omarchy/island/inbox.json"

  onGateChanged: if (!src.gate) src.reset()
  onAutoFocusChanged: src.applyFocus(src.model.quiet === true)

  function reset() {
    src.dropRefs(false)
    src.model = Notifs.initial()
    src.ready = false
    src.banner = null
    bannerTimer.stop()
    saveTimer.stop()
  }

  function dropRefs(dismissThem) {
    for (var id in src.refs) {
      var n = src.refs[id].n
      try { if (dismissThem) n.dismiss(); else n.tracked = false } catch (e) {}
    }
    src.refs = ({})
  }

  // The inbox file was read (or is missing): start from it.
  function begin(text) {
    var m = Notifs.parse(text)
    src.model = Notifs.setFocus(m, m.quiet, src.autoFocus, Date.now())
    src.ready = true
  }

  function showBanner(entry) {
    src.banner = Notifs.banner(entry, Date.now(), src.bannerMs)
    bannerTimer.interval = Math.max(1, src.bannerMs)
    bannerTimer.restart()
  }

  // Manual focus switch; the automatic condition still counts.
  function setQuiet(on) { src.applyFocus(on === true) }

  function applyFocus(quiet) {
    if (!src.ready) return
    var next = Notifs.setFocus(src.model, quiet, src.autoFocus, Date.now())
    var released = src.model.held.length > 0 && next.held.length === 0
    src.model = next
    if (released && next.items.length > 0) src.showBanner(next.items[0])
  }

  // ---- notifications from senders ----
  // The sender's "default" action (first 16 looked at), or null.
  function defaultAction(n) {
    var list = n.actions || []
    for (var i = 0; i < Math.min(list.length, 16); i++)
      if (String(list[i].identifier) === "default") return list[i]
    return null
  }

  function actionable(n) { return src.defaultAction(n) !== null }

  function ingest(n) {
    var r = Notifs.receive(src.model, { id: n.id, appName: n.appName, summary: n.summary, body: n.body,
                                        urgency: n.urgency, hasDefault: src.actionable(n) }, Date.now())
    if (!r.entry) return
    src.model = r.model
    var known = src.refs[r.entry.id]
    if (!known || known.n !== n) {
      n.tracked = true
      var id = r.entry.id
      n.closed.connect(function () { src.closedBySender(id, n) })
      // A replaces_id update changes this same object, so re-read it when it does.
      n.summaryChanged.connect(function () { src.again(n) })
      n.bodyChanged.connect(function () { src.again(n) })
      n.urgencyChanged.connect(function () { src.again(n) })
      var refs = src.refs
      refs[id] = { n: n }
      src.refs = refs
    }
    src.pruneRefs()
    if (!r.held) src.showBanner(r.entry)
  }

  property var _queued: ({})
  function again(n) {
    var key = String(n.id)
    if (src._queued[key]) return
    src._queued[key] = true
    Qt.callLater(function () {
      delete src._queued[key]
      if (src.refs[key] && src.refs[key].n === n) src.ingest(n)
    })
  }

  function closedBySender(id, n) {
    var known = src.refs[id]
    if (!known || known.n !== n) return
    delete src.refs[id]
    src.model = Notifs.noAction(src.model, id)
  }

  // Releases the sender's object for everything the cap pushed out.
  function pruneRefs() {
    var keep = {}
    var i
    for (i = 0; i < src.model.items.length; i++) keep[src.model.items[i].id] = true
    for (i = 0; i < src.model.held.length; i++) keep[src.model.held[i].id] = true
    for (var id in src.refs) {
      if (keep[id]) continue
      try { src.refs[id].n.tracked = false } catch (e) {}
      delete src.refs[id]
    }
  }

  // ---- owner actions ----
  function dismiss(id) {
    var known = src.refs[id]
    if (known) { try { known.n.dismiss() } catch (e) {} delete src.refs[id] }
    src.model = Notifs.dismiss(src.model, id)
  }

  function clearAll() {
    for (var i = 0; i < src.model.items.length; i++) {
      var known = src.refs[src.model.items[i].id]
      if (known) { try { known.n.dismiss() } catch (e) {} delete src.refs[src.model.items[i].id] }
    }
    src.model = Notifs.clearAll(src.model)
  }

  function markRead() { src.model = Notifs.markRead(src.model) }

  // Runs the sender's own "default" action, only when it declared one.
  function invoke(id) {
    var known = src.refs[id]
    if (!known) return false
    var action = src.defaultAction(known.n)
    if (!action) return false
    try { action.invoke() } catch (e) { return false }
    src.dismiss(id)
    return true
  }

  // ---- storage ----
  onModelChanged: if (src.ready) saveTimer.restart()

  FileView {
    id: inboxFile
    path: src.gate ? src.inboxPath : ""
    printErrors: false
    onLoaded: src.begin(inboxFile.text())
    onLoadFailed: src.begin("")
  }

  // One write 400 ms after the last change; a change during a write queues one more.
  Timer {
    id: saveTimer
    interval: 400
    onTriggered: src.save()
  }

  property bool _saveAgain: false
  function save() {
    if (!src.gate || !src.ready) return
    if (saver.running) { src._saveAgain = true; return }
    saver.payload = Notifs.serialize(src.model)
    saver.running = true
  }

  Process {
    id: saver
    property string payload: ""
    command: ["/usr/bin/python3", src.helperDir + "/island-inbox", "save"]
    stdinEnabled: true
    onStarted: { saver.write(saver.payload); saver.stdinEnabled = false }
    onExited: {
      saver.stdinEnabled = true
      if (src._saveAgain) { src._saveAgain = false; src.save() }
    }
  }

  Timer {
    id: bannerTimer
    onTriggered: src.banner = null
  }

  // The server exists only while the gate is open and the inbox is read.
  Loader {
    active: src.gate && src.ready
    sourceComponent: NotificationServer {
      keepOnReload: false
      actionsSupported: true
      bodySupported: true
      bodyMarkupSupported: false
      persistenceSupported: true
      imageSupported: false
      onNotification: function (n) { src.ingest(n) }
    }
  }
}
