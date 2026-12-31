import QtQuick 6.11
import qs.Commons as Commons

// A page's empty or source-unavailable state (DESIGN.md "Empty state"): an
// optional glyph, a title and a muted hint, centered in the area the parent
// gives it. Every page uses this, so empty reads the same everywhere. With only
// `text` set it is the single muted caption line.
Item {
  id: note

  property string text: ""
  property string glyph: ""
  property string hint: ""

  Column {
    anchors.centerIn: parent
    width: parent.width
    spacing: Commons.Style.spacing.sm

    Txt {
      visible: note.glyph !== ""
      width: parent.width
      horizontalAlignment: Text.AlignHCenter
      icon: true
      kind: "caption"
      font.pixelSize: Commons.Style.font.iconLarge
      text: note.glyph
    }
    Txt {
      width: parent.width
      horizontalAlignment: Text.AlignHCenter
      kind: note.glyph !== "" ? "body" : "caption"
      text: note.text
    }
    Txt {
      visible: note.hint !== ""
      width: parent.width
      horizontalAlignment: Text.AlignHCenter
      kind: "caption"
      text: note.hint
    }
  }
}
