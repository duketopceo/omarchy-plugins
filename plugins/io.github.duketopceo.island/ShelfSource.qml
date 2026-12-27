import QtQuick 6.11
import Quickshell
import "Shelf.js" as Shelf

// The file shelf (KTD12): references to files dropped on the pill, in memory
// only. Shelf.js holds the rules (parsing, dedupe, cap, expiry); this keeps the
// model, arms one timer to the next expiry and runs the file actions. Turning
// the setting off empties the shelf.
Scope {
  id: src

  property bool enabled: false
  property var model: Shelf.initial()

  readonly property var rows: Shelf.rows(src.model, src.clock)
  readonly property bool live: src.enabled && Shelf.live(src.model)
  readonly property var activity: src.enabled ? Shelf.activity(src.model) : null
  // Redrawn at each expiry so `rows` drops an item the moment it is stale.
  property real clock: Date.now()

  onEnabledChanged: if (!src.enabled) src.model = Shelf.initial()
  onModelChanged: src.arm()

  // Adds the dropped URLs; -> { accepted, rejected }.
  function drop(urls) {
    var list = []
    for (var i = 0; i < urls.length; i++) list.push(String(urls[i]))
    var now = Date.now()
    var r = Shelf.add(src.model, list, now)
    src.model = r.model
    src.clock = now
    return { accepted: r.accepted, rejected: r.rejected }
  }

  function remove(path) { src.model = Shelf.remove(src.model, path) }

  function arm() {
    var wait = Shelf.nextExpiryMs(src.model, Date.now())
    if (wait > 0) { expiry.interval = wait; expiry.restart() }
    else expiry.stop()
  }

  // Paths are absolute, so none can read as an option.
  function open(path) { Quickshell.execDetached(["xdg-open", path]) }
  function showInFolder(path) {
    for (var i = 0; i < src.rows.length; i++)
      if (src.rows[i].path === path) { Quickshell.execDetached(["xdg-open", src.rows[i].dir]); return }
  }
  function copyPath(path) { Quickshell.execDetached(["wl-copy", "--", path]) }

  // One-shot, armed to the next expiry.
  Timer {
    id: expiry
    onTriggered: {
      var now = Date.now()
      src.model = Shelf.prune(src.model, now)
      src.clock = now
      // Nothing had expired yet: the model is unchanged, so rearm here.
      src.arm()
    }
  }
}
