import QtQuick 6.11
import qs.Commons as Commons

// An inset-grouped section (U8, KTD10): an optional caption header over one
// rounded plate, with a hairline between the child rows. Rows span the plate's
// width and place their own content `inset` from the edges, where the hairlines
// start. Rows stack with no gap, so the section is as tall as its rows plus the
// header.
Item {
  id: section

  property string header: ""
  readonly property int inset: Commons.Style.space(16)
  default property alias rows: body.data

  // The top of every shown row after the first.
  readonly property var breaks: {
    var out = [], seen = false
    for (var i = 0; i < body.children.length; i++) {
      var c = body.children[i]
      if (!c.visible || c.height <= 0) continue
      if (seen) out.push(c.y)
      seen = true
    }
    return out
  }

  implicitHeight: plate.y + body.height

  Txt {
    id: title
    visible: section.header !== ""
    x: section.inset
    width: section.width - section.inset * 2
    kind: "caption"
    text: section.header
  }

  Plate {
    id: plate
    y: title.visible ? title.implicitHeight + Commons.Style.spacing.sm : 0
    width: section.width
    height: body.height

    Column {
      id: body
      width: parent.width
    }

    Repeater {
      model: section.breaks

      Rectangle {
        required property var modelData
        x: section.inset
        y: modelData
        width: plate.width - section.inset
        height: 1
        color: Qt.alpha(Commons.Color.popups.border, Commons.Style.selectedFillAlpha)
      }
    }
  }
}
