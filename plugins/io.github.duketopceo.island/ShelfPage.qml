import QtQuick 6.11
import qs.Commons as Commons
import "Glyphs.js" as Glyphs
import "Motion.js" as Motion
import "Presentation.js" as Presentation
import "Tokens.js" as Tokens

// Shelf: the files dropped on the pill, newest first. Four rows show at once
// and the rest scroll inside the card's fixed height. Each row is the file name
// over its folder, with open, show in folder, copy path and remove. The shelf
// holds references only; it empties itself after an hour (Shelf.js). Empty, the
// empty state.
Item {
  id: page

  property var island: null
  property int maxRows: 0

  readonly property int cap: 4
  readonly property int gap: Commons.Style.spacing.lg
  readonly property int rowH: Tokens.tileHeight(2)
  readonly property var rows: page.island ? page.island.shelfRows : []

  function count() { return Presentation.reservedRows(page.rows.length, page.cap) }
  function heightFor(n) {
    return Presentation.listHeight({ rows: n, rowH: page.rowH, gap: page.gap,
      empty: page.rows.length === 0, noteH: Tokens.tileHeight(3) })
  }

  // One wheel notch moves one row.
  readonly property int rowStep: page.rowH + page.gap
  property real wheelPart: 0
  readonly property real maxScroll: Math.max(0, flick.contentHeight - flick.height)
  onVisibleChanged: if (page.visible) { wheelAnim.stop(); page.wheelPart = 0; flick.contentY = 0 }
  // Removed or expired rows must not leave the list scrolled past its end.
  onMaxScrollChanged: if (flick.contentY > page.maxScroll) { wheelAnim.stop(); flick.contentY = page.maxScroll }

  Flickable {
    id: flick
    anchors.fill: parent
    visible: page.rows.length > 0
    clip: true
    contentWidth: width
    contentHeight: list.height
    boundsBehavior: Flickable.StopAtBounds
    flickableDirection: Flickable.VerticalFlick

    WheelHandler {
      acceptedDevices: PointerDevice.Mouse | PointerDevice.TouchPad
      onWheel: function(event) {
        // Touchpads report pixel deltas: follow them 1:1, no easing.
        if (event.pixelDelta.y !== 0) {
          wheelAnim.stop()
          flick.contentY = Math.max(0, Math.min(page.maxScroll, flick.contentY - event.pixelDelta.y))
          return
        }
        // 120 is one notch; a high-resolution wheel sends it in small parts.
        page.wheelPart += event.angleDelta.y
        var notches = page.wheelPart > 0 ? Math.floor(page.wheelPart / 120) : Math.ceil(page.wheelPart / 120)
        if (notches === 0) return
        page.wheelPart -= notches * 120
        var base = wheelAnim.running ? wheelAnim.to : flick.contentY
        var to = Math.max(0, Math.min(page.maxScroll, base - notches * page.rowStep))
        wheelAnim.stop()
        wheelAnim.from = flick.contentY
        wheelAnim.to = to
        wheelAnim.start()
      }
    }

    NumberAnimation {
      id: wheelAnim
      target: flick
      property: "contentY"
      duration: Commons.Style.duration(Motion.SNAP_MS)
      easing.type: Easing.OutCubic
    }

    Column {
      id: list
      width: flick.width
      // Room for the scroll mark beside the rows when the list is longer than the card.
      rightPadding: page.maxScroll > 0 ? Commons.Style.spacing.lg : 0
      // From the row count, so a rebuilt list never collapses the scroll position.
      height: page.rows.length * page.rowStep - page.gap
      spacing: page.gap

      Repeater {
        model: page.rows

        Item {
          id: cell
          required property var modelData
          width: list.width - list.rightPadding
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

            GlyphButton {
              glyph: Glyphs.GLYPHS.open
              hint: "Open"
              onClicked: if (page.island) page.island.shelfOpen(cell.modelData.path)
            }
            GlyphButton {
              glyph: Glyphs.GLYPHS.folder
              hint: "Show in folder"
              onClicked: if (page.island) page.island.shelfShow(cell.modelData.path)
            }
            GlyphButton {
              glyph: Glyphs.GLYPHS.copy
              hint: "Copy path"
              onClicked: if (page.island) page.island.shelfCopy(cell.modelData.path)
            }
            GlyphButton {
              glyph: Glyphs.GLYPHS.cancel
              hint: "Remove"
              onClicked: if (page.island) page.island.shelfRemove(cell.modelData.path)
            }
          }
        }
      }
    }
  }

  // Where the visible rows sit in a list longer than the card.
  Rectangle {
    visible: flick.visible && page.maxScroll > 0
    anchors.right: parent.right
    width: Commons.Style.spacing.xs
    radius: width / 2
    height: Math.round(flick.height * flick.height / Math.max(1, flick.contentHeight))
    y: page.maxScroll > 0 ? Math.round((flick.height - height) * flick.contentY / page.maxScroll) : 0
    color: Commons.Color.muted
  }

  EmptyNote {
    visible: page.rows.length === 0
    width: parent.width
    height: Tokens.tileHeight(3)
    glyph: Glyphs.GLYPHS.folder
    text: "Drop files on the island"
    hint: "Dropped files wait here for an hour"
  }
}
