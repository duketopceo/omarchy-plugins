import QtQuick 6.11
import qs.Commons as Commons
import "Glyphs.js" as Glyphs

// Shelf: the files dropped on the pill, newest first, as many as fit the
// card's fixed height. Each row is the file name over its folder, with open,
// show in folder, copy path and remove. The shelf holds references only; it
// empties itself after an hour (Shelf.js). Empty, one centered line.
Item {
  id: page

  property var island: null
  property int maxRows: 0

  readonly property int cap: 4
  readonly property int gap: Commons.Style.spacing.lg
  readonly property int rowH: Commons.Style.space(40)
  readonly property int headH: Commons.Style.spacing.controlHeight
  readonly property var rows: page.island ? page.island.shelfRows : []

  function count() { return Math.min(page.cap, page.rows.length) }
  function heightFor(n) {
    if (n <= 0) return page.headH + page.gap
    return page.headH + page.gap + n * page.rowH + (n - 1) * page.gap
  }

  // One small glyph control with a hover hint.
  component Action: HoverButton {
    id: act
    property string glyph: ""
    width: page.rowH - Commons.Style.spacing.lg
    height: width
    radius: width / 2
    Txt {
      icon: true
      anchors.centerIn: parent
      width: implicitWidth
      text: act.glyph
    }
  }

  Column {
    width: parent.width
    spacing: page.gap
    visible: page.rows.length > 0

    Item {
      width: parent.width
      height: page.headH

      Txt {
        anchors.left: parent.left
        anchors.right: parent.right
        anchors.verticalCenter: parent.verticalCenter
        kind: "caption"
        text: page.rows.length + (page.rows.length === 1 ? " file" : " files") + " on the shelf"
      }
    }

    Repeater {
      model: page.rows.slice(0, Math.max(0, page.maxRows))

      Item {
        id: cell
        required property var modelData
        width: parent.width
        height: page.rowH

        Plate {
          anchors.fill: parent
        }

        Column {
          anchors.left: parent.left
          anchors.leftMargin: Commons.Style.spacing.xl
          anchors.right: actions.left
          anchors.rightMargin: Commons.Style.spacing.lg
          anchors.verticalCenter: parent.verticalCenter

          Txt { width: parent.width; text: cell.modelData.name }
          Txt { width: parent.width; kind: "caption"; text: cell.modelData.dir }
        }

        Row {
          id: actions
          anchors.right: parent.right
          anchors.rightMargin: Commons.Style.spacing.lg
          anchors.verticalCenter: parent.verticalCenter
          spacing: Commons.Style.spacing.md

          Action {
            glyph: Glyphs.GLYPHS.open
            hint: "Open"
            onClicked: if (page.island) page.island.shelfOpen(cell.modelData.path)
          }
          Action {
            glyph: Glyphs.GLYPHS.folder
            hint: "Show in folder"
            onClicked: if (page.island) page.island.shelfShow(cell.modelData.path)
          }
          Action {
            glyph: Glyphs.GLYPHS.copy
            hint: "Copy path"
            onClicked: if (page.island) page.island.shelfCopy(cell.modelData.path)
          }
          Action {
            glyph: Glyphs.GLYPHS.cancel
            hint: "Remove"
            onClicked: if (page.island) page.island.shelfRemove(cell.modelData.path)
          }
        }
      }
    }
  }

  EmptyNote {
    visible: page.rows.length === 0
    width: parent.width
    height: page.headH + page.gap
    text: "Drop files on the island"
  }
}
