import QtQuick 6.11
import QtQuick.Shapes
import qs.Commons as Commons
import "Shape.js" as Outline
import "Tint.js" as Tint

// The album-art colour wash (KTD6), shared by the Home media hero and the open
// Music card: the art's colour, strongest at the top, plus a black dim when the
// text over it would fall under 4.5:1. It draws nothing until art colours were
// read, never the bare theme accent.
Item {
  id: wash

  // The track art's URL, as ArtTint takes it.
  property string source: ""
  // Whether the caller wants the wash now.
  property bool shown: true
  // What is painted under the wash, and the ink that must read over it.
  property color surface: Commons.Color.popups.background
  property color textColor: Commons.Color.popups.text
  // The outline to fill: a rounded rect of this item, unless the caller has its own.
  property real radius: 0
  property string path: Outline.svg(Outline.build(wash.width, wash.height, wash.radius, 0, false).fill)

  readonly property real topAlpha: 0.26
  // Art colours read by the caller (the window's own ArtTint), so the same art
  // is not decoded twice; empty, the wash reads `source` itself (Home).
  property var colors: []
  readonly property var artColors: wash.colors.length > 0 ? wash.colors : reader.colors
  readonly property color tint: {
    var s = Commons.Color.popups.background
    var c = Tint.pick(wash.artColors, { r: s.r, g: s.g, b: s.b })
    return c ? Qt.rgba(c.r, c.g, c.b, 1) : Commons.Color.accent
  }
  // Measured where the wash is strongest.
  readonly property real dim: {
    var u = Qt.tint(wash.surface, Qt.alpha(wash.tint, wash.topAlpha)), t = wash.textColor
    return Tint.washDim({ r: u.r, g: u.g, b: u.b }, { r: t.r, g: t.g, b: t.b })
  }

  // Outside the faded shape: a Canvas that is not visible never paints.
  ArtTint {
    id: reader
    source: wash.colors.length > 0 ? "" : wash.source
  }

  Shape {
    preferredRendererType: Shape.CurveRenderer
    opacity: wash.shown && wash.artColors.length > 0 ? 1 : 0
    visible: opacity > 0.01
    Behavior on opacity { NumberAnimation { duration: Commons.Style.duration(240) } }

    ShapePath {
      strokeWidth: -1
      fillGradient: LinearGradient {
        x1: 0; y1: 0; x2: 0; y2: wash.height
        GradientStop { position: 0.0; color: Qt.alpha(wash.tint, wash.topAlpha) }
        GradientStop { position: 1.0; color: Qt.alpha(wash.tint, 0.06) }
      }
      PathSvg { path: wash.path }
    }
    ShapePath {
      strokeWidth: -1
      fillColor: Qt.rgba(0, 0, 0, wash.dim)
      PathSvg { path: wash.dim > 0 ? wash.path : "" }
    }
  }
}
