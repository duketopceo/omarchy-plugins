import QtQuick 6.11
import qs.Commons as Commons
import "Activity.js" as Activity
import "Dnd.js" as Dnd
import "Edge.js" as Edge
import "Glyphs.js" as Glyphs
import "Home.js" as Home
import "Motion.js" as Motion

// Home, the page every open starts on. It is live-first (Home.js, KTD6):
//   - one hero: the top live activity in plain priority order (not the card's
//     held slots), else the unread summary, else the idle summary (time, next
//     event, status). A hero change crossfades under the snap preset.
//   - up to three tiles, only for sources that have content: what needs the
//     owner first, then unread, media, up next and the glance. No empty tiles.
//   - the other live activities as compact rows with their primary control
//   - quick actions: Do Not Disturb, mic mute and a 5 minute timer.
// Every hero and tile opens the page named by its action, or does nothing.
// Home never approves or dismisses anything inline (the permission view does).
// Rows past the count committed at open are left out until the card reopens,
// so the height never changes while open (KTD2).
Item {
  id: page

  property var island: null
  property date now: new Date()
  // Rows the window committed to when the card opened.
  property int maxRows: 0

  signal act(string id, string action)
  signal openPage(string id)

  readonly property int maxStrip: 2
  readonly property int rowH: Commons.Style.spacing.controlHeight
  readonly property int gap: Commons.Style.spacing.lg
  readonly property int blockH: Commons.Style.space(100)
  readonly property int tilePad: Commons.Style.spacing.xl
  readonly property int keyH: Commons.Style.space(28)
  readonly property int linkH: Math.ceil(Commons.Style.font.bodySmall * 1.9)

  // The "Join" pill for a meeting link; the call site sets url, island and height.
  component JoinLink: HoverButton {
    id: link
    property string url: ""
    property var island: null
    hint: "Join meeting"
    width: linkText.implicitWidth + Commons.Style.spacing.lg
    radius: height / 2
    onClicked: link.island.joinMeeting(link.url)
    Label { id: linkText; anchors.centerIn: parent; width: implicitWidth; text: "Join"; color: Commons.Color.accent }
  }

  // Plain priority order, no held slots (KTD6).
  readonly property var plain: Activity.layout(page.island ? page.island.activities : [], [], false,
                                                page.island ? page.island.activityClock : 0)
  readonly property var composed: Home.compose({
    layout: page.plain,
    unread: page.island ? page.island.unreadCount : 0,
    agents: page.island ? page.island.agentCounts : null,
    agenda: page.island ? page.island.agenda : [],
    glance: page.island ? page.island.homeGlance : [],
    dayflow: page.island !== null && page.island.pageAvail !== undefined && page.island.pageAvail.dayflow === true
  })
  readonly property var media: page.island ? page.island.mediaActivity : null

  // Keyed on ids, reassigned only when the set or order changes, so a tile, a
  // row and their buttons are not rebuilt mid-click by a ticking timer.
  property var tileKeys: []
  property var rowIds: []
  onComposedChanged: {
    var t = []
    for (var i = 0; i < page.composed.tiles.length; i++) t.push(page.composed.tiles[i].id)
    if (t.join(",") !== page.tileKeys.join(",")) page.tileKeys = t
    var r = []
    for (var j = 0; j < page.composed.rows.length; j++) r.push(String(page.composed.rows[j].id))
    if (r.join(",") !== page.rowIds.join(",")) page.rowIds = r
    page.syncHero()
  }
  function tileFor(key) {
    for (var i = 0; i < page.composed.tiles.length; i++) if (page.composed.tiles[i].id === key) return page.composed.tiles[i]
    return null
  }
  function rowFor(id) {
    for (var i = 0; i < page.composed.rows.length; i++) if (String(page.composed.rows[i].id) === id) return page.composed.rows[i].activity
    return null
  }

  // Hero crossfade: two layers; a new hero kind or id goes to the back layer
  // and the layers swap opacity under the snap preset. The same hero updating
  // (a count, a track position) is written to the front layer in place.
  property bool flip: false
  property string heroKey: ""
  property var heroA: null
  property var heroB: null
  function syncHero() {
    var h = page.composed.hero
    var k = h.kind + ":" + h.id
    if (k !== page.heroKey) { page.heroKey = k; page.flip = !page.flip }
    if (page.flip) page.heroB = h
    else page.heroA = h
  }
  Component.onCompleted: page.syncHero()

  function count() { return Math.min(page.maxStrip, page.rowIds.length) }
  // The tile band shows only if it was counted in the last committed height,
  // so a band appearing while the card is open waits for the next commit
  // instead of pushing the quick-action row out of the card.
  property bool bandCommitted: false
  // The Clipboard section (0.8.0 U5) is committed the same way: the number of
  // rows is fixed at the last commit, so extra clips wait for the next open or
  // page change. Updates within that room, removals included, apply at once.
  property var clipRows: []
  property int clipCap: 0
  readonly property int clipRowH: Commons.Style.space(28)
  function clipHeight(rows) { return rows.length > 0 ? page.gap + page.rowH + rows.length * page.clipRowH : 0 }
  function heightFor(n) {
    page.bandCommitted = page.composed.tiles.length > 0
    page.clipRows = page.island && page.island.clipboardRows ? page.island.clipboardRows : []
    page.clipCap = page.clipRows.length
    var tiles = page.bandCommitted ? page.gap + page.blockH : 0
    return header.implicitHeight + page.gap + page.blockH + tiles + page.clipHeight(page.clipRows)
      + n * (page.rowH + page.gap) + page.gap + page.rowH
  }
  // The clip whose copy-back just answered, and the line its row shows.
  property string copiedFp: ""
  property string copiedText: ""
  Timer { id: copiedReset; interval: 1200; onTriggered: page.copiedFp = "" }
  Connections {
    target: page.island
    // Adopt fresh rows up to the committed room, so removed clips leave at once
    // and indices and fingerprints never go stale after a copy or while open.
    function onClipboardRowsChanged() {
      var rows = page.island && page.island.clipboardRows ? page.island.clipboardRows : []
      page.clipRows = rows.slice(0, page.clipCap)
    }
    function onClipCopyChanged() {
      var c = page.island.clipCopy
      page.copiedFp = c.fp
      page.copiedText = c.ok === true ? "Copied" : (c.stale === true ? "Changed, not copied" : "Couldn't copy")
      copiedReset.restart()
    }
  }

  component Label: Txt {}
  component Caption: Txt { kind: "caption" }

  // One art + title + subtitle line, shared by the media hero and media tile.
  component TrackLine: Item {
    id: track
    property var activity: null
    property int art: Commons.Style.space(44)
    height: art
    ArtImage {
      id: trackArt
      width: track.art
      height: width
      radius: Math.round(width * 0.18)
      source: track.activity ? String(track.activity.art || "") : ""
    }
    Column {
      anchors.left: trackArt.right
      anchors.leftMargin: Commons.Style.spacing.lg
      anchors.right: parent.right
      anchors.verticalCenter: trackArt.verticalCenter
      Label { width: parent.width; kind: "title"; text: track.activity ? (track.activity.card || track.activity.text || "") : "" }
      Caption { width: parent.width; text: track.activity ? (track.activity.subtitle || "") : "" }
    }
  }

  // The hero's content for one layer; `hero` is a Home.js hero item.
  component HeroContent: Item {
    id: hc
    property var hero: null
    readonly property string kind: hc.hero ? hc.hero.kind : ""

    // ---- media ----
    TrackLine {
      visible: hc.kind === "media"
      x: page.tilePad
      anchors.verticalCenter: parent.verticalCenter
      width: parent.width - page.tilePad * 2 - transport.width - page.gap
      activity: hc.kind === "media" ? hc.hero.activity : null
    }
    Row {
      id: transport
      visible: hc.kind === "media"
      anchors.right: parent.right
      anchors.rightMargin: page.tilePad
      anchors.verticalCenter: parent.verticalCenter
      spacing: Commons.Style.spacing.lg
      Repeater {
        model: [
          { action: "previous", flag: "canGoPrevious" },
          { action: "toggle", flag: "canTogglePlaying" },
          { action: "next", flag: "canGoNext" }
        ]
        HoverButton {
          id: key
          required property var modelData
          enabled: page.media !== null && page.media[key.modelData.flag] === true
          hint: Glyphs.controlHint(key.modelData.action, page.media)
          width: page.keyH
          height: page.keyH
          radius: height / 2
          onClicked: page.act("media", key.modelData.action)
          Icon {
            anchors.centerIn: parent
            glyph: Glyphs.controlLabel(key.modelData.action, page.media)
            size: Commons.Style.font.heading
          }
        }
      }
    }

    // ---- idle: weather (the header already shows time and date), next event, status line ----
    // Without weather, the big slot counts what is coming up on the calendar.
    Column {
      visible: hc.kind === "idle"
      x: page.tilePad
      y: page.tilePad
      width: parent.width * 0.4
      readonly property var wx: page.island ? page.island.weather : null
      readonly property int upcoming: page.island && page.island.agenda ? page.island.agenda.length : 0
      Label {
        kind: "largeTitle"
        text: parent.wx ? parent.wx.temp : (parent.upcoming > 0 ? String(parent.upcoming) : "Clear")
      }
      Label {
        width: parent.width
        text: parent.wx ? parent.wx.place
          : (parent.upcoming === 1 ? "event coming up" : (parent.upcoming > 1 ? "events coming up" : "nothing on the calendar"))
      }
    }
    Column {
      id: idleNext
      visible: hc.kind === "idle" && hc.hero.next !== null
      x: parent.width * 0.45
      y: page.tilePad
      width: parent.width * 0.55 - page.tilePad
      spacing: Commons.Style.spacing.sm
      Label {
        width: parent.width
        text: hc.kind === "idle" && hc.hero.next ? "Next: " + hc.hero.next.title + "  " + hc.hero.next.time : ""
      }
      JoinLink {
        visible: hc.kind === "idle" && hc.hero.next !== null && hc.hero.next.url !== ""
        island: page.island
        url: hc.hero && hc.hero.next ? hc.hero.next.url : ""
        height: page.linkH
      }
    }
    Caption {
      visible: hc.kind === "idle"
      anchors.left: parent.left
      anchors.leftMargin: page.tilePad
      anchors.right: parent.right
      anchors.rightMargin: page.tilePad
      anchors.bottom: parent.bottom
      anchors.bottomMargin: page.tilePad
      text: {
        if (hc.kind !== "idle") return ""
        var parts = []
        for (var i = 0; i < hc.hero.glance.length; i++) parts.push(hc.hero.glance[i].label + " " + hc.hero.glance[i].value)
        if (hc.hero.agents !== "") parts.push("Agents: " + hc.hero.agents)
        parts.push(hc.hero.unread > 0 ? "Inbox: " + hc.hero.unread + " unread" : "Inbox: clear")
        return parts.join("   ")
      }
    }

    // ---- agents, unread, other activities ----
    Row {
      visible: hc.kind !== "media" && hc.kind !== "idle"
      x: page.tilePad
      y: page.tilePad
      spacing: Commons.Style.spacing.lg
      Icon { glyph: hc.hero ? hc.hero.glyph : ""; size: Commons.Style.font.heading; anchors.verticalCenter: parent.verticalCenter }
      Label { kind: "title"; text: hc.hero ? hc.hero.title : "" }
    }
    Caption {
      visible: hc.kind !== "media" && hc.kind !== "idle" && hc.hero !== null && hc.hero.detail !== ""
      x: page.tilePad
      y: page.tilePad + Commons.Style.space(36)
      width: parent.width - page.tilePad * 2
      text: hc.hero ? hc.hero.detail : ""
    }
    Caption {
      visible: hc.hero !== null && hc.hero.action !== "" && hc.kind !== "media"
      anchors.right: parent.right
      anchors.rightMargin: page.tilePad
      anchors.bottom: parent.bottom
      anchors.bottomMargin: page.tilePad
      text: hc.hero ? Home.openLabel(hc.hero.action) : ""
    }
  }

  Column {
    width: parent.width
    spacing: page.gap

    HeaderRow {
      id: header
      width: parent.width
      island: page.island
      now: page.now
      showWeather: true
      showStatus: true
      onOpenPage: function(id) { page.openPage(id) }
    }

    // ---- hero ----
    Plate {
      id: hero
      width: parent.width
      height: page.blockH
      strong: true

      // The album art's wash behind a media hero.
      ArtWash {
        anchors.fill: parent
        radius: hero.radius
        source: page.composed.hero.kind === "media" ? String(page.composed.hero.activity.art || "") : ""
        surface: Qt.tint(Commons.Color.popups.background, hero.color)
        shown: page.composed.hero.kind === "media"
        surfaceAlpha: Edge.surfaceAlpha(page.island && page.island.settings ? page.island.settings.glass === true : false, false)
      }

      HoverButton {
        anchors.fill: parent
        radius: hero.radius
        passive: page.composed.hero.action === ""
        hint: page.composed.hero.action === "" ? "" : "Open " + Home.openLabel(page.composed.hero.action)
        onClicked: if (page.composed.hero.action !== "") page.openPage(page.composed.hero.action)
      }
      HeroContent {
        anchors.fill: parent
        hero: page.heroA
        opacity: page.flip ? 0 : 1
        enabled: !page.flip
        Behavior on opacity { NumberAnimation { duration: Commons.Style.duration(Motion.SNAP_MS) } }
      }
      HeroContent {
        anchors.fill: parent
        hero: page.heroB
        opacity: page.flip ? 1 : 0
        enabled: page.flip
        Behavior on opacity { NumberAnimation { duration: Commons.Style.duration(Motion.SNAP_MS) } }
      }
    }

    // ---- tiles (only sources with content) ----
    Row {
      id: tiles
      visible: page.bandCommitted && page.tileKeys.length > 0
      width: parent.width
      height: visible ? page.blockH : 0
      spacing: page.gap
      readonly property int tileW: page.tileKeys.length > 0
        ? Math.floor((width - spacing * (page.tileKeys.length - 1)) / page.tileKeys.length) : 0

      Repeater {
        model: page.tileKeys

        Plate {
          id: tile
          required property string modelData
          readonly property var item: page.tileFor(tile.modelData)
          readonly property string kind: tile.item ? tile.item.kind : ""
          width: tiles.tileW
          height: page.blockH

          HoverButton {
            anchors.fill: parent
            radius: tile.radius
            passive: !tile.item || tile.item.action === ""
            hint: tile.item && tile.item.action !== "" ? "Open " + Home.openLabel(tile.item.action) : ""
            onClicked: if (tile.item && tile.item.action !== "") page.openPage(tile.item.action)
          }

          // unread, agents, permission: caption, then the text
          Column {
            visible: tile.kind === "unread" || tile.kind === "agents" || tile.kind === "permission" || tile.kind === "activity"
            x: page.tilePad; y: page.tilePad
            width: parent.width - page.tilePad * 2
            spacing: Commons.Style.spacing.sm
            Caption { width: parent.width; text: tile.kind === "unread" ? "Inbox" : (tile.kind === "agents" ? "Agents" : "") }
            Label { width: parent.width; kind: "title"; text: tile.item ? (tile.kind === "unread" ? tile.item.detail : tile.item.title) : "" }
            Caption { width: parent.width; text: tile.item && tile.kind === "agents" ? tile.item.detail : "" }
          }

          // media
          TrackLine {
            visible: tile.kind === "media"
            x: page.tilePad
            anchors.verticalCenter: parent.verticalCenter
            width: parent.width - page.tilePad * 2
            activity: tile.kind === "media" ? tile.item.activity : null
          }

          // agenda: the next events, Join on a meeting link
          Column {
            visible: tile.kind === "agenda"
            x: page.tilePad; y: page.tilePad
            width: parent.width - page.tilePad * 2
            spacing: Commons.Style.spacing.sm
            Caption { width: parent.width; text: "Up next" }
            Repeater {
              model: tile.kind === "agenda" ? tile.item.items : []
              Item {
                id: ev
                required property var modelData
                width: parent.width
                height: Math.max(evTime.implicitHeight, join.visible ? join.height : 0)
                Label {
                  id: evTime
                  width: Commons.Style.space(44)
                  anchors.verticalCenter: parent.verticalCenter
                  text: ev.modelData.time
                  color: ev.modelData.live ? Commons.Color.accent : Commons.Color.popups.text
                  numeric: true
                }
                Label {
                  anchors.left: evTime.right
                  anchors.right: join.visible ? join.left : parent.right
                  anchors.rightMargin: join.visible ? Commons.Style.spacing.sm : 0
                  anchors.verticalCenter: parent.verticalCenter
                  text: ev.modelData.title
                }
                JoinLink {
                  id: join
                  visible: ev.modelData.url !== ""
                  island: page.island
                  url: ev.modelData.url
                  anchors.right: parent.right
                  anchors.verticalCenter: parent.verticalCenter
                  height: page.linkH
                }
              }
            }
          }

          // glance: meters
          Column {
            visible: tile.kind === "glance"
            x: page.tilePad; y: page.tilePad
            width: parent.width - page.tilePad * 2
            spacing: Commons.Style.spacing.sm
            Repeater {
              model: tile.kind === "glance" ? tile.item.rows : []
              Column {
                id: g
                required property var modelData
                width: parent.width
                spacing: 2
                Item {
                  width: parent.width
                  height: gLabel.implicitHeight
                  Caption { id: gLabel; text: g.modelData.label }
                  Label {
                    anchors.right: parent.right
                    anchors.verticalCenter: gLabel.verticalCenter
                    text: g.modelData.value
                    numeric: true
                  }
                }
                Rectangle {
                  width: parent.width
                  height: 3
                  radius: 1.5
                  color: Commons.Color.menu.selectedBackground
                  Rectangle {
                    height: parent.height
                    radius: parent.radius
                    width: Math.round(parent.width * Math.max(0, Math.min(1, g.modelData.level)))
                    color: Commons.Color.accent
                  }
                }
              }
            }
          }
        }
      }
    }

    // ---- clipboard (0.8.0 U5): the three newest text clips from CopyQ ----
    Section {
      id: clipSection
      visible: page.clipRows.length > 0
      width: parent.width
      HoverButton {
        width: parent.width
        height: page.rowH
        hint: "Open clipboard history"
        onClicked: if (page.island) page.island.openClipboard()
        Label {
          kind: "headline"
          anchors.left: parent.left
          anchors.leftMargin: clipSection.inset
          anchors.verticalCenter: parent.verticalCenter
          text: "Clipboard"
        }
        Caption {
          anchors.right: parent.right
          anchors.rightMargin: clipSection.inset
          anchors.verticalCenter: parent.verticalCenter
          text: "Open"
        }
      }
      Repeater {
        model: page.clipRows
        HoverButton {
          required property var modelData
          width: clipSection.width
          height: page.clipRowH
          hint: "Copy again"
          onClicked: {
            if (!page.island) return
            page.island.copyClip(modelData)
          }
          Caption {
            anchors.left: parent.left
            anchors.leftMargin: clipSection.inset
            anchors.right: parent.right
            anchors.rightMargin: clipSection.inset
            anchors.verticalCenter: parent.verticalCenter
            muted: page.copiedFp !== modelData.fp
            text: page.copiedFp === modelData.fp ? page.copiedText : modelData.label
          }
        }
      }
    }

    Repeater {
      model: page.rowIds.slice(0, page.maxRows)

      ActivityRow {
        required property string modelData
        width: parent.width
        height: page.rowH
        activity: page.rowFor(modelData)
        onAct: function(id, action) { page.act(id, action) }
      }
    }

    Row {
      spacing: Commons.Style.spacing.lg

      ActivityButton {
        visible: page.island !== null && page.island.dndAvailable === true
        glyph: Dnd.GLYPH
        label: "Do Not Disturb"
        hint: page.island !== null && page.island.dndOn === true ? "Turn off Do Not Disturb" : "Turn on Do Not Disturb"
        emphasized: page.island !== null && page.island.dndOn === true
        onClicked: page.island.toggleDnd()
      }
      ActivityButton {
        visible: page.island !== null && page.island.micMuteAvailable === true
        label: page.island !== null && page.island.micMuted ? "Mic muted" : "Mic on"
        hint: page.island !== null && page.island.micMuted ? "Unmute the microphone" : "Mute the microphone"
        emphasized: page.island !== null && page.island.micMuted === true
        onClicked: page.island.toggleMicMute()
      }
      ActivityButton {
        visible: page.island !== null
        label: "5 min timer"
        hint: "Start a 5 minute timer"
        onClicked: page.island.startTimer("5m")
      }
    }
  }
}
