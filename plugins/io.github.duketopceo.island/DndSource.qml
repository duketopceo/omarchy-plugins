import QtQuick 6.11
import Quickshell
import Quickshell.Io
import "Dnd.js" as Dnd

// Omarchy's Do Not Disturb state for the Island (KTD12). Reads the quiet state
// Omarchy's notification service saves, with a file watch plus a 5 s re-read
// (the service writes atomically, which can drop a watch). Toggling runs
// Omarchy's own command, which also refreshes the bar indicator. While the
// Island owns notifications (Notifs.js) the state is the Island's own focus.
Scope {
  id: src

  // The setting is on and omarchy.notifications is not disabled.
  property bool enabled: false
  // The probe found Omarchy's toggle command.
  property bool canToggle: false
  // The Island owns notifications (Omarchy's service is off): its own focus
  // switch is the state, and Omarchy's quiet file is not watched.
  property bool islandOwns: false
  property bool islandQuiet: false

  property var model: Dnd.initial()
  readonly property bool on: src.enabled && Dnd.effective(src.islandOwns, src.model.on, src.islandQuiet)

  // A change after the first reading: "on" or "off", for the Island's alert.
  signal toggled(string edge)
  // The owner toggled while the Island owns notifications; the root flips its focus.
  signal islandToggle()

  onEnabledChanged: if (!src.enabled) src.model = Dnd.initial()
  onIslandOwnsChanged: src.model = Dnd.initial()

  function ingest(text) {
    var r = Dnd.step(src.model, Dnd.parse(text))
    if (r.model === src.model) return
    src.model = r.model
    if (r.edge !== "") src.toggled(r.edge)
  }

  function toggle() {
    if (src.enabled && src.islandOwns) src.islandToggle()
    else if (src.enabled && src.canToggle) Quickshell.execDetached(["omarchy-toggle-notification-silencing"])
  }

  FileView {
    id: quietFile
    path: src.enabled && !src.islandOwns ? Quickshell.env("HOME") + "/.local/state/omarchy/notifications/quiet.json" : ""
    watchChanges: true
    printErrors: false
    onFileChanged: reload()
    onLoaded: src.ingest(quietFile.text())
    onLoadFailed: src.ingest("")
  }

  Timer {
    interval: 5000
    running: src.enabled && !src.islandOwns
    repeat: true
    onTriggered: quietFile.reload()
  }
}
