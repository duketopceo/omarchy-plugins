import QtQuick 6.11
import Quickshell
import "Reminder.js" as Reminder

// Pending omarchy-reminder timers for the Island (KTD8). Polls
// `omarchy-reminder show --json` every 60 s, whenever refresh() is called (the
// card opening), and once just after the next fire time, so a fired or cleared
// reminder drops out without a manual refresh. The countdown is computed here
// from the reminder's `at`, never from the poll's stale remainingSeconds.
// Read-only: the Island never sets or clears a reminder.
Scope {
  id: src

  property bool enabled: false

  property real now: Date.now()
  // Reassigned only when what it shows changes, so an idle tick does not
  // rebuild the Island's activity list.
  property var activity: Reminder.activity(null, Date.now())
  function recompute() {
    var next = Reminder.activity(src.enabled ? poll.data : null, src.now)
    if (JSON.stringify(next) !== JSON.stringify(src.activity)) src.activity = next
  }
  onNowChanged: src.recompute()
  onEnabledChanged: {
    if (!src.enabled) after.stop()
    src.now = Date.now()
    src.recompute()
  }

  function refresh() { if (src.enabled) poll.refresh() }

  PollSource {
    id: poll
    command: ["omarchy-reminder", "show", "--json"]
    active: src.enabled
    interval: 60000
    onUpdated: {
      src.now = Date.now()
      src.recompute()
      var wait = Reminder.nextPollMs(poll.data, src.now)
      if (src.enabled && wait > 0) {
        after.interval = wait
        after.restart()
      } else after.stop()
    }
  }

  // One extra poll just after the next fire time.
  Timer {
    id: after
    interval: 1000 // always overwritten before it starts
    onTriggered: src.refresh()
  }

  // Countdown redraw: every second inside the m:ss range, slower otherwise.
  Timer {
    interval: src.activity.active === true && src.activity.until - src.now < 600000 + 1000 ? 1000 : 15000
    running: src.enabled && src.activity.active === true
    repeat: true
    onTriggered: src.now = Date.now()
  }
}
