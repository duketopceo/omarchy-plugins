import QtQuick 6.11
import QtQuick.Shapes
import qs.Commons as Commons
import "Shape.js" as Outline

// The split presentation's minimal bubble (R3, KTD6): the second live
// activity's glyph in a circle beside the pill, flush with the top edge like
// the pill on a notch screen, a detached circle on a capsule screen, drawn by
// the same shape builder as the body (Shape.js) at circle size. Pure black on a
// notch screen, theme colors elsewhere. A click
// asks the window to open the card with this activity on top; hovering it
// opens the card through the normal hover rules.
Item {
  id: bubble

  property var activity: null
  property bool notch: false
  property color textColor: Commons.Color.popups.text
  signal clicked()

  // Notch: flat top, round bottom (the builder's cutout form with no ear, so
  // the pill's own ear never meets a second one). Capsule: a full circle.
  Shape {
    id: outline
    readonly property var g: Outline.build(bubble.width, bubble.height, Math.min(bubble.width, bubble.height) / 2,
                                           0, bubble.notch)
    preferredRendererType: Shape.CurveRenderer

    ShapePath {
      fillColor: bubble.notch ? Qt.rgba(0, 0, 0, 1) : Commons.Color.popups.background
      strokeWidth: -1
      PathSvg { path: Outline.svg(outline.g.fill) }
    }
    ShapePath {
      fillColor: "transparent"
      strokeColor: Commons.Color.popups.border
      strokeWidth: bubble.notch ? -1 : Commons.Style.normalBorderWidth
      PathSvg { path: Outline.svg(outline.g.rim) }
    }
  }

  // The glyph brightens under the pointer and the bubble dips to 0.96 while
  // pressed; the pointing hand marks it as clickable. (The card opens by the
  // normal hover rules, so there is no hint here: nothing to draw it in.)
  Text {
    anchors.centerIn: parent
    textFormat: Text.PlainText
    text: bubble.activity ? bubble.activity.glyph : ""
    color: bubble.textColor
    opacity: hover.hovered ? 1 : 0.8
    font.family: Commons.Style.font.family
    font.pixelSize: Commons.Style.font.bodySmall
  }

  scale: tap.pressed ? 0.96 : 1
  Behavior on scale { NumberAnimation { duration: Commons.Style.duration(70) } }

  HoverHandler { id: hover; cursorShape: Qt.PointingHandCursor }
  TapHandler { id: tap; onTapped: bubble.clicked() }
}
