import QtQuick 6.11
import qs.Commons as Commons
import "Tokens.js" as Tokens

// The card's type roles (DESIGN.md "Type scale"; sizes, weights and colours come
// from Tokens.typeRoles, never from here).
//   largeTitle  a page's one big headline figure or word
//   headline    a section or hero heading, semibold
//   display  one big number per tile (a ring's percentage)
//   title    a page's title line, a track title
//   body     names and values
//   label    body size, semibold: section headers, button and chip text
//   caption  body size, secondary colour: summaries, tile captions
//   pill, pillCaption   the compact pill's smaller sizes only
// Secondary text is never an opacity-dimmed foreground: caption ink is
// Color.muted when it reads on the surface, else the text colour blended toward
// the surface just far enough to (Tokens.captionColor), computed per instance and
// re-evaluated when the theme changes. `muted` gives any role the caption ink (muted chats, disabled rows).
// `numeric` turns on tabular figures so a changing number does not jiggle.
// One line by default, elided; set `wrap` for a wrapped note. The typeface
// comes from Face.qml (Fonts.js), never from here.
Face {
  id: t

  property string kind: "body"
  property bool muted: false
  property bool wrap: false
  property bool numeric: false

  readonly property var role: Tokens.typeRoles[t.kind] || Tokens.typeRoles.body
  readonly property color captionInk: {
    var m = Commons.Color.muted, x = Commons.Color.popups.text, s = Commons.Color.popups.background
    var c = Tokens.captionColor([m.r, m.g, m.b], [x.r, x.g, x.b], [s.r, s.g, s.b])
    return Qt.rgba(c[0], c[1], c[2], 1)
  }

  textFormat: Text.PlainText
  color: t.muted || t.role.colour === "muted" ? t.captionInk : Commons.Color.popups.text
  font.pixelSize: Commons.Style.font[t.role.font]
  font.weight: t.role.weight === "bold" ? Font.Bold : (t.role.weight === "semibold" ? Font.DemiBold : Font.Normal)
  font.features: t.numeric ? { "tnum": 1 } : ({})
  elide: t.wrap ? Text.ElideNone : Text.ElideRight
  wrapMode: t.wrap ? Text.WordWrap : Text.NoWrap
  maximumLineCount: t.wrap ? 3 : 1
}
