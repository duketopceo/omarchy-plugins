import QtQuick 6.11
import QtQuick.Shapes
import Quickshell
import Quickshell.Hyprland
import Quickshell.Wayland
import qs.Commons as Commons
import "Hover.js" as Hover
import "Intent.js" as Intent
import "Geom.js" as Geom
import "Zone.js" as Zone
import "Screens.js" as Screens
import "Activity.js" as Activity
import "Presentation.js" as Presentation
import "Alert.js" as Alert
import "Tint.js" as Tint
import "Pages.js" as Pages
import "Fonts.js" as Fonts
import "Tokens.js" as Tokens
import "Motion.js" as Motion
import "Shape.js" as Outline
import "Edge.js" as Edge

// One screen's island. The window is fixed at card size plus the Tokens window
// margin and never resizes. The input mask is the hot zone: a separate, non-animating item whose
// rectangle changes only when Hover.js commits a state change (KTD2). The one
// always-enabled HoverHandler lives on it; the timers re-read it when they fire
// (KTD3). Hover.js owns every open/close rule; this file feeds it events and
// runs the one timer it asks for.
PanelWindow {
  id: win

  // The Island root: settings, probe, cameraWidth, fullscreenOn(), saveSettings().
  property var island: null
  required property var modelData

  // The single place that picks the layer. Overlay, because the Omarchy bar is
  // also on Top and two Top surfaces stack by map order, which a shell restart
  // can flip (U1 probe, 2026-11-15). The window hides under real fullscreen
  // (KTD6), so Overlay never costs a fullscreen app its direct scanout.
  readonly property int windowLayer: WlrLayer.Overlay

  screen: modelData
  color: "transparent"
  anchors.top: true
  anchors.left: true
  margins.left: win.leftMargin
  exclusionMode: ExclusionMode.Ignore
  WlrLayershell.namespace: "omarchy-island"
  WlrLayershell.layer: win.windowLayer
  WlrLayershell.keyboardFocus: win.model.focused ? WlrKeyboardFocus.OnDemand : WlrKeyboardFocus.None

  // ---- state ----
  property var model: Hover.initial()
  // The card's page (Pages.js); every open starts on Home unless a summon names one.
  property string page: "home"
  // The chip row and More list, frozen at each commit so nothing moves under
  // the pointer while the card is open (pages plan KTD3).
  property var chips: Pages.chips({}, {})
  readonly property bool cardShown: Hover.cardShown(win.model)
  readonly property string zone: Hover.zoneFor(win.model)
  // Recent pointer motion inside the hot zone, for the hover-intent check on
  // the open timer (Intent.js). Hot-zone coordinates shift when the zone
  // commits, so the samples start over then, and on leave.
  property var motion: []

  // ---- bar host (0.8.0 KTD2-KTD4) ----
  // The pill lives in the bar: IslandBar.qml on this screen draws it and
  // forwards hover and clicks here. This window draws only the card and
  // alerts, and takes pointer input only while the card is open. Without a
  // widget on this screen nothing shows except an IPC-summoned card (R5).
  readonly property var barItem: win.island && win.screen ? win.island.barFor(win.screen.name) : null
  property bool barHovered: false
  property bool anyHover: false
  function syncHover() {
    var h = hoverHandler.hovered || win.barHovered
    if (h === win.anyHover) return
    win.anyHover = h
    if (!h) win.motion = []
    win.send(h ? "enter" : "leave")
  }
  function barHover(hovered) {
    win.barHovered = hovered === true
    win.syncHover()
  }
  // The card's horizontal center, in screen-local pixels: under the widget,
  // else the screen center. Read when the card or an alert is about to show,
  // so it never follows a pointer move.
  property real anchorX: win.screen ? win.screen.width / 2 : 0
  function refreshAnchor() {
    var cx = win.screen ? win.screen.width / 2 : 0
    if (win.barItem && typeof win.barItem.mapToItem === "function") {
      var pt = win.barItem.mapToItem(null, win.barItem.width / 2, 0)
      if (pt && isFinite(pt.x)) cx = pt.x
    }
    win.anchorX = cx
  }
  readonly property int leftMargin: Geom.anchorLeft(win.anchorX, win.winSize.width, win.screen ? win.screen.width : win.winSize.width)
  onZoneChanged: win.motion = []
  onCardShownChanged: {
    if (!win.cardShown) { win.hold.ids = []; win.page = "home"; win.pageWait = false }
    else { win.zoneCardH = win.geom.card.height; win.zoneFresh = true; win.shownPage = win.page }
    if (win.island) win.island.refreshOpened()
    win.refreshAlert()
    if (win.cardShown) Qt.callLater(win.commitCard)
  }
  onPageChanged: {
    if (win.island) win.island.refreshOpened()
    if (win.cardShown) Qt.callLater(win.commitCard)
  }

  // ---- card size commit (KTD2) ----
  // Every page is as tall as its content, computed when the card opens and
  // when the page changes, then fixed while open; the chip row is frozen at
  // the same moment. The hot zone follows the committed height and never
  // shrinks while the card is open, so switching from the tall Settings page
  // to a short Home page cannot leave the pointer outside the zone. Neither
  // is bound to live data.
  property int cardH: win.geom.card.height
  property int cardRows: 2
  property int zoneCardH: win.geom.card.height
  property bool zoneFresh: true
  function commitCard() {
    if (!win.cardShown) return
    var avail = win.island ? win.island.pageAvail : ({})
    // A chip frozen in the row still opens its page (its empty state) after
    // its backend goes away; IPC and stale pages fall back to Home.
    var frozen = win.chips.chips.indexOf(win.page) >= 0 || win.chips.more.indexOf(win.page) >= 0
    var page = frozen ? win.page : Pages.reachable(win.page, avail)
    win.chips = Pages.chips(avail, win.island ? win.island.pageLive : ({}), page)
    if (page !== win.page) { win.page = page; return }   // onPageChanged commits again
    var rows = card.countFor(page)
    var h = Math.min(win.geom.card.height, card.heightFor(page, rows))
    win.cardRows = rows
    win.pageSwapPrep(win.cardH, h)
    win.cardH = h
    win.zoneCardH = win.zoneFresh ? h : Math.max(win.zoneCardH, h)
    win.zoneFresh = false
  }
  // Set while this window is being destroyed, so the root's aggregate
  // `opened` stops counting a card that is going away with it (R17).
  property bool destroying: false
  Component.onDestruction: {
    win.destroying = true
    if (win.island) win.island.refreshOpened()
  }

  // ---- live activities (KTD3) ----
  // Ids this window's card is showing, in slot order; empty while closed.
  // Mutated in place, never reassigned: the layout only needs the hold the
  // next time the activities or cardShown change, and a notifying write here
  // would make `layout` depend on its own result (a binding loop).
  property var hold: ({ ids: [] })
  readonly property var layout: Activity.layout(win.island ? win.island.activities : [], win.hold.ids,
                                                win.cardShown, win.island ? win.island.activityClock : 0)
  onLayoutChanged: win.hold.ids = win.cardShown ? win.layout.held : []

  // ---- geometry ----
  readonly property var monitor: Hyprland.monitorFor(win.screen)
  readonly property var screenInfo: Screens.describe(win.screen, win.monitor ? win.monitor.lastIpcObject : null)
  readonly property var geom: Geom.compute(win.island ? win.island.probe : null, win.screenInfo,
                                          win.island ? win.island.cameraWidth : 0)
  // The hot-zone frame (Zone.js, unchanged) and the real window: card size plus
  // the Tokens window margin (KTD5), so ears and the open overshoot are never
  // cut. The zone is centred in the window, so its rectangles shift by zoneDX.
  readonly property var zoneWin: Zone.windowSize(win.geom)
  readonly property var margin: Tokens.windowMargin()
  // Capsule screens detach the body from the top edge; cutout screens fuse it.
  readonly property int topInset: win.geom.hasCutout ? win.margin.top.cutout : win.margin.top.capsule
  readonly property var winSize: ({
    width: Math.max(win.zoneWin.width, win.geom.card.width + 2 * win.margin.side),
    height: Math.max(win.zoneWin.height, win.geom.card.height + win.topInset + win.margin.bottom)
  })
  readonly property int zoneDX: Math.round((win.winSize.width - win.zoneWin.width) / 2)
  function shifted(r) { return { x: r.x + win.zoneDX, y: r.y, width: r.width, height: r.height } }

  // ---- presentation (KTD2, KTD4-KTD7) ----
  // The alert this window shows now, or null; gated per window so an alert
  // seen while the card is open or under fullscreen never shows later.
  property var alertShown: null
  property int alertBlockedId: 0
  function refreshAlert() {
    if (!win.island) return
    var blocked = win.barItem === null
      || !Presentation.showAlert({ cardShown: win.cardShown, fullscreen: win.fullscreenNow, state: win.model.state })
    var g = Alert.gate(win.island.alertModel, win.alertBlockedId, blocked, Date.now())
    win.alertBlockedId = g.blockedId
    var a = g.show ? Alert.current(win.island.alertModel, Date.now()) : null
    if (a && !win.alertShown) win.refreshAnchor()
    if (a !== win.alertShown) win.alertShown = a
    if (a) { alertEnd.interval = Math.max(1, a.until - Date.now() + 20); alertEnd.restart() }
  }
  Connections {
    target: win.island
    function onAlertModelChanged() { win.refreshAlert() }
  }
  // One-shot, armed to the shown alert's end, so it collapses on time.
  Timer {
    id: alertEnd
    interval: 3000 // always overwritten by refreshAlert() before it starts
    onTriggered: win.refreshAlert()
  }
  onModelChanged: win.refreshAlert()

  readonly property bool hasSecond: win.layout.second !== null
  readonly property bool bubbleShown: Presentation.bubbleVisible(win.hasSecond, win.alertShown !== null, win.cardShown)
  readonly property string mode: win.cardShown ? "expanded" : (win.alertShown !== null ? "alert" : (win.bubbleShown ? "split" : "compact"))
  readonly property bool notch: Presentation.surface(win.geom.hasCutout, win.mode) === "notch"
  readonly property int dotCount: (win.island && win.island.micInUse ? 1 : 0) + (win.island && win.island.cameraInUse ? 1 : 0)
  // The compact target: a discrete size from the content, never the animating
  // width, so the hot zone only moves when content or state commits (KTD2).
  readonly property var target: Presentation.compact(win.geom, pill.wantEar,
    { bubble: win.bubbleShown, dots: win.dotCount, media: win.mediaTop, screenWidth: win.screen ? win.screen.width : 0 })
  readonly property var alertSize: Presentation.alertSize(win.geom)
  readonly property var zoneRaw: Zone.rect(win.zone, win.geom, win.target, win.zoneCardH)
  // Input only while the card is open; the closed pill's input is the bar widget's.
  readonly property var zoneRect: win.zone === "card" ? win.shifted(win.zoneRaw) : ({ x: 0, y: 0, width: 0, height: 0 })

  // ---- media on top: album art tint (R13) ----
  readonly property bool mediaTop: win.layout.top !== null && win.layout.top.id === "media"
  // The art the tint reads: the top activity's, or on an open Music page the
  // media activity's wherever it sits in the layout.
  readonly property var mediaAct: win.island ? win.island.mediaActivity : null
  readonly property bool musicOpen: win.cardShown && win.page === "music" && win.mediaAct !== null
  readonly property string mediaArt: win.mediaTop ? String(win.layout.top.art || "")
    : (win.musicOpen ? String(win.mediaAct.art || "") : "")
  function pickTint(colors, surface, fallback) {
    var c = Tint.pick(colors, { r: surface.r, g: surface.g, b: surface.b })
    return c ? Qt.rgba(c.r, c.g, c.b, 1) : fallback
  }
  // Most saturated art color that reads on the card, else the theme accent;
  // and the same pick against the black notch pill, else the pill's text color.
  readonly property color mediaTint: win.pickTint(artTint.colors, Commons.Color.popups.background, Commons.Color.accent)
  readonly property color mediaPillTint: win.pickTint(artTint.colors, Qt.rgba(0, 0, 0, 1), win.pillText)
  // Pill text on the black notch surface: the theme's popup text when it reads
  // on black, else the theme background (light themes).
  readonly property color pillText: !win.geom.hasCutout ? Commons.Color.popups.text
    : (Presentation.textOnBlack(Commons.Color.popups.text, Commons.Color.popups.background) === "text"
       ? Commons.Color.popups.text : Commons.Color.popups.background)

  // ---- background blur (KTD9) ----
  // `glass` lowers the capsule surface alpha to the Edge.js floor so a compositor
  // blur rule can show through. Cutout screens stay opaque. Island never reads
  // or writes Hyprland config; the rule is documented in the README.
  readonly property real surfaceAlpha: Edge.surfaceAlpha(win.island && win.island.settings ? win.island.settings.glass === true : false,
                                                        win.geom.hasCutout)

  // ---- edge light (KTD10, R20) ----
  // Edge.js maps the top activity, the working-agent count and the newest alert id
  // to off, breathe, fill or sweep. Re-evaluated only when one of those inputs
  // changes (edgeKey), so an off light costs nothing.
  readonly property bool reduceMotion: Commons.Style.duration(1) === 0
  readonly property var edgeTimerProgress: win.island ? Edge.timerProgress(win.island.timerModel, win.island.timerNow) : null
  readonly property var edgeTop: {
    var top = win.layout.top
    if (top === null) return null
    var p = top.id === "timer" ? win.edgeTimerProgress : top.progress
    return { id: top.id, progress: typeof p === "number" ? Math.round(p * 100) / 100 : undefined }
  }
  readonly property int edgeWorking: win.island && win.island.agentCounts ? win.island.agentCounts.working : 0
  readonly property int edgeAlertId: win.island && win.island.alertModel && win.island.alertModel.current ? win.island.alertModel.current.id : 0
  readonly property bool edgeEnabled: win.island && win.island.settings ? win.island.settings.edgeLight !== false : true
  readonly property string edgeKey: (win.edgeTop ? win.edgeTop.id + ":" + win.edgeTop.progress : "-") + "|" + win.edgeWorking + "|" + win.edgeAlertId + "|" + win.edgeEnabled
  property var edge: ({ mode: "off", progress: 0, alertId: 0 })
  function refreshEdge() {
    var r = Edge.step({ top: win.edgeTop, working: win.edgeWorking, alertId: win.edgeAlertId,
                        prevAlertId: win.edge.alertId, enabled: win.edgeEnabled })
    win.edge = r
    if (r.mode === "sweep") sweepEnd.restart()
  }
  onEdgeKeyChanged: win.refreshEdge()
  // A sweep plays once: after it, the same alert id steps to the underlying mode.
  Timer {
    id: sweepEnd
    interval: 700
    onTriggered: win.refreshEdge()
  }
  // Drawn on the compact family (pill, split, alert), never on the open card, and not under fullscreen.
  readonly property bool edgeVisible: win.edge.mode !== "off" && win.slot !== "card" && !win.fullscreenNow

  // ---- one morphing body (KTD5) ----
  // Compact, alert and card are one shape. Its width and height are two springs
  // (Motion.js), stepped by the one FrameAnimation below, which runs only while
  // unsettled. `slot` is the surface the body is sized for; the card and alert
  // content take their opacity from `contentOn`, which opens once the body is
  // near-settled (Motion.nearSettled). Every retarget keeps the current value
  // and velocity, so an interrupt never restarts from rest.
  readonly property var want: ({
    slot: win.mode === "expanded" ? "card" : (win.mode === "alert" ? "alert" : "pill"),
    w: win.mode === "expanded" ? win.geom.card.width : (win.mode === "alert" ? win.alertSize.width : win.target.width),
    h: win.mode === "expanded" ? win.cardH : (win.mode === "alert" ? win.alertSize.height : win.target.height)
  })
  onWantChanged: win.morph()

  property string slot: "pill"
  property string bodySlot: "pill"      // the slot the body colour follows (flips when the spring starts)
  property bool contentOn: true
  property bool pillOn: true
  property bool unsettled: false
  property real bodyW: 0
  property real bodyH: 0
  property var spring: ({ w: { x: 0, v: 0, target: 0 }, h: { x: 0, v: 0, target: 0 }, preset: Motion.preset("resize") })
  property var last: null
  property var pending: null
  // The last alert, kept while its content fades out after the alert ends.
  property var alertHeld: null
  onAlertShownChanged: if (win.alertShown) win.alertHeld = win.alertShown
  // The page the card is showing, which trails win.page through a page change
  // (old page out, resize, new page in). Both pages keep the larger layout
  // height until the new page is revealed.
  property string shownPage: "home"
  property bool pageWait: false
  property bool shrinkHold: false
  property int pageFromH: 0
  readonly property int layoutH: win.pageWait ? Math.max(win.cardH, win.pageFromH) : win.cardH
  readonly property bool bodyNotch: win.geom.hasCutout && win.bodySlot === "pill"

  function initBody() {
    var w = win.want
    win.last = w
    win.slot = w.slot
    win.bodySlot = w.slot
    win.spring = { w: { x: w.w, v: 0, target: w.w }, h: { x: w.h, v: 0, target: w.h }, preset: Motion.preset("resize") }
    win.bodyW = w.w
    win.bodyH = w.h
  }


  // Wait `ms`, then run the spring (the content-out step before a close, the
  // old page out before a shrink).
  function waitThen(w, name, ms) {
    win.pending = { w: w, name: name, ms: ms }
    leaveTimer.interval = Commons.Style.duration(ms)
    leaveTimer.restart()
  }

  function morph() {
    if (win.last === null) return
    var w = win.want
    var prev = win.last
    if (w.slot === prev.slot && w.w === prev.w && w.h === prev.h) return
    var held = win.pending
    win.last = w
    leaveTimer.stop()
    win.pending = null
    var name
    if (w.slot !== prev.slot) {
      win.slot = w.slot
      win.contentOn = false
      if (w.slot === "alert" || prev.slot === "alert") win.pillOn = false
      name = w.slot === "pill" ? "close" : (prev.slot === "alert" ? "resize" : "open")
      // Close: content leaves first (90 ms), then the close spring (R5).
      if (w.slot === "pill" && prev.slot !== "pill") { win.waitThen(w, name, 90); return }
    } else if (held) {
      win.waitThen(w, held.name, held.ms)
      return
    } else if (win.shrinkHold) {
      win.shrinkHold = false
      win.waitThen(w, "resize", Motion.SNAP_MS)
      return
    } else {
      name = win.contentOn ? "resize" : win.spring.preset.name
    }
    win.startBody(w, name)
  }

  function startBody(w, name) {
    var st = win.spring
    win.bodySlot = w.slot
    if (win.reduceMotion) {
      // Reduce motion: an instant set, nothing drawn in between.
      win.spring = { w: { x: w.w, v: 0, target: w.w }, h: { x: w.h, v: 0, target: w.h }, preset: st.preset }
      win.bodyW = w.w
      win.bodyH = w.h
      win.unsettled = false
      win.reveal()
      return
    }
    win.spring = { w: Motion.retarget(st.w, w.w), h: Motion.retarget(st.h, w.h), preset: Motion.preset(name) }
    win.unsettled = true
  }

  function tick(dt) {
    var st = win.spring
    st.w = Motion.step(st.w, dt, st.preset)
    st.h = Motion.step(st.h, dt, st.preset)
    win.bodyW = Math.max(0, st.w.x)
    win.bodyH = Math.max(0, st.h.x)
    if (Motion.settled(st.w) && Motion.settled(st.h)) {
      st.w = { x: st.w.target, v: 0, target: st.w.target }
      st.h = { x: st.h.target, v: 0, target: st.h.target }
      win.bodyW = st.w.x
      win.bodyH = st.h.x
      win.unsettled = false
      win.reveal()
    } else if ((!win.contentOn || win.pageWait) && Motion.nearSettled(st.w) && Motion.nearSettled(st.h)) {
      win.reveal()
    }
  }

  function reveal() {
    win.contentOn = true
    win.pillOn = win.slot !== "alert"
    if (win.pageWait) { win.pageWait = false; win.shownPage = win.page }
  }

  // Called by commitCard before cardH changes. A page change on an open card
  // fades the old page out and holds the new one until the body is near-settled;
  // a shorter new page also waits for the old one to leave before the resize.
  function pageSwapPrep(oldH, newH) {
    if (win.shownPage === win.page) return
    if (win.pageWait) { win.pageFromH = Math.max(win.pageFromH, oldH); win.shrinkHold = false; return }
    if (win.slot !== "card" || newH === oldH) { win.shownPage = win.page; return }
    win.pageFromH = oldH
    win.pageWait = true
    win.shownPage = ""
    win.shrinkHold = newH < oldH
  }

  Timer {
    id: leaveTimer
    interval: 90 // always overwritten by waitThen() before it starts
    onTriggered: {
      var p = win.pending
      win.pending = null
      if (p) win.startBody(p.w, p.name)
    }
  }

  FrameAnimation {
    running: win.unsettled
    onTriggered: win.tick(frameTime)
  }

  implicitWidth: win.winSize.width
  implicitHeight: win.winSize.height

  // ---- fullscreen step-aside (KTD6) ----
  // Re-read when the root's Hyprland snapshot settles, not bound: the binding
  // looped through the window's own visibility (shell log, 2026-11-15).
  property bool fullscreenNow: false
  function refreshFullscreen() {
    var on = win.island ? win.island.fullscreenOn(win.screen) : false
    if (on === win.fullscreenNow) return
    win.fullscreenNow = on
    win.send(on ? "fullscreenOn" : "fullscreenOff")
  }
  Connections {
    target: win.island
    function onHyprRevisionChanged() { win.refreshFullscreen() }
  }
  Component.onCompleted: {
    win.initBody()
    win.refreshFullscreen()
    // The alert already current when this window starts never sweeps.
    win.edge = { mode: "off", progress: 0, alertId: win.edgeAlertId }
    win.refreshEdge()
  }
  visible: !win.fullscreenNow

  mask: Region { item: hotZone }

  // ---- event plumbing ----
  // A compact click on the pill or bubble showing `activity`. A notification
  // banner opens the Inbox page; a refused click (fullscreen) must not leave
  // the next open on Inbox.
  function clickOpening(activity) {
    var inbox = !!activity && activity.id === "notification"
    if (inbox) win.page = "inbox"
    win.send("click")
    if (inbox && !win.cardShown) win.page = "home"
  }

  function send(event) {
    if (!win.cardShown) win.refreshAnchor()
    var r = Hover.step(win.model, event, win.island ? win.island.settings : null)
    win.model = r.model
    if (r.timer > 0) {
      hoverTimer.interval = r.timer
      hoverTimer.restart()
    } else if (r.timer === 0) {
      hoverTimer.stop()
    }
  }

  // The single open/close/summon timer. It re-reads the live hover state when
  // it fires instead of trusting a stale enter/leave.
  Timer {
    id: hoverTimer
    interval: 1000 // always overwritten by send() before it starts
    repeat: false
    onTriggered: win.send({ type: "timer", hovered: win.anyHover,
                            moving: Intent.moving(win.motion, Date.now()) })
  }

  // IPC entry points (the root picks the window).
  function summon(pageId) {
    // A named page resolves against what exists now (unknown or unavailable
    // names open Home); no name keeps the page the card was on.
    if (String(pageId === null || pageId === undefined ? "" : pageId) !== "")
      win.page = Pages.reachable(pageId, win.island ? win.island.pageAvail : ({}))
    win.send("summon")
    // A refused summon (fullscreen) must not leave the next open on that page.
    if (!win.cardShown) win.page = "home"
  }
  function closeByIpc() { win.send("ipcClose") }
  function focusCard() { win.send("focus") }
  // Drop keyboard focus but keep the card open, so a dictation paste lands in
  // the window the owner was typing in (KTD4).
  function unfocus() { win.send("unfocus") }

  function snapshot() {
    // The reply keeps the hot-zone frame (Zone.js), so IPC consumers see the same numbers as before.
    var s = Zone.snapshot(win.screen.name, win.model, win.zoneRaw)
    s.zone = win.zone
    s.hidden = win.fullscreenNow
    s.origin = { x: win.screen.x + (win.screen.width - win.zoneWin.width) / 2, y: win.screen.y }
    s.window = win.zoneWin
    s.pillRect = Zone.rect("pill", win.geom)
    s.cardRect = Zone.rect("card", win.geom, null, win.zoneCardH)
    s.mediaTint = win.mediaTop || win.musicOpen ? String(win.mediaTint) : ""
    var pin = card.pinCenter()
    s.pinCenter = { x: pin.x - win.zoneDX, y: pin.y }
    s.page = win.page
    s.chips = win.chips.chips
    s.more = win.chips.more
    s.top = win.layout.top ? win.layout.top.id : ""
    s.second = win.layout.second ? win.layout.second.id : ""
    s.held = win.hold.ids
    s.presentation = { mode: win.mode, surface: win.notch ? "notch" : "theme", pillWidth: win.target.width,
                       earWidth: win.target.earWidth, bubble: win.bubbleShown }
    s.alert = win.alertShown ? { kind: win.alertShown.kind, title: win.alertShown.title } : null
    return s
  }

  // ---- keyboard (KTD5) ----
  // OnDemand focus only, no HyprlandFocusGrab: the U1 probe showed an active
  // grab stops Hyprland sending pointer leave, which would keep a focused
  // card open after the pointer leaves.
  Shortcut {
    sequence: "Escape"
    enabled: win.model.focused && win.cardShown
    onActivated: win.send("escape")
  }

  // ---- hot zone, hover source and visuals ----
  Item {
    id: hotZone
    x: win.zoneRect.x
    y: win.zoneRect.y
    width: win.zoneRect.width
    height: win.zoneRect.height

    HoverHandler {
      id: hoverHandler
      onHoveredChanged: win.syncHover()
      // Motion samples only while arming: that is the one state whose timer
      // reads them, so an open card costs nothing per pointer move.
      onPointChanged: if (hovered && win.model.state === "arming")
        win.motion = Intent.add(win.motion, point.position.x, point.position.y, Date.now())
    }

    // File drops on the pill (KTD12). Accepts any drag over the hot zone and
    // hands the file:// URLs to the shelf; it never touches the hover model,
    // so a drop neither opens nor pins the card. Off with the shelf setting.
    DropArea {
      anchors.fill: parent
      enabled: win.island && win.island.settings ? win.island.settings.shelf === true : false
      onDropped: function(drop) {
        drop.accept(Qt.CopyAction)
        if (win.island) win.island.shelfDrop(drop.hasUrls ? drop.urls : [])
      }
    }

    // Window-sized and window-anchored: the visuals animate inside the
    // zone's input area without ever moving it.
    Item {
      id: stage
      x: -hotZone.x
      y: -hotZone.y
      width: win.winSize.width
      height: win.winSize.height

      // The UI typeface for everything in this window (Fonts.js): Face.qml
      // walks up to here. The `sansFont` setting flips it live.
      readonly property string uiFont: Fonts.family(win.island && win.island.settings ? win.island.settings.sansFont !== false : true,
                                                    Commons.Style.font.family, Qt.fontFamilies())

      // The one body. Its size comes from the springs above; there is no
      // clip, because content only shows once the body has settled.
      Item {
        id: body
        x: (stage.width - width) / 2
        y: win.topInset
        width: win.bodyW
        height: win.bodyH
        // The resting pill is the bar widget's; the body shows only while it
        // grows into, or rests as, the card or an alert.
        visible: win.slot !== "pill" || win.unsettled
        readonly property real cornerR: Tokens.radius(body.height)

        // Reads the track art's colors; hidden under the background below.
        ArtTint {
          id: artTint
          source: win.mediaArt
        }

        // The outline (Shape.js): concave ears and a flat top on a cutout
        // screen, a four-corner capsule otherwise. Pure black on a notch
        // screen's compact pill so it merges with the camera cutout (KTD4).
        Shape {
          id: outline
          readonly property var g: Outline.build(body.width, body.height, body.cornerR,
                                                 Tokens.EAR_MAX, win.geom.hasCutout)
          readonly property string fillPath: Outline.svg(outline.g.fill)
          readonly property string rimPath: win.geom.hasCutout ? Outline.svg(outline.g.rim) : outline.fillPath
          x: -outline.g.inset
          preferredRendererType: Shape.CurveRenderer

          ShapePath {
            fillColor: win.bodyNotch ? Qt.rgba(0, 0, 0, 1)
                       : (win.surfaceAlpha < 1 ? Qt.alpha(Commons.Color.popups.background, win.surfaceAlpha) : Commons.Color.popups.background)
            strokeWidth: -1
            Behavior on fillColor { ColorAnimation { duration: Commons.Style.duration(160) } }
            PathSvg { path: outline.fillPath }
          }
          ShapePath {
            fillColor: "transparent"
            strokeColor: Commons.Color.popups.border
            strokeWidth: win.bodyNotch ? -1 : Commons.Style.normalBorderWidth
            PathSvg { path: outline.rimPath }
          }
        }

        // The open Now Playing card is washed with the art color, strongest at
        // the top. Only when art colors were read, never the bare theme accent.
        Shape {
          x: -outline.g.inset
          preferredRendererType: Shape.CurveRenderer
          opacity: win.mode === "expanded" && win.musicOpen && artTint.colors.length > 0 ? 1 : 0
          visible: opacity > 0.01
          Behavior on opacity { NumberAnimation { duration: Commons.Style.duration(240) } }

          ShapePath {
            strokeWidth: -1
            fillGradient: LinearGradient {
              x1: 0; y1: 0; x2: 0; y2: body.height
              GradientStop { position: 0.0; color: Qt.alpha(win.mediaTint, 0.26) }
              GradientStop { position: 1.0; color: Qt.alpha(win.mediaTint, 0.06) }
            }
            PathSvg { path: outline.fillPath }
          }
        }

        Pill {
          id: pill
          x: (body.width - width) / 2
          y: 0
          width: win.target.width
          height: win.target.height
          // Measured for the compact target only; the bar widget draws the pill.
          opacity: 0
          visible: false
          now: win.island ? win.island.now : new Date()
          earWidth: win.target.earWidth
          textWidth: win.target.textWidth
          dotSlot: win.target.dotSlot
          cameraWidth: win.geom.cameraWidth
          textColor: win.notch ? win.pillText : Commons.Color.popups.text
          // On the black notch pill the art color is picked against black.
          tint: win.notch ? win.mediaPillTint : win.mediaTint
          topActivity: win.layout.top
          dnd: win.island ? win.island.dndOn : false
          unread: win.island ? win.island.messages.live === true : false
          weather: win.island ? win.island.pillWeather : ""
          micInUse: win.island ? win.island.micInUse : false
          cameraInUse: win.island ? win.island.cameraInUse : false
        }

        AlertView {
          x: (body.width - width) / 2
          width: win.alertSize.width
          height: win.alertSize.height
          opacity: win.slot === "alert" && win.contentOn ? 1 : 0
          visible: opacity > 0.01
          alert: win.alertHeld
          Behavior on opacity { NumberAnimation { duration: Commons.Style.duration(win.contentOn ? 120 : 90) } }
        }

        Card {
          id: card
          x: (body.width - width) / 2
          y: win.geom.compactHeight
          width: win.geom.card.width
          // Live: the page row follows the body's bottom edge. The pages keep
          // the fixed layout height below, so nothing reflows per frame.
          height: Math.max(0, body.height - win.geom.compactHeight)
          layoutH: win.layoutH
          band: win.geom.compactHeight
          maxHeight: win.geom.card.height
          maxRows: win.cardRows
          opacity: win.slot === "card" && win.contentOn ? 1 : 0
          visible: opacity > 0.01
          now: win.island ? win.island.now : new Date()
          page: win.page
          shownPage: win.shownPage
          chips: win.chips.chips
          moreList: win.chips.more
          pinned: win.model.pinned
          island: win.island
          tint: win.mediaTint
          onAct: function(id, action, value) { if (win.island) win.island.act(id, action, value) }
          onPageSelected: function(id) { win.page = id }
          onPinClicked: win.send(win.model.pinned ? "unpin" : "pin")
          onCardClicked: win.send("cardClick")
          onHoldStart: win.send("holdStart")
          onHoldEnd: win.send("holdEnd")

          Behavior on opacity { NumberAnimation { duration: Commons.Style.duration(win.contentOn ? 120 : 90) } }
        }

        // Edge light (R20): a 2 px line along the body's bottom edge, inside the rim,
        // between the corner curves. Nothing animates unless breathe or sweep is
        // showing, and reduce-motion holds every mode still.
        Item {
          id: edgeLine
          readonly property real rim: Commons.Style.normalBorderWidth
          readonly property real run: Math.max(0, body.width - 2 * body.cornerR)
          readonly property real sweepLen: 96   // sweep segment length in px (12 * 8)
          x: body.cornerR
          y: body.height - height - rim - 1
          width: run
          height: Tokens.EDGE_LIGHT_H
          visible: win.edgeVisible
          clip: true

          Rectangle {
            id: edgeBar
            readonly property string m: win.edge.mode
            property real breatheLevel: 0.35   // animated 0.35 <-> 1 only while breathe shows
            property real sweepX: 0            // animated 0 -> run - width only while sweep shows
            property real sweepFade: 0         // reduce-motion sweep: fade in and out in place
            height: parent.height
            radius: 1
            color: m === "sweep" ? Commons.Color.urgent : Commons.Color.accent
            width: m === "fill" ? edgeLine.run * fillLevel
                 : (m === "sweep" ? Math.min(edgeLine.run, edgeLine.sweepLen) : edgeLine.run)
            x: m === "sweep" && !win.reduceMotion ? sweepX : 0
            opacity: m === "breathe" ? (win.reduceMotion ? 0.7 : breatheLevel)
                   : (m === "sweep" && win.reduceMotion ? sweepFade : 1)
            property real fillLevel: win.edge.progress   // eased with the snap preset; instant under reduce-motion
            Behavior on fillLevel {
              enabled: edgeBar.m === "fill" && !win.reduceMotion
              NumberAnimation { duration: Commons.Style.duration(Motion.SNAP_MS) }
            }

            SequentialAnimation {
              loops: Animation.Infinite
              running: edgeBar.m === "breathe" && win.edgeVisible && !win.reduceMotion
              NumberAnimation { target: edgeBar; property: "breatheLevel"; from: 0.35; to: 1; duration: 1200; easing.type: Easing.InOutSine }
              NumberAnimation { target: edgeBar; property: "breatheLevel"; from: 1; to: 0.35; duration: 1200; easing.type: Easing.InOutSine }
            }
            NumberAnimation {
              target: edgeBar; property: "sweepX"
              running: edgeBar.m === "sweep" && win.edgeVisible && !win.reduceMotion
              from: 0; to: Math.max(0, edgeLine.run - edgeBar.width); duration: 600; easing.type: Easing.InOutQuad
            }
            SequentialAnimation {
              running: edgeBar.m === "sweep" && win.edgeVisible && win.reduceMotion
              NumberAnimation { target: edgeBar; property: "sweepFade"; from: 0; to: 1; duration: 120 }
              NumberAnimation { target: edgeBar; property: "sweepFade"; from: 1; to: 0; duration: 120 }
            }
          }
        }

        // A click on the compact pill opens the card without pinning; the
        // Card handles its own clicks.
        // A click on the compact pill arrives from the bar widget (clickOpening).
      }

      // The split presentation's detached bubble (KTD6), right of the pill.
      // It shows only while the body rests at the compact size.
      Bubble {
        x: (stage.width - win.target.width) / 2 + (win.target.bubble ? win.target.bubble.offset : win.target.width)
        y: win.topInset
        width: win.geom.compactHeight
        height: win.geom.compactHeight
        opacity: win.bubbleShown && win.slot === "pill" && win.contentOn ? 1 : 0
        visible: opacity > 0.01
        activity: win.layout.second
        notch: win.geom.hasCutout
        textColor: win.pillText
        Behavior on opacity { NumberAnimation { duration: Commons.Style.duration(160) } }
        onClicked: {
          // Seed the held order so the card opens with this activity on top.
          if (win.layout.second) win.hold.ids = [String(win.layout.second.id)]
          win.clickOpening(win.layout.second)
        }
      }
    }
  }
}
