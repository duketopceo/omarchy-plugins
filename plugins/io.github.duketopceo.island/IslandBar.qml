import QtQuick 6.11
import Quickshell
import qs.Commons as Commons
import "Presentation.js" as Presentation
import "Tokens.js" as Tokens

// Island's bar widget (0.8.0, KTD1-KTD4): the pill, drawn in the Omarchy
// bar's center section. All state lives in the plugin's service (Island.qml),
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

  // ---- size: the pill sits inside the bar's height ----
  readonly property int barSize: w.bar && w.bar.barSize > 0 ? w.bar.barSize : 26
  readonly property int pillH: Math.max(18, w.barSize - 4)
  readonly property var layoutTop: w.win ? w.win.layout.top : null
  readonly property int dots: (w.island && w.island.micInUse ? 1 : 0) + (w.island && w.island.cameraInUse ? 1 : 0)
  // The bar's center is never at a camera cutout (the shell moves it beside the
  // right section there), so the pill is always a plain capsule (R3, A1).
  readonly property var target: Presentation.compact({ cameraWidth: 0, compactHeight: w.pillH, hasCutout: false },
                                                     pill.wantEar, { dots: w.dots, media: w.layoutTop !== null && w.layoutTop.id === "media" })
  implicitWidth: w.target.width
  implicitHeight: w.barSize
  visible: w.service !== null

  Rectangle {
    id: capsule
    anchors.verticalCenter: parent.verticalCenter
    width: w.target.width
    height: w.pillH
    radius: height / 2
    color: hover.hovered || w.opened ? Qt.alpha(w.ink, 0.14) : Qt.alpha(w.ink, 0.07)
    Behavior on color { ColorAnimation { duration: Commons.Style.duration(120) } }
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

  // Edge light (R20) along the capsule's bottom, as the 0.7.0 pill had it.
  Rectangle {
    readonly property string m: w.win ? w.win.edge.mode : "off"
    visible: m !== "off" && !w.opened && w.win !== null && !w.win.fullscreenNow
    anchors.horizontalCenter: capsule.horizontalCenter
    y: capsule.y + capsule.height - height - 1
    height: Tokens.EDGE_LIGHT_H
    radius: 1
    width: m === "fill" ? (capsule.width - capsule.radius * 2) * (w.win ? w.win.edge.progress : 0) : capsule.width - capsule.radius * 2
    color: m === "sweep" ? Commons.Color.urgent : Commons.Color.accent
    opacity: m === "breathe" ? 0.7 : 1
  }

  HoverHandler {
    id: hover
    onHoveredChanged: if (w.win) w.win.barHover(hovered)
  }

  TapHandler {
    onTapped: if (w.win) { if (w.win.cardShown) w.win.closeByIpc(); else w.win.clickOpening(w.layoutTop) }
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
