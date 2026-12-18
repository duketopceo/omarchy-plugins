import QtQuick 6.11
import qs.Commons as Commons
import qs.Ui
import "Glyphs.js" as Glyphs
import "Tokens.js" as Tokens

// Inbox: the notifications the Island received while it owns them, newest
// first, as many as fit the card's fixed height. The header carries the focus
// switch (and "N held" while focus holds notifications) and Clear all. Each
// row is the app and title over the body, with its default action only when
// the sender declared one, and dismiss. Empty, one centered line.
Item {
  id: page

  property var island: null
  property int maxRows: 0

  readonly property int cap: 3
  readonly property int gap: Commons.Style.spacing.lg
  readonly property int rowH: Tokens.tileHeight(2)
  readonly property int headH: Commons.Style.spacing.controlHeight
  readonly property var rows: page.island ? page.island.notifRows : []
  readonly property int held: page.island ? page.island.notifHeld : 0
  readonly property bool focusOn: page.island ? page.island.notifFocus : false

  function count() { return Math.min(page.cap, page.rows.length) }
  function heightFor(n) {
    if (n <= 0) return page.headH + page.gap + Tokens.tileHeight(3)
    return page.headH + page.gap + n * page.rowH + (n - 1) * page.gap
  }

  // One small glyph control with a hover hint.
  component Action: HoverButton {
    id: act
    property string glyph: ""
    filled: true
    width: Commons.Style.spacing.controlHeight
    height: width
    Txt {
      icon: true
      anchors.centerIn: parent
      width: implicitWidth
      text: act.glyph
    }
  }

  Column {
    anchors.fill: parent
    spacing: page.gap

    Item {
      width: parent.width
      height: page.headH

      Toggle {
        id: focusToggle
        anchors.left: parent.left
        anchors.verticalCenter: parent.verticalCenter
        width: Math.round(parent.width * 0.4)
        label: "Focus"
        titleSize: Commons.Style.font.body
        checked: page.focusOn
        foreground: Commons.Color.popups.text
        onClicked: if (page.island) page.island.toggleFocus()
      }

      Txt {
        anchors.left: focusToggle.right
        anchors.leftMargin: Commons.Style.spacing.lg
        anchors.right: clearAll.left
        anchors.rightMargin: Commons.Style.spacing.lg
        anchors.verticalCenter: parent.verticalCenter
        kind: "caption"
        visible: page.held > 0
        text: page.held + " held"
      }

      HoverButton {
        id: clearAll
        anchors.right: parent.right
        anchors.verticalCenter: parent.verticalCenter
        width: clearLabel.implicitWidth + Commons.Style.spacing.xxl * 2
        height: page.headH
        filled: true
        hint: "Clear all"
        enabled: page.rows.length > 0
        onClicked: if (page.island) page.island.notifClear()

        Txt {
          id: clearLabel
          anchors.centerIn: parent
          width: implicitWidth
          kind: "label"
          text: "Clear all"
        }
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

          Txt { width: parent.width; text: cell.modelData.title !== "" ? cell.modelData.title : cell.modelData.appName }
          Txt {
            width: parent.width
            kind: "caption"
            text: cell.modelData.title !== "" && cell.modelData.body === "" ? cell.modelData.appName
                  : (cell.modelData.body !== "" ? cell.modelData.appName + " · " + cell.modelData.body : "")
          }
        }

        Row {
          id: actions
          anchors.right: parent.right
          anchors.rightMargin: Commons.Style.spacing.lg
          anchors.verticalCenter: parent.verticalCenter
          spacing: Commons.Style.spacing.md

          // Only when the sender declared a default action.
          Action {
            visible: cell.modelData.hasDefault === true
            width: visible ? Commons.Style.spacing.controlHeight : 0
            glyph: Glyphs.GLYPHS.open
            hint: "Open"
            onClicked: if (page.island) page.island.notifInvoke(cell.modelData.id)
          }
          Action {
            glyph: Glyphs.GLYPHS.cancel
            hint: "Dismiss"
            onClicked: if (page.island) page.island.notifDismiss(cell.modelData.id)
          }
        }
      }
    }

    EmptyNote {
      visible: page.rows.length === 0
      width: parent.width
      height: Tokens.tileHeight(3)
      glyph: Glyphs.GLYPHS.bell
      text: "No notifications"
      hint: "New ones appear here while the Island owns notifications"
    }
  }
}
