import QtQuick 6.11
import Quickshell.Widgets
import qs.Commons as Commons
import "Glyphs.js" as Glyphs
import "Tokens.js" as Tokens
import "Geom.js" as Geom

// Shots: the captioned screenshots as a grid of rounded thumbnails, newest
// first, as many as fit the card's fixed height (two rows of four). Each
// thumbnail is decoded small and asynchronously; clicking one opens the
// picture through the root's openShot(), which re-checks the name. The caption
// is the hover hint. With none, the empty state.
Item {
  id: page

  property var island: null
  property int maxRows: 0

  readonly property int cols: 4
  readonly property int cap: 8
  readonly property int gap: Commons.Style.spacing.lg
  readonly property int tileH: Tokens.tileHeight(3)
  readonly property var rows: page.island ? page.island.shotRows : []

  function count() { return Math.min(page.cap, page.rows.length) }
  function heightFor(n) {
    if (n <= 0) return Tokens.tileHeight(3)
    var r = Math.ceil(n / page.cols)
    return r * page.tileH + (r - 1) * page.gap
  }

  Column {
    width: parent.width
    spacing: page.gap
    visible: page.rows.length > 0

    Grid {
      id: grid
      columns: page.cols
      columnSpacing: page.gap
      rowSpacing: page.gap
      readonly property int tileW: Math.floor((page.width - page.gap * (page.cols - 1)) / page.cols)

      Repeater {
        model: page.rows.slice(0, Math.max(0, page.maxRows))

        Item {
          id: cell
          required property var modelData
          width: grid.tileW
          height: page.tileH

          ClippingRectangle {
            id: frame
            anchors.fill: parent
            radius: Tokens.plateRadius(Tokens.radius(Geom.CARD_H), Commons.Style.spacing.huge)
            color: Qt.alpha(Commons.Color.popups.text, Commons.Style.normalFillAlpha)

            Image {
              anchors.fill: parent
              source: page.island ? page.island.shotUrl(cell.modelData.name) : ""
              asynchronous: true
              cache: true
              fillMode: Image.PreserveAspectCrop
              sourceSize.width: 320
              sourceSize.height: 200
              opacity: status === Image.Ready ? 1 : 0
              Behavior on opacity { NumberAnimation { duration: Commons.Style.duration(160) } }
            }
          }

          HoverButton {
            anchors.fill: parent
            z: 1
            radius: frame.radius
            hint: cell.modelData.label !== "" ? cell.modelData.label : "Open this screenshot"
            onClicked: if (page.island) page.island.openShot(cell.modelData.name)
          }
        }
      }
    }
  }

  EmptyNote {
    visible: page.rows.length === 0
    width: parent.width
    height: Tokens.tileHeight(3)
    glyph: Glyphs.GLYPHS.camera
    text: "No captioned screenshots yet"
    hint: "Take one with the screenshot binds and it appears here"
  }
}
