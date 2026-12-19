import QtQuick 6.11
import QtQuick.Shapes
import qs.Commons as Commons
import "Icons.js" as Icons

// One icon: Island's drawn stroke icon when Icons.js has one for `glyph`, else
// the glyph itself as text (Nerd Font, or a short word such as "Join"). The
// stroke stays 1.5 px at any size and takes `color`, so theme switching keeps
// working. `size` is the drawn icon's box; the text fallback uses `pixelSize`.
Item {
  id: icon

  property string glyph: ""
  property int size: Commons.Style.font.heading
  property color color: Commons.Color.popups.text
  property int pixelSize: icon.size
  property int weight: Font.Normal

  readonly property var entry: Icons.lookup(icon.glyph)
  readonly property bool drawn: icon.entry !== null

  implicitWidth: icon.drawn ? icon.size : fallback.implicitWidth
  implicitHeight: icon.drawn ? icon.size : fallback.implicitHeight

  Shape {
    visible: icon.drawn
    width: Icons.GRID
    height: Icons.GRID
    anchors.centerIn: parent
    scale: icon.size / Icons.GRID
    preferredRendererType: Shape.CurveRenderer
    ShapePath {
      strokeColor: icon.color
      strokeWidth: Icons.STROKE * Icons.GRID / Math.max(1, icon.size)
      fillColor: icon.drawn && icon.entry.fill ? icon.color : "transparent"
      capStyle: ShapePath.RoundCap
      joinStyle: ShapePath.RoundJoin
      PathSvg { path: icon.drawn ? icon.entry.d : "" }
    }
  }

  Text {
    id: fallback
    visible: !icon.drawn
    anchors.centerIn: parent
    textFormat: Text.PlainText
    text: icon.glyph
    color: icon.color
    font.family: Commons.Style.font.family
    font.pixelSize: icon.pixelSize
    font.weight: icon.weight
  }
}
