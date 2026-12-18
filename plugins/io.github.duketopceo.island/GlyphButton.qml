import QtQuick 6.11
import qs.Commons as Commons

// One small glyph control with a hover hint: a filled, square HoverButton with a
// centred icon glyph. Shared by the Shelf and Inbox pages.
HoverButton {
  id: act
  property string glyph: ""
  filled: true
  width: Commons.Style.spacing.controlHeight
  height: width
  Txt {
    icon: true
    anchors.centerIn: parent
    width: implicitWidth
    text: act.glyph
  }
}
