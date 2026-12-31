import QtQuick 6.11
import qs.Commons as Commons
import "Pages.js" as Pages
import "More.js" as More
import "Glyphs.js" as Glyphs
import "Tokens.js" as Tokens

// More: a launcher grid of the pages that are not in the chip row (Shots,
// Messages, Dayflow when detected, and Settings). Each tile is an icon over a
// short name; Messages carries its unread count in a corner badge and Shots a
// dot while there is an unseen screenshot. A live page also shows in the chip
// row while there is room (Pages.js).
Item {
  id: page

  property var island: null
  property var entries: ["settings"]

  signal openPage(string id)

  readonly property int cols: 4
  readonly property int gap: Commons.Style.spacing.lg
  readonly property int tileH: Tokens.tileHeight(2)
  readonly property int iconSize: Tokens.spacing.control

  // Omacontrol joins the grid as the last tile while it is available.
  readonly property bool omacontrol: !!island && island.omacontrolAvailable === true
  readonly property var tiles: page.entries.concat(page.omacontrol ? ["omacontrol"] : []).concat(page.island && page.island.notificationCenterAvailable ? ["notifications"] : [])

  function count() { return page.tiles.length }
  function heightFor(n) {
    var r = Math.ceil(Math.max(1, n) / page.cols)
    return r * page.tileH + (r - 1) * page.gap
  }

  // The badge text for a page: Messages' unread count, "" for none.
  function badge(id) {
    var isl = page.island
    return isl && id === "messages" ? More.badgeText(isl.messages.unread) : ""
  }
  // A dot badge: an unseen screenshot.
  function dotted(id) {
    var isl = page.island
    return !!isl && id === "shots" && isl.pageLive.shots === true
  }

  // Tiles are sized for a full row of four and the grid is centered, so a row
  // of three sits in the middle like a launcher.
  Grid {
    id: grid
    anchors.horizontalCenter: parent.horizontalCenter
    columns: Math.min(page.cols, Math.max(1, page.tiles.length))
    columnSpacing: page.gap
    rowSpacing: page.gap
    readonly property int tileW: Math.floor((page.width - page.gap * (page.cols - 1)) / page.cols)

    Repeater {
      model: page.tiles

      Item {
        id: cell
        required property string modelData
        width: grid.tileW
        height: page.tileH

        Plate {
          id: plate
          anchors.fill: parent
        }

        HoverButton {
          id: item
          anchors.fill: parent
          hint: cell.modelData === "omacontrol" ? "Open Omacontrol settings" : (cell.modelData === "notifications" ? "Open notification history" : "Open " + Pages.label(cell.modelData))
          radius: plate.radius
          onClicked: {
            if (cell.modelData === "omacontrol") page.island.openOmacontrol("open")
            else if (cell.modelData === "notifications") page.island.openNotificationCenter()
            else page.openPage(cell.modelData)
          }

          Rectangle {
            id: disc
            width: page.iconSize
            height: width
            radius: width / 2
            anchors.horizontalCenter: parent.horizontalCenter
            anchors.top: parent.top
            anchors.topMargin: Commons.Style.spacing.sm
            color: Qt.alpha(Commons.Color.popups.text, Commons.Style.normalFillAlpha)

            Txt {
              icon: true
              anchors.centerIn: parent
              width: implicitWidth
              font.pixelSize: Commons.Style.font.iconLarge
              text: Glyphs.pageGlyph(cell.modelData)
            }

            CountBadge {
              id: countBadge
              visible: page.badge(cell.modelData) !== "" || page.dotted(cell.modelData)
              text: page.badge(cell.modelData)
              x: parent.width - width * 0.7
              y: -height * 0.3
            }
          }

          Txt {
            anchors.horizontalCenter: parent.horizontalCenter
            anchors.top: disc.bottom
            anchors.topMargin: Commons.Style.spacing.sm
            width: Math.min(implicitWidth, parent.width - Commons.Style.spacing.xxl * 2)
            horizontalAlignment: Text.AlignHCenter
            text: cell.modelData === "omacontrol" ? "Omacontrol" : (cell.modelData === "notifications" ? "Notifications" : Pages.label(cell.modelData))
          }
        }
      }
    }
  }
}
