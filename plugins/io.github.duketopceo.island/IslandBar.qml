import QtQuick 6.11
import Quickshell
import qs.Commons as Commons
import "Presentation.js" as Presentation
import "Activity.js" as Activity
import "Tokens.js" as Tokens

// Island's bar widget (0.8.0, KTD1-KTD4): the pill, drawn in the Omarchy
// bar's center section, split in two while a second activity is live (KTD5). All state lives in the plugin's service (Island.qml),
// reached through the shell's own-service lookup; this item only draws the
// pill and forwards hover, clicks and file drops to its screen's window,
// which drops the card from here. One instance per bar surface (monitor).
//
// The bar finds open/close/opened to route the plugin's summon hotkey here,
// and requestPopout keeps the card one-at-a-time with the other bar panels.
Item {
  id: w

  // Injected by the bar host.
  property var bar: null
  property string moduleName: ""
  property var settings: ({})
  property string fixedEdge: "center"

  readonly property string pluginId: "io.github.duketopceo.island"

  // The service appears once the shell has created it; re-checked until found.
  property var service: null
  function bindService() {
    if (w.service) return
    var s = w.bar && w.bar.shell && typeof w.bar.shell.serviceFor === "function" ? w.bar.shell.serviceFor(w.pluginId) : null
    if (s) w.service = s
  }
  Timer {
    interval: 500
    repeat: true
    running: w.service === null
    onTriggered: w.bindService()
  }

  readonly property var hostWindow: w.QsWindow.window
  readonly property string screenName: w.hostWindow && w.hostWindow.screen ? String(w.hostWindow.screen.name) : ""
  property string registeredAs: ""
  function register() {
    if (!w.service) return
    if (w.registeredAs !== "" && w.registeredAs !== w.screenName) w.service.unregisterBar(w.registeredAs, w)
    if (w.screenName !== "") w.service.registerBar(w.screenName, w)
    w.registeredAs = w.screenName
  }
  onServiceChanged: w.register()
  onScreenNameChanged: w.register()
  Component.onCompleted: w.bindService()
  Component.onDestruction: if (w.service && w.registeredAs !== "") w.service.unregisterBar(w.registeredAs, w)

  // This screen's card/alert window, once both exist.
  readonly property var win: w.service && w.screenName !== "" && w.service.barItems[w.screenName] === w
    ? w.service.windowFor(w.screenName) : null
  readonly property var island: w.service

  // ---- summon contract for the bar host ----
  readonly property bool opened: w.win ? w.win.cardShown === true : false
  function open() { if (w.win) w.win.summon("") }
  function close() { if (w.win) w.win.closeByIpc() }
  onOpenedChanged: {
    if (!w.bar) return
    if (w.opened && typeof w.bar.requestPopout === "function") w.bar.requestPopout(w)
    else if (!w.opened && typeof w.bar.releasePopout === "function") w.bar.releasePopout(w)
  }

  // ---- placement, read by the window (card inset and IPC state) ----
  readonly property string barPosition: w.bar && w.bar.position ? String(w.bar.position) : "top"
  readonly property bool barHidden: w.bar ? w.bar.barHidden === true : false
  // The bar surface's own depth: barSize, or more under a notch floor.
  readonly property real barThickness: {
    var d = !w.hostWindow ? 0 : (w.barPosition === "left" || w.barPosition === "right" ? w.hostWindow.width : w.hostWindow.height)
    return d > 0 ? d : w.barSize
  }
  readonly property real mainWidth: w.target.width

  // ---- size: the pill sits inside the bar's height ----
  readonly property int barSize: w.bar && w.bar.barSize > 0 ? w.bar.barSize : 26
  readonly property int pillH: Math.max(18, w.barSize - 4)
  // The activities the pill shows: main capsule and, or null, the second.
  // Priority order, never the open card's held order, so the halves never swap
  // while the card is open (Activity.js with no hold, as when closed).
  readonly property var barLayout: w.island ? Activity.layout(w.island.activities, [], false, w.island.now) : null
  readonly property var slots: Presentation.split(w.barLayout)
  readonly property var layoutTop: w.slots.main
  readonly property int dots: (w.island && w.island.micInUse ? 1 : 0) + (w.island && w.island.cameraInUse ? 1 : 0)
  // The bar's center is never at a camera cutout (the shell moves it beside the
  // right section there), so the pill is always a plain capsule (R3, A1).
  readonly property var target: Presentation.compact({ cameraWidth: 0, compactHeight: w.pillH, hasCutout: false },
                                                     pill.wantEar, { dots: w.dots, media: w.layoutTop !== null && w.layoutTop.id === "media" })
  implicitWidth: body.extent
  implicitHeight: w.barSize
  visible: w.service !== null

  SplitPill {
    id: body
    anchors.verticalCenter: parent.verticalCenter
    width: parent.width
    height: w.pillH
    mainWidth: w.target.width
    activity: w.slots.second
    textColor: w.ink
    fill: hover.hovered || w.opened ? Qt.alpha(w.ink, 0.14) : Qt.alpha(w.ink, 0.07)
    Behavior on fill { ColorAnimation { duration: Commons.Style.duration(120) } }
  }
  readonly property color ink: w.bar && w.bar.foreground !== undefined ? w.bar.foreground : Commons.Color.popups.text

  Pill {
    id: pill
    anchors.verticalCenter: parent.verticalCenter
    width: w.target.width
    height: w.pillH
    now: w.island ? w.island.now : new Date()
    earWidth: w.target.earWidth
    textWidth: w.target.textWidth
    dotSlot: w.target.dotSlot
    cameraWidth: 0
    textColor: w.ink
    tint: w.win ? w.win.mediaTint : Commons.Color.accent
    topActivity: w.layoutTop
    dnd: w.island ? w.island.dndOn : false
    unread: w.island ? w.island.messages.live === true : false
    weather: w.island ? w.island.pillWeather : ""
    micInUse: w.island ? w.island.micInUse : false
    cameraInUse: w.island ? w.island.cameraInUse : false
  }

  // Edge light (R20) along the main capsule's bottom, as the 0.7.0 pill had it.
  Rectangle {
    readonly property string m: w.win ? w.win.edge.mode : "off"
    visible: m !== "off" && !w.opened && w.win !== null && !w.win.fullscreenNow
    readonly property real run: body.mainWidth - body.height
    x: (body.mainWidth - width) / 2
    y: body.y + body.height - height - 1
    height: Tokens.EDGE_LIGHT_H
    radius: 1
    width: m === "fill" ? run * (w.win ? w.win.edge.progress : 0) : run
    color: m === "sweep" ? Commons.Color.urgent : Commons.Color.accent
    // Breathe pulses and a sweep flashes once, as on the 0.7.0 pill; reduce
    // motion holds every mode still.
    readonly property bool still: Commons.Style.duration(1) === 0
    property real level: 1
    opacity: m === "breathe" ? (still ? 0.7 : level) : (m === "sweep" && !still ? level : 1)
    SequentialAnimation on level {
      loops: Animation.Infinite
      running: parent.m === "breathe" && parent.visible && !parent.still
      NumberAnimation { from: 0.35; to: 1; duration: 1200; easing.type: Easing.InOutSine }
      NumberAnimation { from: 1; to: 0.35; duration: 1200; easing.type: Easing.InOutSine }
    }
    SequentialAnimation on level {
      running: parent.m === "sweep" && parent.visible && !parent.still
      NumberAnimation { from: 0; to: 1; duration: 150 }
      NumberAnimation { from: 1; to: 0; duration: 450 }
    }
  }

  // Hover over the second capsule does not open the card, so it stays
  // clickable; the main capsule hovers as the 0.7.0 pill did. With the card
  // open the whole widget counts, so leaving from either capsule closes it.
  readonly property bool overMain: hover.hovered && (!(w.slots.second && hover.point.position.x >= body.secondX)
                                                     || (w.win !== null && w.win.cardShown))
  onOverMainChanged: if (w.win) w.win.barHover(w.overMain)
  HoverHandler {
    id: hover
    // Motion samples for the window's hover-intent check (a fast pass must not open).
    onPointChanged: if (w.win && w.overMain) w.win.barMotion(point.position.x, point.position.y)
  }

  // One handler for both capsules: a tap right of the gap is the second's.
  TapHandler {
    onTapped: function(point) {
      if (!w.win) return
      if (w.slots.second && point.position.x >= body.secondX) w.openSecond(w.slots.second)
      else if (w.win.cardShown) w.win.closeByIpc()
      else w.win.clickOpening(w.layoutTop)
    }
  }

  // Open the card on the second activity's page with that activity on top, so
  // on Home it is the hero. Hover may have opened the card already: then the
  // hold is replaced rather than mutated, so the layout re-reads it.
  function openSecond(second) {
    if (w.win.cardShown) w.win.hold = { ids: [String(second.id)] }
    else w.win.hold.ids = [String(second.id)]
    w.win.page = Presentation.splitTarget(second)
    w.win.clickOpening(second)
    // A refused click (fullscreen) must not leave the next open on that page.
    if (!w.win.cardShown) w.win.page = "home"
  }

  // File drops on the pill go to the shelf (KTD12), as on the 0.7.0 pill.
  DropArea {
    anchors.fill: parent
    enabled: w.island && w.island.settings ? w.island.settings.shelf === true : false
    onDropped: function(drop) {
      drop.accept(Qt.CopyAction)
      if (w.island) w.island.shelfDrop(drop.hasUrls ? drop.urls : [])
    }
  }
}
