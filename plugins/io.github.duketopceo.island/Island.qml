import QtQuick 6.11
import Quickshell
import Quickshell.Io
import Quickshell.Hyprland
import "Settings.js" as Settings
import "Entry.js" as Entry
import "Screens.js" as Screens
import "Fullscreen.js" as Fullscreen
import "Timer.js" as IslandTimer
import "Hud.js" as Hud
import "Alert.js" as Alert
import "Dnd.js" as Dnd
import "Permission.js" as Permission
import "Notifs.js" as Notifs
import "Pages.js" as Pages
import "More.js" as More
import "Omacontrol.js" as Omacontrol
import "Agents.js" as Agents
import "Glyphs.js" as Glyphs
import "Status.js" as Status
import "Calendar.js" as Calendar
import "Clipboard.js" as Clipboard
import "Digest.js" as Digest

// The Island's service (the plugin's `service` entry point): loads settings and
// the capability probe, creates one IslandWindow (card and alerts) per screen,
// watches fullscreen state, and owns the single "island" IPC target. The pill is
// drawn by IslandBar.qml, the plugin's bar widget, which reads this service
// through the shell's own-service lookup. The shell's summon contract (open/close/toggle/opened)
// goes through the same paths as IPC.
Item {
  id: root

  property var shell: null
  property var manifest: null
  // True while any screen's card is shown; kept up to date by the windows.
  property bool opened: false
  // The pages open cards are showing now, e.g. ["home"]; kept up to date by the windows.
  property var openPages: []
  function pageOpen(id) { return root.openPages.indexOf(id) >= 0 }

  readonly property string pluginId: manifest && manifest.id ? String(manifest.id) : "io.github.duketopceo.island"

  // ---- clock, re-armed to each minute boundary ----
  property date now: new Date()
  function msToNextMinute() {
    var d = new Date()
    return 60000 - (d.getSeconds() * 1000 + d.getMilliseconds()) + 50
  }
  Timer {
    id: clock
    interval: 60000
    repeat: false
    running: true
    onTriggered: {
      root.now = new Date()
      clock.interval = root.msToNextMinute()
      clock.restart()
    }
  }
  Component.onCompleted: {
    clock.interval = root.msToNextMinute()
    clock.restart()
    Hyprland.refreshToplevels()
    hyprSettle.restart()
  }

  // ---- settings: read through a file watch, written through updateEntryInline ----
  property string shellText: ""
  readonly property var resolved: Settings.resolve(root.shellText, root.pluginId)
  readonly property var settings: root.resolved.settings
  // A primitive, so an unrelated shell.json edit does not re-run each window's geometry.
  readonly property int cameraWidth: root.settings ? (root.settings.cameraWidth || 0) : 0
  readonly property bool entryExists: root.resolved.entryExists

  FileView {
    id: shellFile
    path: Quickshell.env("HOME") + "/.config/omarchy/shell.json"
    watchChanges: true
    printErrors: false
    onFileChanged: reload()
    onLoaded: root.shellText = shellFile.text()
    onLoadFailed: root.shellText = ""
  }

  // "saved" | "unchanged" | "noentry". Writes only this plugin's own entry
  // (the shell's updateEntryInline replaces exactly that entry).
  function saveSettings(edit) {
    var current = Entry.find(root.shellText, root.pluginId)
    if (!current) return "noentry"
    var merged = Settings.merge(current, edit, root.pluginId)
    if (!Settings.changed(current, merged)) return "unchanged"
    var ok = false
    try { ok = root.shell.updateEntryInline(root.pluginId, merged) === true } catch (e) { ok = false }
    return ok ? "saved" : "noentry"
  }

  // ---- capability probe, once at load ----
  property var probe: ({})
  readonly property string probePath: decodeURIComponent(Qt.resolvedUrl("bin/island-probe").toString().replace("file://", ""))

  Process {
    id: probeProc
    command: [root.probePath]
    running: true
    stdout: StdioCollector {
      onStreamFinished: {
        try { root.probe = JSON.parse(text) } catch (e) { root.probe = ({}) }
      }
    }
  }

  // ---- live activities ----
  readonly property var tools: root.probe && root.probe.tools ? root.probe.tools : ({})
  readonly property var power: root.probe && root.probe.power ? root.probe.power : ({})

  DictationSource {
    id: dictation
    enabled: root.settings.dictation === true && root.tools.wordink === true
  }

  MediaSource {
    id: media
    enabled: root.settings.media === true
    webArt: root.settings.webArt === true
    cardShown: root.opened
  }

  ChargingSource {
    id: charging
    enabled: root.settings.charging === true
    battery: root.power.batteries && root.power.batteries.length > 0 ? String(root.power.batteries[0]) : ""
    onCharged: function(m) { root.pushAlert(Alert.charging(m.capacity, m.timeToFull)) }
  }

  ScreenRecordSource {
    id: screenrec
    enabled: root.settings.screenRecording === true && root.tools["omarchy-capture-screenrecording"] === true
  }

  BluetoothSource {
    id: bluetooth
    enabled: root.settings.bluetooth === true
    onConnected: function(e) { root.pushAlert(Alert.bluetooth(e.name, e.battery)) }
  }

  CalendarSource {
    id: calendar
    enabled: root.settings.calendar === true
  }

  // Pending omarchy-reminder countdown (KTD8); read-only.
  ReminderSource {
    id: reminder
    enabled: root.settings.reminders === true && root.tools["omarchy-reminder"] === true
  }

  // ---- indicators: mic and camera in use, Do Not Disturb (R8-R10) ----
  PrivacySource {
    id: privacy
    enabled: root.settings.privacy === true
    // Omarchy's OSD already shows mic mute unless the owner handed it over.
    watchMute: root.hudEffective && root.settings.alerts === true
    // Home's mic-mute toggle reads the same state while a card is open.
    trackMute: root.opened
    onMicMuteFlipped: function(muted) { root.pushAlert(Alert.mic(muted)) }
  }
  readonly property bool micInUse: privacy.micInUse
  readonly property bool cameraInUse: privacy.cameraInUse

  // ---- opt-in notification inbox (KTD9) ----
  // The Island only READS whether Omarchy's notification service is disabled
  // (shell.json); it never enables or disables it. The server loads only when
  // the inbox setting is on AND Omarchy's service is off (Notifs.ownership).
  readonly property bool omarchyNotificationsOff: !Dnd.available(root.shellText)
  readonly property var notifOwnership: Notifs.ownership(root.settings.notifications === true, root.omarchyNotificationsOff)
  readonly property bool notifOwned: root.notifOwnership.gateOpen
  // Focus turns on by itself during screen recording and under real fullscreen.
  property bool anyFullscreen: false
  // Every screen's window is hidden by fullscreen (an Island with no screens counts as hidden).
  property bool allHidden: false
  NotifServer {
    id: notifs
    gate: root.notifOwned
    autoFocus: screenrec.model.recording === true || root.anyFullscreen
    bannerMs: Alert.ALERT_MS
    helperDir: root.helperDir
  }
  readonly property var notifRows: root.notifOwned ? notifs.rows : []
  readonly property int notifHeld: root.notifOwned ? notifs.heldCount : 0
  readonly property bool notifFocus: root.notifOwned && notifs.focusOn
  function notifDismiss(id) { notifs.dismiss(id) }
  function notifClear() { notifs.clearAll() }
  function notifInvoke(id) { notifs.invoke(id) }
  // The manual focus switch (the Inbox header, the pill's DND control, IPC).
  function toggleFocus() { root.setFocus(!notifs.quiet) }
  function setFocus(on) {
    if (!root.notifOwned) return "off"
    notifs.setQuiet(on)
    root.pushAlert(Alert.dnd(notifs.quiet))
    return "ok"
  }
  function inboxAction(action) {
    if (!root.notifOwned) return "off"
    var a = String(action || "")
    if (a === "" || a === "open") { root.openPage("inbox"); return "ok" }
    if (a === "clear") { notifs.clearAll(); return "ok" }
    return "unknown"
  }
  function quietAction(mode) {
    var m = String(mode || "")
    if (m !== "on" && m !== "off" && m !== "toggle") return "unknown"
    return root.setFocus(m === "toggle" ? !notifs.quiet : m === "on")
  }

  readonly property bool dndAvailable: root.settings.dnd === true && (Dnd.available(root.shellText) || root.notifOwned)
  DndSource {
    id: dnd
    enabled: root.dndAvailable
    islandOwns: root.notifOwned
    islandQuiet: notifs.quiet
    canToggle: root.notifOwned || root.tools["omarchy-toggle-notification-silencing"] === true
    onToggled: function(edge) { root.pushAlert(Alert.dnd(edge === "on")) }
    onIslandToggle: root.toggleFocus()
  }
  readonly property bool dndOn: dnd.on
  function toggleDnd() { dnd.toggle() }

  // ---- Claude Code permission prompts (KTD5, U4) ----
  // Off until the owner turns the setting on. `hidden` is true only when NO Island
  // window is visible (every screen under real fullscreen): with several screens
  // the prompt can still be seen and answered on any screen whose window shows,
  // and the hook helper falls through to the terminal otherwise.
  PermissionSource {
    id: permission
    enabled: root.settings.permissions === true
    hidden: root.allHidden
  }
  readonly property var permissionHead: Permission.head(permission.model)
  readonly property string permissionPosition: Permission.position(permission.model)
  readonly property var permissionActivity: Permission.activity(permission.model, Glyphs.glyph("bell"))

  // ---- file shelf (KTD12): files dropped on the pill, in memory only ----
  ShelfSource {
    id: shelf
    enabled: root.settings.shelf === true
  }
  // A drop on the pill: `urls` is the dropped list (empty for a non-file drop).
  // Pushes "Added to shelf" for any file, else "Files only"; "off" when the
  // setting is off (the drop area is disabled then, so this is a guard).
  function shelfDrop(urls) {
    if (!shelf.enabled) return "off"
    var r = shelf.drop(urls)
    root.pushAlert(r.accepted > 0 ? Alert.shelfAdded() : Alert.filesOnly())
    return r.accepted > 0 ? "ok" : "files-only"
  }
  readonly property var shelfRows: shelf.rows
  function shelfOpen(path) { shelf.open(path) }
  function shelfShow(path) { shelf.showInFolder(path) }
  function shelfCopy(path) { shelf.copyPath(path) }
  function shelfRemove(path) { shelf.remove(path) }

  // ---- transient alerts (KTD7) ----
  // At most one; each window shows it, gates it and times its end (KTD7).
  property var alertModel: Alert.initial()
  function pushAlert(a) {
    if (root.settings.alerts !== true || !a) return
    root.alertModel = Alert.push(root.alertModel, a, Date.now())
  }
  // Sample alerts for live checks and previews: `preview charging`.
  function previewAlert(kind) {
    var samples = {
      charging: Alert.charging(62, 4320), timer: Alert.timerDone(),
      bluetooth: Alert.bluetooth("Headphones", 0.8), dnd: Alert.dnd(true), mic: Alert.mic(true)
    }
    if (!samples[kind]) return "unknown"
    root.pushAlert(samples[kind])
    return root.settings.alerts === true ? "ok" : "off"
  }

  readonly property bool hudEffective: Hud.effective(root.settings, root.shellText)

  HudSource {
    id: hud
    effective: root.hudEffective
    backlight: root.power.backlights && root.power.backlights.length > 0 ? String(root.power.backlights[0]) : ""
  }

  // The Island's own timer (KTD6): an end time, redrawn at each whole second.
  property var timerModel: IslandTimer.initial()
  property real timerNow: Date.now()
  readonly property var timerActivity: IslandTimer.activity(root.timerModel, root.timerNow)

  function timerUpdate(next) {
    var t = Date.now()
    var before = root.timerModel.state
    root.timerModel = IslandTimer.tick(next, t)
    root.timerNow = t
    if (before !== "done" && root.timerModel.state === "done") {
      root.pushAlert(Alert.timerDone())
      if (root.tools["notify-send"] === true)
        Quickshell.execDetached(["/usr/bin/notify-send", "-a", "Island", "Timer done", "Your Island timer finished."])
    }
    var wait = IslandTimer.nextTickMs(root.timerModel, t)
    if (wait > 0) { timerTick.interval = wait; timerTick.restart() }
    else timerTick.stop()
  }

  // One-shot, re-armed to the next whole second while a timer shows.
  Timer {
    id: timerTick
    interval: 1000 // always overwritten by timerUpdate() before it starts
    onTriggered: root.timerUpdate(root.timerModel)
  }

  // "ok" | "invalid": starts (or restarts) the timer from a spec like 90s, 5m, 1h30m.
  function startTimer(spec) {
    var ms = IslandTimer.parse(String(spec || ""))
    if (ms <= 0) return "invalid"
    root.timerUpdate(IslandTimer.start(IslandTimer.initial(), ms, Date.now()))
    return "ok"
  }

  // ---- pages (Pages.js): sources run only while their page needs them ----
  readonly property string helperDir: decodeURIComponent(Qt.resolvedUrl("bin").toString().replace("file://", ""))
  property real weatherAt: 0

  // Home: battery, Tailscale and VPN dots plus the glance tile (battery, CPU,
  // memory); once at load, on every open, and every 3 s while Home is open.
  PollSource {
    id: homeStatus
    command: ["/usr/bin/python3", root.helperDir + "/island-status", "home"]
    active: root.pageOpen("home")
    interval: 3000
    Component.onCompleted: homeStatus.refresh()
  }
  readonly property var homeDots: Status.homeDots(homeStatus.data)
  readonly property var homeGlance: Status.glance(homeStatus.data)

  // Home's Up Next tile: the next three calendar events from the source the
  // calendar activity already polls.
  readonly property bool calendarOn: root.settings.calendar === true
  readonly property var agenda: root.calendarOn ? Calendar.agenda(calendar.events, root.now.getTime(), 3) : []
  // Opens an Up Next meeting link; Calendar.meetingUrl() re-checks the allowlist.
  function joinMeeting(url) {
    var u = Calendar.meetingUrl(url)
    if (root.calendarOn && u !== "") Quickshell.execDetached(["xdg-open", u])
  }

  // Weather through Omarchy's own command, only when Omarchy's weather widget
  // is in the bar (its service is already polled), at most every 30 minutes.
  readonly property bool weatherOn: root.settings.weather === true && Status.weatherInBar(root.shellText)
  PollSource {
    id: weatherSrc
    json: false
    command: ["omarchy-weather-status"]
    deadline: 8000
  }
  readonly property var weather: root.weatherOn ? Status.weather(weatherSrc.text) : null
  // The idle pill's right ear shows the temperature beside the date ("41°").
  readonly property string pillWeather: Status.pillTemp(root.weather)
  function refreshWeather() {
    if (!root.weatherOn || Date.now() - root.weatherAt < 1800000) return
    root.weatherAt = Date.now()
    weatherSrc.refresh()
  }
  // The pill shows the temperature all the time, so poll on the same 30-minute
  // budget even when Home is never opened (refreshWeather() keeps the limit).
  Timer {
    interval: 1800000
    running: root.weatherOn
    repeat: true
    triggeredOnStart: true
    onTriggered: root.refreshWeather()
  }

  // ---- AI digest (0.8.0 U7): opt-in, off by default ----
  // bin/island-digest owns the spend gate, redaction and the omaseal key; the
  // payload goes over stdin, so notification text never appears in argv.
  readonly property bool digestsOn: root.settings.digests === true
  readonly property var digestConfig: Digest.config(root.shellText, root.pluginId)
  property var digestReply: null
  property var digestLast: null      // the last successful reply, kept through a failure
  property double digestAt: 0        // when digestLast was made (ms epoch)
  property bool digestUnread: false
  // When the last run started, whatever its outcome: a failing schedule waits
  // the full interval before trying again (no once-a-minute retries).
  property double digestTriedAt: 0
  readonly property bool digestRunning: digestProc.running
  function makeDigest() {
    if (!root.digestsOn || digestProc.running) return
    root.digestTriedAt = Date.now()
    // The helper drops excluded apps and then keeps the newest 30.
    var inbox = []
    var rows = root.notifRows || []
    for (var i = 0; i < rows.length; i++)
      inbox.push({ app: rows[i].appName, summary: rows[i].title, body: rows[i].body })
    var agenda = []
    // Today's events only: the calendar source holds the next 24 hours.
    var at = root.now.getTime()
    var ev = root.settings.calendar === true ? Calendar.agenda(Digest.today(calendar.events, at), at, 10, true) : []
    for (var j = 0; j < ev.length; j++)
      agenda.push({ title: ev[j].title, time: ev[j].time })
    digestProc.payload = JSON.stringify({ inbox: inbox, agenda: agenda, settings: root.digestConfig })
    digestProc.running = true
  }
  Process {
    id: digestProc
    property string payload: ""
    command: ["/usr/bin/python3", root.helperDir + "/island-digest", "run"]
    stdinEnabled: true
    onStarted: { digestProc.write(digestProc.payload); digestProc.stdinEnabled = false }
    stderr: StdioCollector {}
    stdout: StdioCollector {
      onStreamFinished: {
        var reply = null
        try { reply = JSON.parse(String(text)) } catch (e) { reply = { ok: false, reason: "failed" } }
        root.digestReply = reply
        if (reply && reply.ok === true) {
          root.digestLast = reply
          root.digestAt = Date.now()
          root.digestUnread = !root.pageOpen("digest")
        }
      }
    }
    onExited: digestProc.stdinEnabled = true
  }
  // A schedule (every N hours, 1 hour floor) checks once a minute.
  Timer {
    interval: 60000
    repeat: true
    running: root.digestsOn && root.digestConfig.schedule === "every_hours"
    onTriggered: if (Digest.due(Math.max(root.digestAt, root.digestTriedAt), root.digestConfig.schedule, root.digestConfig.everyHours, Date.now())) root.makeDigest()
  }

  // ---- clipboard (0.8.0 U5): the owner's CopyQ plugin, read at load, on open and close, after a copy ----
  PollSource {
    id: clipboardSrc
    command: ["/usr/bin/python3", root.helperDir + "/island-clipboard", "list"]
  }
  readonly property var clipboardRows: root.settings.clipboard === true ? Clipboard.rows(clipboardSrc.data) : []
  function refreshClipboard() { if (root.settings.clipboard === true) clipboardSrc.refresh() }
  // Copies one row back through the CopyQ plugin's fingerprint check; a clip
  // that changed since the list was read copies nothing and the list re-reads.
  function copyClip(row) {
    var argv = Clipboard.copyArgv(root.helperDir + "/island-clipboard", row)
    if (argv.length === 0) return
    if (copyProc.running) return
    copyProc.fp = String(row.fp)
    copyProc.command = ["/usr/bin/python3"].concat(argv)
    copyProc.running = true
  }
  // The last copy-back's outcome, for Home's row label: { fp, ok, stale, at }.
  // Rows are matched by fingerprint; an index can name another clip later.
  property var clipCopy: ({ fp: "", ok: false, stale: false, at: 0 })
  Process {
    id: copyProc
    property string fp: ""
    stderr: StdioCollector {}
    stdout: StdioCollector {
      onStreamFinished: {
        var reply = null
        try { reply = JSON.parse(String(text)) } catch (e) { reply = null }
        root.clipCopy = { fp: copyProc.fp, ok: !!reply && reply.ok === true, stale: !!reply && reply.stale === true, at: Date.now() }
        clipRefresh.restart()
      }
    }
  }
  Timer { id: clipRefresh; interval: 400; onTriggered: root.refreshClipboard() }
  // Opens the owner's CopyQ overlay and closes the card.
  function openClipboard() {
    Quickshell.execDetached(["omarchy-shell", "shell", "toggle", "lukedaduke.copyq"])
    root.close()
  }

  // System: once at load (so the page sizes from real rows), then every 2 s
  // while a System page is open.
  PollSource {
    id: systemStatus
    command: ["/usr/bin/python3", root.helperDir + "/island-status", "system"]
    active: root.pageOpen("system")
    interval: 2000
    Component.onCompleted: systemStatus.refresh()
  }
  readonly property var systemRows: Status.systemRows(systemStatus.data)
  readonly property bool fanPanel: systemStatus.data !== null && systemStatus.data.fanPanel === true
  readonly property var systemView: Status.system(systemStatus.data)
  function openFanPanel() { Quickshell.execDetached(["omarchy-shell", "shell", "toggle", "lukedaduke.fan"]) }
  // Sets a power profile: only a name `powerprofilesctl list` printed is run,
  // as an argv list. The page re-reads a moment later to show the new one.
  function setProfile(name) {
    var argv = Status.profileArgv(name, systemStatus.data ? systemStatus.data.profiles : "")
    if (argv.length === 0) return
    Quickshell.execDetached(argv)
    reread.restart()
  }
  // One short re-read after a control ran (profile set, Dayflow pause/resume).
  Timer {
    id: reread
    interval: 900
    onTriggered: { systemStatus.refresh(); root.refreshMore() }
  }

  // Poll more slowly in the background to surface waiting agents without a
  // continuous process; the open Agents page refreshes more frequently.
  property var attentionPrevious: null
  property int attentionNeeds: 0
  // Turning agents off forgets what was waiting, so turning them back on never
  // shows a stale "needs you" before the first fresh answer.
  readonly property bool agentsOn: root.settings.agents === true
  onAgentsOnChanged: if (!root.agentsOn) { root.attentionNeeds = 0; root.attentionPrevious = null }
  PollSource {
    id: agentsSrc
    command: root.settings.steps === true ? ["/usr/bin/python3", root.helperDir + "/island-agents"]
                                          : ["/usr/bin/python3", root.helperDir + "/island-agents", "--no-steps"]
    active: root.settings.agents === true
    interval: root.pageOpen("agents") ? 3000 : 15000
    Component.onCompleted: root.refreshAgents()
    onUpdated: {
      // A result landing after the agents setting went off raises nothing.
      if (root.settings.agents !== true || !data || data.ok !== true) { root.attentionNeeds = 0; return }
      var next = Agents.attentionStep(root.attentionPrevious, data.sessions)
      root.attentionPrevious = next.previous
      root.attentionNeeds = next.needs
      if (next.completed > 0)
        root.pushAlert({kind: "agent", title: "Agent finished", detail: next.completed + (next.completed === 1 ? " turn completed" : " turns completed"), glyph: Glyphs.glyph("check")})
    }
  }
  function refreshAgents() { if (root.settings.agents === true) agentsSrc.refresh() }
  PollSource {
    id: transferSrc
    command: ["/usr/bin/python3", root.helperDir + "/island-transfers"]
    active: true
    interval: 10000
  }
  ExternalSource {
    id: externalSrc
    enabled: root.settings.live === true
    helperDir: root.helperDir
  }
  readonly property var agentRows: root.settings.agents === true ? Agents.rows(agentsSrc.data, {steps: root.settings.steps === true}) : []
  // Home's one-line agent summary, e.g. "1 needs you · 2 working".
  readonly property string agentsSummary: Agents.countsText(root.agentRows)
  // Home (Home.js) reads these: agent counts by status with the summary text, and
  // unread notifications (0 unless the Island owns them, so Home never offers Inbox then).
  readonly property var agentCounts: {
    var c = { needs: 0, working: 0, done: 0, idle: 0, text: root.agentsSummary }
    for (var i = 0; i < root.agentRows.length; i++) {
      var st = root.agentRows[i].status
      if (c[st] !== undefined && st !== "text") c[st]++
    }
    return c
  }
  readonly property int unreadCount: root.notifOwned ? Notifs.unreadCount(notifs.model) : 0
  function focusAgent(row) {
    var cmds = Agents.focusCommands(row)
    for (var i = 0; i < cmds.length; i++) Quickshell.execDetached(cmds[i])
  }

  // More: Dayflow status and Snapdex screenshots; at load and on every open.
  PollSource {
    id: moreStatus
    command: ["/usr/bin/python3", root.helperDir + "/island-status", "more", "--skip",
              (root.settings.dayflow === true ? "" : "dayflow,") + (root.settings.shots === true ? "" : "shots")]
    Component.onCompleted: root.refreshMore()
    onUpdated: root.shotsModel = More.shotsStep(root.shotsModel, moreStatus.data ? moreStatus.data.shots : null)
  }
  function refreshMore() { if (root.settings.dayflow === true || root.settings.shots === true) moreStatus.refresh() }
  readonly property var dayflow: root.settings.dayflow === true && moreStatus.data ? moreStatus.data.dayflow : null
  readonly property var dayflowRows: More.dayflowRows(root.dayflow)
  readonly property var dayflowView: More.dayflowView(root.dayflow, root.now.getTime())
  // Pause or resume capture through Dayflow's own CLI (argv, fixed words).
  function dayflowAction(action) {
    var argv = More.dayflowArgv(action)
    if (argv.length === 0 || dayflowRun.running) return
    // The same executable island-status detects: PATH first, then ~/.local/bin.
    dayflowRun.command = ["/bin/sh", "-c",
      'd=$(command -v dayflow) || d="$HOME/.local/bin/dayflow"; exec "$d" "$1"', "island-dayflow", argv[1]]
    dayflowRun.running = true
  }
  // The page re-reads when the command has finished, never on a timer guess.
  Process {
    id: dayflowRun
    onExited: root.refreshMore()
  }
  readonly property var shots: root.settings.shots === true && moreStatus.data ? moreStatus.data.shots : null
  readonly property var shotRows: More.shotsRows(root.shots)
  property var shotsModel: More.shotsInitial()
  function markShotsSeen() { root.shotsModel = More.shotsSeen(root.shotsModel) }
  // Opens one Snapdex screenshot; the name comes from Snapdex's own index.
  function openShot(name) {
    var n = More.shotFile(name)
    if (n === "") return
    Quickshell.execDetached(["xdg-open", Quickshell.env("HOME") + "/Pictures/Screenshots/" + n])
  }
  // The thumbnail's file URL; "" for a name that is not a plain file name.
  function shotUrl(name) {
    var n = More.shotFile(name)
    return n === "" ? "" : "file://" + Quickshell.env("HOME") + "/Pictures/Screenshots/" + n
  }

  // Omacontrol shortcuts (Omacontrol.js): shown only while its manifest exists
  // and shell.json does not disable it. The window opens through its own IPC
  // target, as an argv list from a fixed page list, and the card closes so
  // the window is not covered.
  property bool omacontrolManifest: false
  FileView {
    id: omacontrolFile
    path: Quickshell.env("HOME") + "/.config/omarchy/plugins/" + Omacontrol.PLUGIN_ID + "/manifest.json"
    printErrors: false
    onLoaded: root.omacontrolManifest = true
    onLoadFailed: root.omacontrolManifest = false
  }
  readonly property bool omacontrolAvailable: Omacontrol.available(root.shellText, root.omacontrolManifest)
  // "ok" or "unknown" (an id outside the list, or Omacontrol not available).
  function openOmacontrol(page) {
    var argv = root.omacontrolAvailable ? Omacontrol.command(page) : null
    if (!argv) return "unknown"
    Quickshell.execDetached(argv)
    root.close()
    return "ok"
  }

  property bool notificationCenterManifest: false
  // Watched and re-read on open: a plugin rescan can remove it while Island stays loaded.
  FileView {
    id: notificationCenterFile
    path: Quickshell.env("HOME") + "/.config/omarchy/plugins/jankeesvw.notification-center/manifest.json"
    printErrors: false
    watchChanges: true
    onFileChanged: reload()
    onLoaded: root.notificationCenterManifest = true
    onLoadFailed: root.notificationCenterManifest = false
  }
  readonly property bool notificationCenterAvailable: More.notificationCenterAvailable(root.shellText, root.notificationCenterManifest, root.notifOwned)
  function openNotificationCenter() {
    if (!root.notificationCenterAvailable) return
    root.close()
    Quickshell.execDetached(More.notificationCenterArgv())
  }

  // Messages: Blip's own state file, counts only (More.js).
  property string blipText: ""
  FileView {
    id: blipFile
    path: root.settings.messages === true ? Quickshell.env("HOME") + "/.local/state/blip/state.json" : ""
    watchChanges: true
    printErrors: false
    onFileChanged: reload()
    onLoaded: root.blipText = blipFile.text()
    onLoadFailed: root.blipText = ""
  }
  readonly property var messages: More.messages(root.settings.messages === true ? root.blipText : "")
  function openBlip() { Quickshell.execDetached(["omarchy-shell", "shell", "toggle", "nixfred.blip"]) }
  // Opens one chat in Blip through Blip's own `notified` IPC (the call its
  // notification click makes), as an argv list. An id Blip would not accept
  // opens Blip itself instead. The chat id is never logged.
  readonly property string omarchyShellRoot: "/usr/share/omarchy/shell"
  function openBlipChat(chat) {
    var argv = More.blipChatArgv(chat, root.omarchyShellRoot)
    if (argv.length === 0) root.openBlip()
    else Quickshell.execDetached(argv)
  }

  // Mic mute quick toggle (Home): the default source through wpctl.
  readonly property bool micMuteAvailable: root.tools.wpctl === true
  readonly property bool micMuted: privacy.micMuted
  function toggleMicMute() {
    if (root.micMuteAvailable) Quickshell.execDetached(["wpctl", "set-mute", "@DEFAULT_AUDIO_SOURCE@", "toggle"])
  }

  // The media activity whichever slot it holds, or null when nothing plays:
  // the Music page and the window's art tint read it.
  readonly property var mediaActivity: media.activity !== null && media.activity.active === true ? media.activity : null

  readonly property var pageAvail: ({
    music: root.settings.media === true && root.mediaActivity !== null,
    agents: root.settings.agents === true && agentsSrc.data !== null && (agentsSrc.data.herdr === true || agentsSrc.data.claude === true || root.agentRows.length > 0),
    messages: root.settings.messages === true && root.messages.ok,
    dayflow: root.dayflow !== null,
    shots: root.shots !== null,
    shelf: root.settings.shelf === true,
    inbox: root.notifOwned,
    digest: root.digestsOn
  })
  readonly property var pageLive: ({
    messages: root.messages.live,
    shots: More.shotsLive(root.shotsModel),
    dayflow: More.dayflowLive(root.dayflow),
    shelf: shelf.live,
    inbox: notifs.live,
    digest: root.digestUnread
  })

  // Clips are read once at load and again as the card closes, so the Home
  // height committed at the next open already counts them.
  Timer { interval: 2000; running: true; onTriggered: root.refreshClipboard() }
  onOpenedChanged: {
    if (!root.opened) { root.refreshClipboard(); return }
    homeStatus.refresh()
    root.refreshClipboard()
    notificationCenterFile.reload()
    root.refreshMore()
    root.refreshAgents()
    reminder.refresh()
  }
  onOpenPagesChanged: {
    if (root.pageOpen("home")) root.refreshWeather()
    if (root.pageOpen("shots")) root.markShotsSeen()
    if (root.pageOpen("inbox")) notifs.markRead()
    if (root.pageOpen("digest")) root.digestUnread = false
  }

  // Every source's activity in one list; Activity.js lays it out per window.
  readonly property var activities: [dictation.activity, screenrec.activity, hud.activity, root.timerActivity,
                                     media.activity, charging.activity, bluetooth.activity,
                                     calendar.activity, reminder.activity, shelf.activity, notifs.banner, root.permissionActivity, root.settings.agents === true && root.attentionNeeds > 0 ? {id: "agent-attention", active: true, priority: 70, text: root.attentionNeeds + (root.attentionNeeds === 1 ? " needs you" : " need you"), glyph: Glyphs.glyph("person"), card: root.attentionNeeds + (root.attentionNeeds === 1 ? " agent needs you" : " agents need you")} : null].concat(More.transferActivities(transferSrc.data), externalSrc.activities)
  // When the list last changed, for Activity.js's expiry check.
  property real activityClock: Date.now()
  onActivitiesChanged: root.activityClock = Date.now()

  // One entry point for card controls and IPC (KTD11). Returns "ok" or "unknown".
  function act(id, action, value) {
    var now = Date.now()
    if (id === "dictation" && action === "stop") {
      // Release keyboard focus first so the paste lands where the owner dictated.
      var list = windows.instances
      for (var i = 0; i < list.length; i++) list[i].unfocus()
      dictation.stop()
      return "ok"
    }
    if (id === "screenrec" && action === "stop") { screenrec.stop(); return "ok" }
    if (id === "media") {
      if (action === "toggle") { media.toggle(); return "ok" }
      if (action === "next") { media.next(); return "ok" }
      if (action === "previous") { media.previous(); return "ok" }
      if (action === "seek") { media.seek(Number(value)); return "ok" }
    }
    if (id === "timer") {
      if (action === "pause") { root.timerUpdate(IslandTimer.pause(root.timerModel, now)); return "ok" }
      if (action === "resume") { root.timerUpdate(IslandTimer.resume(root.timerModel, now)); return "ok" }
      if (action === "add") { root.timerUpdate(IslandTimer.add(root.timerModel, 60000, now)); return "ok" }
      if (action === "cancel") { root.timerUpdate(IslandTimer.cancel(root.timerModel)); return "ok" }
    }
    // The request id is the action and the behavior the value. IPC's act() passes 0, so
    // it can never answer a request; only the card's buttons reach this with a string.
    if (id === "permission") return permission.respond(String(action), value) ? "ok" : "unknown"
    if (id === "calendar" && action === "join") { calendar.join(); return "ok" }
    if (id === "omacontrol") return root.openOmacontrol(action)
    return "unknown"
  }

  function activitiesJson() {
    var out = []
    var list = root.activities
    for (var i = 0; i < list.length; i++) {
      var a = list[i]
      if (a && a.active) out.push({ id: a.id, priority: a.priority, text: a.text, card: a.card })
    }
    return out
  }

  // ---- the pointer position, read on demand ----
  property var cursorWaiters: []

  // Calls cb(pos) once with { x, y }, or null when it cannot be read.
  function readCursor(cb) {
    root.cursorWaiters.push(cb)
    if (!cursorProc.running) cursorProc.running = true
  }
  function cursorDone(text) {
    var pos = Screens.parseCursor(text)
    var waiters = root.cursorWaiters
    root.cursorWaiters = []
    for (var i = 0; i < waiters.length; i++) waiters[i](pos)
  }

  Process {
    id: cursorProc
    command: ["hyprctl", "cursorpos", "-j"]
    stdout: StdioCollector { onStreamFinished: root.cursorDone(text) }
    // A request that arrived after the stream ended gets a fresh read.
    onExited: if (root.cursorWaiters.length > 0) cursorProc.running = true
  }

  // ---- fullscreen watcher (KTD6) ----
  // Bumped after Hyprland's window snapshot refreshes so fullscreenOn() re-evaluates.
  property int hyprRevision: 0

  function fullscreenOn(screen) {
    var revision = root.hyprRevision
    var monitor = screen ? Hyprland.monitorFor(screen) : null
    var workspace = monitor ? monitor.activeWorkspace : null
    if (!workspace || !workspace.hasFullscreen) return false
    var list = workspace.toplevels ? workspace.toplevels.values : []
    var ipcs = []
    for (var i = 0; i < list.length; i++) ipcs.push(list[i].lastIpcObject || ({}))
    return Fullscreen.isReal(workspace.hasFullscreen, ipcs)
  }

  Connections {
    target: Hyprland
    function onRawEvent(event) {
      if (Fullscreen.isRefreshEvent(event.name)) hyprRefresh.restart()
    }
  }
  // Debounce a fullscreen burst (100 ms), then let Hyprland's IPC answer land
  // (250 ms) before re-reading; both are one-shot, as in Omarchy's notifications.
  Timer {
    id: hyprRefresh
    interval: 100
    onTriggered: { Hyprland.refreshToplevels(); hyprSettle.restart() }
  }
  Timer {
    id: hyprSettle
    interval: 250
    onTriggered: { root.hyprRevision++; root.refreshAnyFullscreen() }
  }
  // Any screen under real fullscreen: one of focus mode's automatic conditions.
  function refreshAnyFullscreen() {
    // allHidden is true with no screens at all, like an empty "every".
    var n = 0
    for (var i = 0; i < Quickshell.screens.length; i++) if (root.fullscreenOn(Quickshell.screens[i])) n++
    root.anyFullscreen = n > 0
    root.allHidden = n === Quickshell.screens.length
  }

  // ---- one window per screen ----
  Variants {
    id: windows
    model: Quickshell.screens

    IslandWindow {
      island: root
    }
  }

  function refreshOpened() {
    var any = false
    var pages = []
    var list = windows.instances
    for (var i = 0; i < list.length; i++) {
      if (!list[i].cardShown || list[i].destroying) continue
      any = true
      if (pages.indexOf(list[i].page) < 0) pages.push(list[i].page)
    }
    if (pages.join(",") !== root.openPages.join(",")) root.openPages = pages
    root.opened = any
  }

  // ---- bar widgets (KTD2) ----
  // Each bar surface's IslandBar registers itself here by screen name. A window
  // draws the card and alerts only for a screen with a registered widget; the
  // pill itself is drawn by the widget in the bar's center section.
  property var barItems: ({})
  function registerBar(name, item) {
    var key = String(name || "")
    if (key === "" || !item) return
    var next = Object.assign({}, root.barItems)
    next[key] = item
    root.barItems = next
  }
  function unregisterBar(name, item) {
    var key = String(name || "")
    if (root.barItems[key] !== item) return
    var next = Object.assign({}, root.barItems)
    delete next[key]
    root.barItems = next
  }
  function barFor(name) { return root.barItems[String(name || "")] || null }

  function windowFor(name) {
    var list = windows.instances
    for (var i = 0; i < list.length; i++) if (list[i].screen && list[i].screen.name === name) return list[i]
    return null
  }

  function screenRects() {
    var out = []
    for (var i = 0; i < Quickshell.screens.length; i++) {
      var s = Quickshell.screens[i]
      out.push({ name: String(s.name), x: s.x, y: s.y, width: s.width, height: s.height })
    }
    return out
  }

  // Runs fn(window) on the screen under the pointer; the focused monitor only
  // when the pointer position cannot be read.
  function withTarget(fn) {
    root.readCursor(function(pos) {
      var focused = Hyprland.focusedMonitor
      var name = Screens.pick(root.screenRects(), pos, focused ? String(focused.name) : "")
      var win = name ? root.windowFor(name) : null
      if (win) fn(win)
    })
  }

  function pageOf(payload) {
    var page = ""
    try {
      var obj = JSON.parse(payload)
      page = obj && typeof obj === "object" ? String(obj.page || "") : String(obj || "")
    } catch (e) {
      page = String(payload || "")
    }
    return Pages.normalize(page)
  }

  function openPage(page) {
    root.withTarget(function(win) { win.summon(page) })
  }

  // A named page that does not exist opens Home; no page keeps the current one.
  function requestedPage(payload) {
    var p = root.pageOf(payload)
    return p === "" && String(payload || "").replace(/^\s+|\s+$/g, "") !== "" ? "home" : p
  }
  function open(payload) { root.openPage(root.requestedPage(payload)) }

  function close() {
    var list = windows.instances
    for (var i = 0; i < list.length; i++) list[i].closeByIpc()
  }

  function toggle() {
    root.withTarget(function(win) {
      if (win.cardShown) win.closeByIpc()
      else win.summon("")
    })
  }

  function focusCard() {
    root.withTarget(function(win) { win.focusCard() })
  }

  function stateJson() {
    var out = []
    var list = windows.instances
    var activities = root.activitiesJson()
    var indicators = { mic: root.micInUse, camera: root.cameraInUse, dnd: root.dndOn,
                       dndAvailable: root.dndAvailable, recording: screenrec.model.recording === true,
                       micMuted: root.micMuted, notifications: root.notifOwnership.state }
    for (var i = 0; i < list.length; i++) {
      var s = list[i].snapshot()
      s.activities = activities
      s.indicators = indicators
      out.push(s)
    }
    return JSON.stringify(out)
  }

  IpcHandler {
    target: "island"

    function toggle(): void { root.toggle() }
    function open(page: string): void { root.openPage(root.requestedPage(page)) }
    function close(): void { root.close() }
    function focus(): void { root.focusCard() }
    function state(): string { return root.stateJson() }
    // Same actions as the card's controls, e.g. `act media toggle`, `act timer add`.
    // Seeking needs a position, which this call has no argument for, so it is
    // card-only (a 0 here would silently rewind the track).
    function act(id: string, action: string): string {
      if (action === "seek") return "unknown"
      // Permission prompts are answered only by a click on the card, never over IPC:
      // any same-user process can call this target.
      if (id === "permission") return "unknown"
      return root.act(id, action, 0)
    }
    // Starts the Island's timer: `timer 5m`, `timer 90s`, `timer 1h30m`.
    function timer(spec: string): string { return root.startTimer(spec) }
    // Shows a sample alert: charging, timer, bluetooth, dnd or mic.
    function preview(kind: string): string { return root.previewAlert(kind) }
    // The notification inbox, while the Island owns notifications: `inbox open`
    // (also with no argument) or `inbox clear`; "off" when it does not own them.
    function inbox(action: string): string { return root.inboxAction(action) }
    // Focus mode: `quiet on`, `quiet off` or `quiet toggle`; "off" when the Island
    // does not own notifications. (`focus` already focuses the card.)
    function quiet(mode: string): string { return root.quietAction(mode) }
  }
}
