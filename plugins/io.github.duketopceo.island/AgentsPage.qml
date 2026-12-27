import QtQuick 6.11
import Quickshell
import qs.Commons as Commons
import "Agents.js" as Agents
import "Steps.js" as Steps
import "Glyphs.js" as Glyphs
import "Tokens.js" as Tokens

// Agents: herdr and Claude Code sessions as a grid of tiles, the ones that
// need Luke first (Agents.js orders and collapses them). Each tile shows the
// app's icon (a lettered circle when the theme has none), the session name,
// its host, and one status mark: a solid urgent dot for needs-you, a pulsing
// accent dot for working, a check for done, a dim dot for idle. Clicking a
// tile with a window focuses its terminal through Hyprland (and herdr's own
// terminal focus for herdr sessions). Permission prompts are answered on the
// card itself (PermissionView), not on this page.
//
// Steps (R5): a Claude session's tile shows its newest step ("Runs pytest") in
// place of the caption, and the lead session (the first row that has steps, so
// the one that needs you first) lists up to four in a strip under the grid.
// Every step line goes through Steps.lines(), which redacts what the helper
// read from a step file; Steps off in Settings leaves no step lines at all.
Item {
  id: page

  property var island: null
  property int maxRows: 0

  readonly property int cols: 3
  readonly property int cap: 6
  readonly property int gap: Commons.Style.spacing.lg
  readonly property int tileH: Tokens.tileHeight(2)
  readonly property int headerH: Commons.Style.space(22)
  readonly property var rows: page.island ? page.island.agentRows : []
  readonly property var pills: Agents.pills(page.rows)
  readonly property int stripLines: 4
  readonly property int lineH: Commons.Style.space(16)
  readonly property int stripH: Commons.Style.spacing.xxl * 2 + (page.stripLines + 1) * page.lineH
  // The row whose steps fill the strip: the first with two or more (one is already on its tile).
  readonly property var lead: {
    for (var i = 0; i < page.rows.length; i++) if (Steps.lines(page.rows[i].steps).length > 1) return page.rows[i]
    return null
  }
  readonly property var leadLines: page.lead ? Steps.lines(page.lead.steps) : []

  // Keyed on session ids, reassigned only when the set or order changes, so
  // a poll does not rebuild a tile under a click. "" is the "+N idle" tile.
  property var keys: []
  property var more: null
  onRowsChanged: {
    var lay = Agents.tiles(page.rows, page.cap)
    var k = []
    for (var i = 0; i < lay.tiles.length; i++) k.push(lay.tiles[i].key)
    if (lay.more) k.push("")
    if (k.join(",") !== page.keys.join(",")) page.keys = k
    page.more = lay.more
  }
  function rowFor(key) {
    for (var i = 0; i < page.rows.length; i++) if (page.rows[i].key === key) return page.rows[i]
    return null
  }

  // The card's size is fixed while open, so the strip's room is kept for any
  // session whose steps could still arrive.
  readonly property bool stripRoom: page.lead !== null
    || Agents.mayShowSteps(page.rows, page.island !== null && page.island.settings.steps === true)

  function count() { return page.keys.length }
  function heightFor(n) {
    if (n <= 0) return Tokens.tileHeight(3)
    var r = Math.ceil(n / page.cols)
    return page.headerH + page.gap + r * page.tileH + (r - 1) * page.gap + (page.stripRoom ? page.gap + page.stripH : 0)
  }

  // The app's icon: the icon theme, else Omarchy's agent mark (a file looked
  // up at run time), else a lettered circle.
  component AgentIcon: Item {
    id: icon
    property string app: ""
    property string letter: ""
    readonly property string themeSrc: {
      var names = Agents.iconNames(icon.app)
      for (var i = 0; i < names.length; i++) {
        var p = Quickshell.iconPath(names[i], true)
        if (p) return p
      }
      return ""
    }
    readonly property var assets: {
      var c = Commons.Color.popups.background
      return Agents.assetCandidates(icon.app, Agents.isLight(c.r, c.g, c.b))
    }
    // Which asset candidate is being tried; a load error moves to the next.
    property int tryIdx: 0
    onAssetsChanged: icon.tryIdx = 0
    readonly property string src: icon.themeSrc !== "" ? icon.themeSrc
                                 : (icon.tryIdx < icon.assets.length ? icon.assets[icon.tryIdx] : "")
    readonly property bool ready: icon.src !== "" && img.status !== Image.Error

    Image {
      id: img
      visible: icon.ready
      anchors.fill: parent
      source: icon.src
      sourceSize.width: width * 2
      sourceSize.height: height * 2
      fillMode: Image.PreserveAspectFit
      smooth: true
      asynchronous: true
      onStatusChanged: if (img.status === Image.Error && icon.themeSrc === "") icon.tryIdx++
    }
    Rectangle {
      visible: !icon.ready
      anchors.fill: parent
      radius: width / 2
      color: Qt.alpha(Commons.Color.popups.text, 0.12)
      Txt {
        anchors.centerIn: parent
        width: implicitWidth
        font.bold: true
        text: icon.letter
      }
    }
  }

  // One status mark, top right of a tile.
  component Mark: Item {
    id: mark
    property string status: "idle"
    property bool shown: true
    width: Commons.Style.space(14)
    height: width

    Rectangle {
      id: dot
      visible: mark.status !== "done"
      anchors.centerIn: parent
      width: mark.status === "idle" ? Commons.Style.spacing.lg : Commons.Style.spacing.xl
      height: width
      radius: width / 2
      color: mark.status === "needs" ? Commons.Color.urgent
           : (mark.status === "working" ? Commons.Color.accent : Qt.alpha(Commons.Color.popups.text, 0.3))

      SequentialAnimation on opacity {
        running: mark.status === "working" && mark.shown && Commons.Style.duration(800) > 0
        loops: Animation.Infinite
        NumberAnimation { to: 0.35; duration: Commons.Style.duration(800); easing.type: Easing.InOutSine }
        NumberAnimation { to: 1; duration: Commons.Style.duration(800); easing.type: Easing.InOutSine }
        onStopped: dot.opacity = 1
      }
    }
    Txt {
      visible: mark.status === "done"
      anchors.centerIn: parent
      icon: true
      width: implicitWidth
      text: Glyphs.GLYPHS.check
    }
  }

  Column {
    width: parent.width
    spacing: page.gap
    visible: page.keys.length > 0

    Row {
      id: header
      height: page.headerH
      spacing: Commons.Style.spacing.md

      Repeater {
        model: page.pills

        Tag {
          required property var modelData
          text: modelData.label
          mark: modelData.status === "done" ? "check" : "dot"
          tone: modelData.status === "needs" ? Commons.Color.urgent : Commons.Color.accent
        }
      }
      Tag {
        visible: page.pills.length === 0
        dim: true
        tone: Commons.Color.muted
        text: page.rows.length + (page.rows.length === 1 ? " idle agent" : " idle agents")
      }
    }

    Grid {
      id: grid
      columns: page.cols
      columnSpacing: page.gap
      rowSpacing: page.gap
      readonly property int tileW: Math.floor((page.width - page.gap * (page.cols - 1)) / page.cols)

      Repeater {
        model: page.keys.slice(0, Math.max(0, page.maxRows))

        Item {
          id: cell
          required property string modelData
          readonly property bool isMore: cell.modelData === ""
          readonly property var row: cell.isMore ? null : page.rowFor(cell.modelData)
          readonly property string status: cell.row ? cell.row.status : "idle"
          width: grid.tileW
          height: page.tileH

          Plate {
            id: plate
            anchors.fill: parent
          }

          // Only a tile with a window or terminal to focus is a button; the
          // others are display-only and have no hover, cursor or hint.
          HoverButton {
            anchors.fill: parent
            z: 1
            visible: cell.row !== null && cell.row.focusable
            hint: cell.row && cell.row.status === "needs" ? "Needs you. Focus this session" : "Focus this session's terminal"
            radius: plate.radius
            onClicked: if (page.island && cell.row) page.island.focusAgent(cell.row)
          }

          Item {
            id: item
            anchors.fill: parent

            // ---- an agent ----
            AgentIcon {
              id: appIcon
              visible: !cell.isMore
              x: Commons.Style.spacing.xxl
              anchors.verticalCenter: parent.verticalCenter
              width: Commons.Style.space(32)
              height: width
              app: cell.row ? cell.row.appKey : ""
              letter: cell.row ? Agents.initial(cell.row.app) : ""
            }
            Column {
              visible: !cell.isMore
              anchors.left: appIcon.right
              anchors.leftMargin: Commons.Style.spacing.xl
              anchors.right: parent.right
              anchors.rightMargin: Commons.Style.spacing.xxl + Commons.Style.space(14)
              anchors.verticalCenter: parent.verticalCenter
              spacing: Commons.Style.spacing.xxs

              Txt {
                width: parent.width
                kind: "title"
                muted: cell.status === "idle"
                text: cell.row ? cell.row.title : ""
              }
              Txt {
                width: parent.width
                kind: "caption"
                readonly property var stepLines: cell.row ? Steps.lines(cell.row.steps, 1) : []
                text: cell.row ? (cell.row.statusLabel === "status unknown" ? "Status unknown" : (stepLines.length > 0 ? stepLines[0] : (cell.row.host !== "" && cell.row.host !== cell.row.title ? cell.row.host : cell.row.app))) : ""
              }
            }
            Mark {
              visible: !cell.isMore && cell.status !== "unknown"
              status: cell.status
              shown: page.visible
              anchors.right: parent.right
              anchors.rightMargin: Commons.Style.spacing.xl
              anchors.top: parent.top
              anchors.topMargin: Commons.Style.spacing.xl
            }

            // ---- the "+N idle" tile ----
            Txt {
              visible: cell.isMore
              anchors.centerIn: parent
              width: implicitWidth
              kind: "title"
              muted: true
              text: page.more ? page.more.label : ""
            }
          }
        }
      }
    }

    // The lead session's recent steps, newest first.
    Item {
      id: strip
      visible: page.lead !== null
      width: parent.width
      height: page.stripH

      Plate { anchors.fill: parent }
      Column {
        anchors.fill: parent
        anchors.margins: Commons.Style.spacing.xxl
        spacing: 0

        Txt {
          width: parent.width
          height: page.lineH
          kind: "caption"
          text: page.lead ? page.lead.title : ""
        }
        Repeater {
          model: page.leadLines
          Txt {
            required property string modelData
            width: parent.width
            height: page.lineH
            text: modelData
          }
        }
      }
    }
  }

  EmptyNote {
    visible: page.keys.length === 0
    width: parent.width
    height: Tokens.tileHeight(3)
    glyph: Glyphs.GLYPHS.cpu
    text: "No agent sessions"
    hint: "Claude Code and herdr sessions show here"
  }
}
