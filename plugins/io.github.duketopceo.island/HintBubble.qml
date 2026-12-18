import QtQuick 6.11
import qs.Commons as Commons
import "Motion.js" as Motion
import "Tokens.js" as Tokens

// The hover hint, drawn once by the Card above every page (HoverButton asks
// for it by walking up to the Card). It never takes the pointer, so it cannot
// become a hover target or steal a click. It fades in with the snap preset
// each time it is shown, and is a capsule like every other control.
Rectangle {
  id: bubble

  property string text: ""
  property int maxWidth: 240

  readonly property int padX: Commons.Style.spacing.md
  readonly property int padY: Commons.Style.spacing.sm

  width: Math.min(bubble.maxWidth, label.implicitWidth + bubble.padX * 2)
  height: label.implicitHeight + bubble.padY * 2
  radius: Tokens.radius(bubble.height)
  color: Commons.Color.popups.background
  border.width: Commons.Style.normalBorderWidth
  border.color: Commons.Color.popups.border

  onVisibleChanged: if (bubble.visible) fade.restart()
  NumberAnimation {
    id: fade
    target: bubble
    property: "opacity"
    from: 0
    to: 1
    duration: Commons.Style.duration(Motion.preset("snap").duration * 1000)
  }

  Txt {
    id: label
    anchors.centerIn: parent
    width: bubble.width - bubble.padX * 2
    horizontalAlignment: Text.AlignHCenter
    text: bubble.text
  }
}
