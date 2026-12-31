import QtQuick 6.11
import QtQuick.Shapes
import qs.Commons as Commons
import "Shape.js" as Outline
import "Tint.js" as Tint
import "Tokens.js" as Tokens

// The album-art colour wash (KTD6), shared by the Home media hero and the open
// Music card: the art's colour, strongest at the top, plus a black dim when the
// text or caption ink over it would fall under 4.5:1. It draws nothing until art
// colours were read, never the bare theme accent, and nothing when black cannot
// restore that contrast.
Item {
  id: wash

  // The track art's URL, as ArtTint takes it.
  property string source: ""
  // Whether the caller wants the wash now.
  property bool shown: true
  // What is painted under the wash (with its alpha, under glass), and the inks
  // that must read over it.
  property color surface: Commons.Color.popups.background
  property real surfaceAlpha: 1
  property color textColor: Commons.Color.popups.text
  // Txt.qml's caption ink.
  readonly property color captionColor: {
    var m = Commons.Color.muted, x = Commons.Color.popups.text, s = Commons.Color.popups.background
    var c = Tokens.captionColor([m.r, m.g, m.b], [x.r, x.g, x.b], [s.r, s.g, s.b])
    return Qt.rgba(c[0], c[1], c[2], 1)
  }
  // The outline to fill: a rounded rect of this item, unless the caller has its own.
  property real radius: 0
  property string path: Outline.svg(Outline.build(wash.width, wash.height, wash.radius, 0, false).fill)

  readonly property real topAlpha: 0.26
  readonly property real bottomAlpha: 0.06
  // Art colours read by the caller (the window's own ArtTint), so the same art
  // is not decoded twice; empty, the wash reads `source` itself (Home).
  property var colors: []
  readonly property var artColors: wash.colors.length > 0 ? wash.colors : reader.colors
  readonly property color tint: {
    var s = Commons.Color.popups.background
    var c = Tint.pick(wash.artColors, { r: s.r, g: s.g, b: s.b })
    return c ? Qt.rgba(c.r, c.g, c.b, 1) : Commons.Color.accent
  }
  // Measured at both ends of the gradient, on the composited body. Negative:
  // no dim can help, so the wash stays off.
  readonly property real dim: {
    var s = wash.surface, t = wash.textColor, c = wash.captionColor
    var ink = { r: t.r, g: t.g, b: t.b }
    var b = Tint.behind({ r: s.r, g: s.g, b: s.b }, wash.surfaceAlpha, ink)
    var base = Qt.rgba(b.r, b.g, b.b, 1)
    var top = Qt.tint(base, Qt.alpha(wash.tint, wash.topAlpha))
    var bottom = Qt.tint(base, Qt.alpha(wash.tint, wash.bottomAlpha))
    return Tint.washDimStops([{ r: top.r, g: top.g, b: top.b }, { r: bottom.r, g: bottom.g, b: bottom.b }],
                             [ink, { r: c.r, g: c.g, b: c.b }])
  }

  // Outside the faded shape: a Canvas that is not visible never paints.
  ArtTint {
    id: reader
    source: wash.colors.length > 0 ? "" : wash.source
  }

  Shape {
    preferredRendererType: Shape.CurveRenderer
    opacity: wash.shown && wash.artColors.length > 0 && wash.dim >= 0 ? 1 : 0
    visible: opacity > 0.01
    Behavior on opacity { NumberAnimation { duration: Commons.Style.duration(240) } }

    ShapePath {
      strokeWidth: -1
      fillGradient: LinearGradient {
        x1: 0; y1: 0; x2: 0; y2: wash.height
        GradientStop { position: 0.0; color: Qt.alpha(wash.tint, wash.topAlpha) }
        GradientStop { position: 1.0; color: Qt.alpha(wash.tint, wash.bottomAlpha) }
      }
      PathSvg { path: wash.path }
    }
    ShapePath {
      strokeWidth: -1
      fillColor: Qt.rgba(0, 0, 0, Math.max(0, wash.dim))
      PathSvg { path: wash.dim > 0 ? wash.path : "" }
    }
  }
}
