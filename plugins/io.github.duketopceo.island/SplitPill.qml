import QtQuick 6.11
import qs.Commons as Commons
import "Motion.js" as Motion
import "Presentation.js" as Presentation

// The pill's background (R11, R12, KTD5): the main capsule and, while a second
// activity is live, a second one pulled out to its right. Both are drawn by one
// shader (shaders/merge.frag) as one liquid body that parts and rejoins. The
// spring runs only while splitting or merging. Reduce-motion draws two plain
// capsules and fades the second in and out. The main capsule's content is the
// bar widget's (Pill.qml); only the second capsule's content is here. Clicks
// and hover are the bar widget's too.
//
// After editing the shader:
//   /usr/lib/qt6/bin/qsb --qt6 --glsl "100es,120,150" \
//     -o shaders/merge.frag.qsb shaders/merge.frag
//   (cd shaders && sha256sum merge.frag merge.frag.qsb > merge.frag.sha256)
Item {
  id: split

  property real mainWidth: 0
  // The second live activity, or null.
  property var activity: null
  property color fill: Commons.Color.popups.background
  property color textColor: Commons.Color.popups.text

  readonly property bool reduceMotion: Commons.Style.duration(1) === 0
  readonly property real gap: 6
  readonly property int pad: Commons.Style.spacing.lg
  // Kept while merging back, so the leaving capsule keeps its content.
  property var shown: null

  readonly property real secondWidth: split.shown
    ? Math.max(split.height, Math.ceil(split.pad * 2 + icon.implicitWidth + Commons.Style.spacing.sm + label.width)) : 0

  // Spring state: 0 is merged, 100 is fully apart.
  property var spring: ({ x: 0, v: 0, target: 0 })
  property bool unsettled: false
  readonly property real progress: split.reduceMotion ? (split.activity ? 1 : 0) : split.spring.x / 100

  // The second capsule's box: merged, a circle that is the main one's right
  // end; apart, `gap` beyond it. It grows to its width on the way, so its left
  // end clears the main capsule early enough for the neck to show.
  readonly property real boxWidth: split.height + (split.secondWidth - split.height) * Math.min(1, split.progress)
  readonly property real secondX: split.mainWidth - split.height + split.progress * (split.height + split.gap)
  // How far the drawing reaches: the bar widget sizes itself to this.
  readonly property real extent: split.reduceMotion
    ? (split.activity || fade.opacity > 0 ? split.mainWidth + split.gap + split.secondWidth : split.mainWidth)
    : Math.max(split.mainWidth, split.secondX + split.boxWidth)

  function aim() {
    if (split.activity) split.shown = split.activity
    if (split.reduceMotion) return
    var target = split.activity ? 100 : 0
    if (target === split.spring.target) return
    split.spring = Motion.retarget(split.spring, target)
    split.unsettled = true
  }
  onActivityChanged: split.aim()
  Component.onCompleted: split.aim()

  FrameAnimation {
    running: split.unsettled
    onTriggered: {
      var s = Motion.step(split.spring, Math.min(frameTime, 1 / 30),
                          Motion.preset(split.spring.target > 0 ? "open" : "close"))
      if (Motion.settled(s)) {
        s = { x: s.target, v: 0, target: s.target }
        split.unsettled = false
      }
      split.spring = s
    }
  }

  ShaderEffect {
    visible: !split.reduceMotion
    width: split.extent
    height: split.height
    // The neck: widest halfway, gone at both ends so the capsules rest exact.
    property real blend: split.height * Math.max(0, 4 * split.progress * (1 - split.progress))
    property real edge: 1 / Screen.devicePixelRatio
    property size size: Qt.size(width, height)
    property rect a: Qt.rect(0, 0, split.mainWidth, split.height)
    property rect b: split.secondWidth > 0 ? Qt.rect(split.secondX, 0, split.boxWidth, split.height) : a
    property color fill: split.fill
    fragmentShader: Qt.resolvedUrl("shaders/merge.frag.qsb")
  }

  Rectangle {
    visible: split.reduceMotion
    width: split.mainWidth
    height: split.height
    radius: height / 2
    color: split.fill
  }

  // The second capsule's content; under reduce-motion its background too.
  Item {
    id: fade
    x: split.reduceMotion ? split.mainWidth + split.gap : split.secondX
    width: split.reduceMotion ? split.secondWidth : split.boxWidth
    height: split.height
    opacity: split.reduceMotion ? (split.activity ? 1 : 0)
                                : Math.max(0, Math.min(1, split.progress * 4 - 3))
    visible: opacity > 0
    Behavior on opacity {
      enabled: split.reduceMotion
      NumberAnimation { duration: Motion.SNAP_MS }
    }

    Rectangle {
      visible: split.reduceMotion
      anchors.fill: parent
      radius: height / 2
      color: split.fill
    }

    Row {
      anchors.centerIn: parent
      spacing: Commons.Style.spacing.sm

      Icon {
        id: icon
        anchors.verticalCenter: parent.verticalCenter
        glyph: split.shown ? String(split.shown.glyph || "") : ""
        color: split.textColor
        size: Commons.Style.font.bodySmall
      }

      Face {
        id: label
        anchors.verticalCenter: parent.verticalCenter
        textFormat: Text.PlainText
        text: split.shown ? String(split.shown.text || "") : ""
        color: split.textColor
        font.pixelSize: Commons.Style.font.bodySmall
        font.features: { "tnum": 1 }
        maximumLineCount: 1
        elide: Text.ElideRight
        width: Math.min(Math.ceil(implicitWidth), Presentation.EAR_MAX)
      }
    }
  }
}
