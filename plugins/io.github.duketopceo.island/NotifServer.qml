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
    // A change still inside the save delay is written, not dropped.
    if (saveTimer.running) src.save()
    src.dropRefs(false)
    src.ready = false
    src.model = Notifs.initial()
    src.storable = true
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

  // The inbox file was read (or is missing): start from it, or from a newer
  // snapshot that has not reached the file yet.
  function begin(text) {
    var m = Notifs.parse(src.unsaved !== "" ? src.unsaved : text)
    src.model = Notifs.setFocus(m, m.quiet, src.autoFocus, Date.now())
    src.ready = true
    // Stored again when the file is behind: held entries were released by this
    // load, or an earlier save never reached it.
    if (src.unsaved !== "" || m.held.length !== src.model.held.length) saveTimer.restart()
  }

  // Only a missing file means "no history". After any other failure the inbox
  // runs in memory and the file is left alone, so history is never overwritten.
  // The same goes for a file that is there but is not an inbox.
  function beginFailed(error) {
    if (error !== FileViewError.FileNotFound) src.keepFile(FileViewError.toString(error))
    src.begin("")
  }
  function beginLoaded(text) {
    if (!Notifs.readable(text)) src.keepFile("not valid JSON")
    src.begin(text)
  }
  function keepFile(why) {
    if (src.unsaved !== "") return   // a full newer snapshot of it is in hand
    src.storable = false
    console.warn("island inbox: could not read the stored inbox (" + why + "); not saving over it")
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
    var all = src.model.items.concat(src.model.held)
    for (var i = 0; i < all.length; i++) {
      var known = src.refs[all[i].id]
      if (known) { try { known.n.dismiss() } catch (e) {} delete src.refs[all[i].id] }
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
    onLoaded: src.beginLoaded(inboxFile.text())
    onLoadFailed: function (error) { src.beginFailed(error) }
  }

  // One write 400 ms after the last change. `unsaved` is the newest snapshot not
  // yet on disk: a change during a write replaces it, a failed write keeps it and
  // retries (Notifs.saveRetryMs), and the next change starts the retries over.
  Timer {
    id: saveTimer
    interval: 400
    onTriggered: src.save()
  }

  property bool storable: true
  property string unsaved: ""
  property int saveFails: 0
  function save() {
    if (!src.ready || !src.storable) return
    src.unsaved = Notifs.serialize(src.model)
    src.saveFails = 0
    src.write()
  }
  function write() {
    if (saver.running || src.unsaved === "") return
    retryTimer.stop()
    saver.payload = src.unsaved
    saver.running = true
  }
  Timer {
    id: retryTimer
    onTriggered: src.write()
  }

  Process {
    id: saver
    property string payload: ""
    command: ["/usr/bin/python3", src.helperDir + "/island-inbox", "save"]
    stdinEnabled: true
    onStarted: { saver.write(saver.payload); saver.stdinEnabled = false }
    onExited: function (code) {
      saver.stdinEnabled = true
      var newer = src.unsaved !== saver.payload
      if (code === 0) {
        src.saveFails = 0
        if (!newer) src.unsaved = ""
      } else {
        src.saveFails++
      }
      if (newer) { src.write(); return }
      var wait = code === 0 ? 0 : Notifs.saveRetryMs(src.saveFails)
      if (wait > 0) { retryTimer.interval = wait; retryTimer.restart() }
      else if (code !== 0) console.warn("island inbox: could not save; kept in memory until the next change")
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
