import QtQuick 6.11
import Quickshell
import "External.js" as External
import "Glyphs.js" as Glyphs

// Scripts' live activities (island-live, KTD11). Polls the helper's `list`
// every 2 s while entries exist and every 10 s otherwise; the entries are
// display-only files in tmpfs. `activities` is what External.js makes of them.
Scope {
  id: src

  property bool enabled: false
  property string helperDir: ""

  readonly property var activities: src.enabled && poll.data && poll.data.ok === true
                                    ? External.activities(poll.data.entries, Date.now(), Glyphs.GLYPHS) : []

  PollSource {
    id: poll
    command: ["/usr/bin/python3", src.helperDir + "/island-live", "list"]
    active: src.enabled
    interval: src.activities.length > 0 ? 2000 : 10000
  }
}
