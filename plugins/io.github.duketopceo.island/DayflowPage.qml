import QtQuick 6.11
import qs.Commons as Commons
import "Glyphs.js" as Glyphs
import "Tokens.js" as Tokens

// Dayflow: a hero row (a recording indicator, the state word, the one action
// that fits the state, and Open Dayflow when its panel is installed) over
// three stat tiles: frames today, last frame as relative time, and storage.
// Blocks pending shows only when there are some. `More.dayflowView` shapes
// the data; the buttons run `dayflow pause|resume` through the root.
Item {
  id: page

  property var island: null
  property int maxRows: 0

  readonly property var view: page.island ? page.island.dayflowView : null
  readonly property int heroH: Tokens.tileHeight(2)
  readonly property int statH: Tokens.tileHeight(3)
  readonly property int rowH: Commons.Style.spacing.controlHeight

  function count() { return page.view ? 1 : 0 }
  function heightFor(n) { return n <= 0 ? Tokens.tileHeight(3) : page.heroH + page.statH }

  // A tile: one big value over a short caption.
  component Stat: Item {
    id: stat
    property string value: ""
    property string caption: ""

    Column {
      anchors.centerIn: parent
      width: parent.width - Commons.Style.spacing.xxl * 2
      spacing: Commons.Style.spacing.md

      Txt {
        width: parent.width
        horizontalAlignment: Text.AlignHCenter
        kind: "display"
        numeric: true
        text: stat.value
      }
      Txt {
        width: parent.width
        horizontalAlignment: Text.AlignHCenter
        kind: "caption"
        text: stat.caption
      }
    }
  }

  // A glyph-and-word button on the hero row.
  component Action: HoverButton {
    id: action
    property string glyph: ""
    property string label: ""
    filled: true
    width: actionRow.implicitWidth + Commons.Style.spacing.huge * 2
    height: page.rowH

    Row {
      id: actionRow
      anchors.centerIn: parent
      spacing: Commons.Style.spacing.lg

      Icon {
        anchors.verticalCenter: parent.verticalCenter
        size: Commons.Style.font.body
        glyph: action.glyph
      }
      Txt {
        anchors.verticalCenter: parent.verticalCenter
        text: action.label
      }
    }
  }

  EmptyNote {
    visible: page.view === null
    width: parent.width
    height: Tokens.tileHeight(3)
    glyph: Glyphs.GLYPHS.clock
    text: "Dayflow did not answer"
    hint: "Open the Dayflow app, then reopen this page"
  }

  Section {
    id: card
    width: parent.width
    visible: page.view !== null

    // ---- hero ----
    Item {
      id: hero
      width: parent.width
      height: page.heroH

      // The indicator: a pulsing dot while recording, a pause glyph while paused.
      Item {
        id: lamp
        width: Commons.Style.space(44)
        height: width
        x: card.inset
        anchors.verticalCenter: parent.verticalCenter
        readonly property bool recording: page.view !== null && page.view.state === "recording"
        readonly property bool paused: page.view !== null && page.view.state === "paused"

        Rectangle {
          id: halo
          anchors.centerIn: parent
          width: parent.width
          height: width
          radius: width / 2
          color: Commons.Color.accent
          opacity: 0
          visible: lamp.recording

          ParallelAnimation {
            running: lamp.recording && page.visible && Commons.Style.duration(1400) > 0
            loops: Animation.Infinite
            NumberAnimation { target: halo; property: "scale"; from: 0.45; to: 1; duration: Commons.Style.duration(1400); easing.type: Easing.OutCubic }
            NumberAnimation { target: halo; property: "opacity"; from: 0.45; to: 0; duration: Commons.Style.duration(1400); easing.type: Easing.OutCubic }
          }
        }
        Rectangle {
          anchors.centerIn: parent
          width: Commons.Style.space(16)
          height: width
          radius: width / 2
          visible: !lamp.paused
          color: lamp.recording ? Commons.Color.accent : Commons.Color.muted
        }
        Icon {
          visible: lamp.paused
          anchors.centerIn: parent
          size: Commons.Style.font.iconLarge
          glyph: Glyphs.GLYPHS.pause
        }
      }

      Column {
        anchors.left: lamp.right
        anchors.leftMargin: Commons.Style.spacing.xxl
        anchors.verticalCenter: parent.verticalCenter
        spacing: Commons.Style.spacing.md

        Txt {
          kind: "headline"
          text: page.view ? page.view.title : ""
        }
        Tag {
          visible: page.view !== null && page.view.pending > 0
          dim: true
          tone: Commons.Color.muted
          text: page.view ? page.view.pending + (page.view.pending === 1 ? " block pending" : " blocks pending") : ""
        }
      }

      Row {
        anchors.right: parent.right
        anchors.rightMargin: card.inset
        anchors.verticalCenter: parent.verticalCenter
        spacing: Commons.Style.spacing.lg

        Action {
          visible: page.view !== null && page.view.action !== ""
          glyph: page.view && page.view.action === "resume" ? Glyphs.GLYPHS.play : Glyphs.GLYPHS.pause
          label: page.view && page.view.action === "resume" ? "Resume" : "Pause"
          hint: page.view && page.view.action === "resume" ? "Resume screen capture" : "Pause screen capture"
          onClicked: if (page.island && page.view) page.island.dayflowAction(page.view.action)
        }
      }
    }

    // ---- stats ----
    Row {
      id: stats
      width: parent.width
      readonly property int tileW: Math.floor(width / 3)

      Stat {
        width: stats.tileW
        height: page.statH
        value: page.view ? page.view.frames : ""
        caption: "frames today"
      }
      Stat {
        width: stats.tileW
        height: page.statH
        value: page.view ? page.view.last : ""
        caption: "last frame"
      }
      Stat {
        width: stats.tileW
        height: page.statH
        value: page.view ? (page.view.storage || "none") : ""
        caption: "storage"
      }
    }
  }
}
