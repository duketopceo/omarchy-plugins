import QtQuick 6.11
import qs.Commons as Commons
import "Digest.js" as Digest
import "Tokens.js" as Tokens

// Digest (0.8.0 U7): an opt-in AI summary of the Inbox and today's calendar,
// made through bin/island-digest (OpenRouter, daily spend cap, key from
// omaseal). Listed on More while digests are on; promoted to a chip while a
// new digest is unread. States: never made, generating, ready, nothing to
// summarise, key unavailable, cap reached, failed (the previous digest stays).
Item {
  id: page

  property var island: null
  property int maxRows: 0

  readonly property int gap: Commons.Style.spacing.lg
  readonly property int rowH: Commons.Style.spacing.controlHeight
  readonly property var reply: page.island ? page.island.digestReply : null
  readonly property var last: page.island ? page.island.digestLast : null
  readonly property string st: Digest.state(page.reply, page.island ? page.island.digestRunning : false)
  readonly property bool showText: page.last !== null && page.st !== "generating"

  function count() { return 0 }
  // The status line under the plate (a failed run keeps the previous text). Its
  // room is always committed: a run can fail while the card is already open.
  readonly property int statusH: Math.ceil(Commons.Style.font.bodySmall * 1.9)
  function heightFor(n) { return page.rowH + page.gap + Tokens.tileHeight(4) + page.gap + page.statusH }

  Column {
    anchors.fill: parent
    spacing: page.gap

    Item {
      width: parent.width
      height: page.rowH
      Txt {
        kind: "headline"
        anchors.left: parent.left
        anchors.verticalCenter: parent.verticalCenter
        text: "Digest"
      }
      Txt {
        kind: "caption"
        anchors.right: makeBtn.left
        anchors.rightMargin: Commons.Style.spacing.md
        anchors.verticalCenter: parent.verticalCenter
        visible: page.island !== null && page.island.digestAt > 0
        text: page.island ? "Made " + Qt.formatTime(new Date(page.island.digestAt), Qt.locale().timeFormat(Locale.ShortFormat)) : ""
      }
      ActivityButton {
        id: makeBtn
        anchors.right: parent.right
        anchors.verticalCenter: parent.verticalCenter
        label: page.st === "generating" ? "Making..." : "Make digest"
        hint: "Summarise the Inbox and today's calendar (uses OpenRouter)"
        available: page.st !== "generating"
        onClicked: if (page.island) page.island.makeDigest()
      }
    }

    Plate {
      width: parent.width
      height: Tokens.tileHeight(4)
      Txt {
        anchors.fill: parent
        anchors.margins: Commons.Style.spacing.lg
        wrap: true
        maximumLineCount: 6
        text: page.showText ? String(page.last.text || "") : Digest.message(page.st)
        muted: !page.showText
      }
    }

    Txt {
      kind: "caption"
      width: parent.width
      height: page.statusH
      visible: page.showText && page.st !== "ready"
      text: Digest.message(page.st)
    }
  }
}
