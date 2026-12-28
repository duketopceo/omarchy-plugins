import QtQuick 6.11
import qs.Commons as Commons
import "Dnd.js" as Dnd
import "Pages.js" as Pages
import "Presentation.js" as Presentation
import "Controls.js" as Controls
import "Motion.js" as Motion

// The expanded card's content: the active page, and a compact row with the
// page chips (Pages.js, frozen by the window while open), a Do Not Disturb
// bell and the pin control. Every page is as tall as its content: the window
// asks countFor() and heightFor() once when the card opens or the page
// changes and holds that size while open (KTD2). It clips this content to the
// morphing shape.
Item {
  id: card

  property date now: new Date()
  property string page: "home"
  // The page whose content is showing. It trails `page` through a page change
  // (the window swaps it once the body is near-settled), so the outgoing and
  // incoming pages crossfade instead of toggling.
  property string shownPage: "home"
  // The full card height the pages are laid out for (the window holds the
  // larger of the old and new page during a change); 0 = this item's height.
  property int layoutH: 0
  // The chip row and the More list, from the window's commit.
  property var chips: ["home", "system", "more"]
  property var moreList: ["settings"]
  property bool pinned: false
  // The Island root: sources, settings, actions.
  property var island: null
  // Media accent from the album art, or the theme accent.
  property color tint: Commons.Color.accent
  // The pill row above the card and the tallest the card may be, from the window.
  property int band: 28
  property int maxHeight: 380
  // Rows the active page shows: the count the window committed to.
  property int maxRows: 0

  signal pageSelected(string id)
  signal pinClicked()
  signal cardClicked()
  signal holdStart()
  signal holdEnd()
  signal act(string id, string action, real value)

  readonly property int pad: Commons.Style.spacing.huge
  readonly property int rowHeight: Commons.Style.space(24)
  readonly property color textColor: Commons.Color.popups.text

  // Fade in over 120 ms (the reveal); the outgoing page leaves at the snap preset.
  function fadeFor(id) { return Commons.Style.duration(card.shownPage === id ? 120 : Motion.SNAP_MS) }

  function pageItem(id) {
    switch (id) {
      case "home": return homePage
      case "music": return musicPage
      case "agents": return agentsPage
      case "system": return systemPage
      case "more": return morePage
      case "shots": return shotsPage
      case "messages": return messagesPage
      case "dayflow": return dayflowPage
      case "shelf": return shelfPage
      case "inbox": return inboxPage
      case "digest": return digestPage
      case "settings": return settingsPage
      default: return null
    }
  }

  // The rows a page would show now, for the window's commit.
  function countFor(id) {
    var p = card.pageItem(id)
    return p ? p.count() : 0
  }

  // The card height for `rows` rows of page `id`.
  function heightFor(id, rows) {
    var p = card.pageItem(id)
    return Presentation.cardHeight({
      band: card.band,
      pad: card.pad,
      content: p ? p.heightFor(rows) : 0,
      gap: Commons.Style.spacing.lg,
      pageRowH: card.rowHeight,
      max: card.maxHeight,
      // A floor of two control rows, so a short page still reads as a card.
      min: card.band + card.pad * 2 + Commons.Style.spacing.lg + card.rowHeight + Commons.Style.spacing.controlHeight * 2
    })
  }

  // The pin control's center in window coordinates, for the live hover check.
  function pinCenter() {
    var p = pin.mapToItem(null, pin.width / 2, pin.height / 2)
    return { x: p.x, y: p.y }
  }

  function open(id) {
    card.pageSelected(id)
    card.cardClicked()
  }

  // A click anywhere on the card raises keyboard focus; controls inside still
  // get their own clicks.
  TapHandler { onTapped: card.cardClicked() }

  // ---- hover hints: HoverButton finds this host by walking up its parents ----
  readonly property bool hintHost: true
  property var hintOwner: null
  function showHint(text, item) {
    if (!item || text === "") { card.hideHint(card.hintOwner); return }
    card.hintOwner = item
    hintBubble.text = text
    var p = item.mapToItem(card, 0, 0)
    var at = Controls.hintPos({ x: p.x, y: p.y, w: item.width, h: item.height },
                              { w: hintBubble.width, h: hintBubble.height },
                              { w: card.width, h: card.height }, Commons.Style.spacing.sm)
    hintBubble.x = at.x
    hintBubble.y = at.y
    hintBubble.visible = true
  }
  function hideHint(item) {
    if (item !== card.hintOwner) return
    card.hintOwner = null
    hintBubble.visible = false
  }
  onPageChanged: { card.hintOwner = null; hintBubble.visible = false }
  onVisibleChanged: if (!card.visible) { card.hintOwner = null; hintBubble.visible = false }

  HintBubble {
    id: hintBubble
    z: 100
    visible: false
    maxWidth: card.width - Commons.Style.spacing.lg * 2
  }

  Item {
    id: pageArea
    x: card.pad
    y: card.pad
    width: card.width - card.pad * 2
    height: card.layoutH > 0 ? card.layoutH - card.band - card.pad * 2 - card.rowHeight - Commons.Style.spacing.lg
                             : pageRow.y - y - Commons.Style.spacing.lg
    clip: true

    HomePage {
      id: homePage
      opacity: card.shownPage === "home" ? 1 : 0
      visible: opacity > 0.01
      Behavior on opacity { NumberAnimation { duration: card.fadeFor("home") } }
      width: parent.width
      height: parent.height
      island: card.island
      now: card.now
      maxRows: card.maxRows
      onAct: function(id, action) { card.act(id, action, 0) }
      onOpenPage: function(id) { card.open(id) }
    }

    MusicPage {
      id: musicPage
      opacity: card.shownPage === "music" ? 1 : 0
      visible: opacity > 0.01
      Behavior on opacity { NumberAnimation { duration: card.fadeFor("music") } }
      width: parent.width
      height: parent.height
      island: card.island
      now: card.now
      tint: card.tint
      onAct: function(id, action, value) { card.act(id, action, value) }
      onHoldStart: card.holdStart()
      onHoldEnd: card.holdEnd()
    }

    AgentsPage {
      id: agentsPage
      opacity: card.shownPage === "agents" ? 1 : 0
      visible: opacity > 0.01
      Behavior on opacity { NumberAnimation { duration: card.fadeFor("agents") } }
      width: parent.width
      height: parent.height
      island: card.island
      maxRows: card.maxRows
    }

    SystemPage {
      id: systemPage
      opacity: card.shownPage === "system" ? 1 : 0
      visible: opacity > 0.01
      Behavior on opacity { NumberAnimation { duration: card.fadeFor("system") } }
      width: parent.width
      height: parent.height
      island: card.island
      maxRows: card.maxRows
    }

    MorePage {
      id: morePage
      opacity: card.shownPage === "more" ? 1 : 0
      visible: opacity > 0.01
      Behavior on opacity { NumberAnimation { duration: card.fadeFor("more") } }
      width: parent.width
      height: parent.height
      island: card.island
      entries: card.moreList
      onOpenPage: function(id) { card.open(id) }
    }

    ShotsPage {
      id: shotsPage
      opacity: card.shownPage === "shots" ? 1 : 0
      visible: opacity > 0.01
      Behavior on opacity { NumberAnimation { duration: card.fadeFor("shots") } }
      width: parent.width
      height: parent.height
      island: card.island
      maxRows: card.maxRows
    }

    MessagesPage {
      id: messagesPage
      opacity: card.shownPage === "messages" ? 1 : 0
      visible: opacity > 0.01
      Behavior on opacity { NumberAnimation { duration: card.fadeFor("messages") } }
      width: parent.width
      height: parent.height
      island: card.island
      maxRows: card.maxRows
    }

    ShelfPage {
      id: shelfPage
      opacity: card.shownPage === "shelf" ? 1 : 0
      visible: opacity > 0.01
      Behavior on opacity { NumberAnimation { duration: card.fadeFor("shelf") } }
      width: parent.width
      height: parent.height
      island: card.island
      maxRows: card.maxRows
    }

    DigestPage {
      id: digestPage
      opacity: card.shownPage === "digest" ? 1 : 0
      visible: opacity > 0.01
      Behavior on opacity { NumberAnimation { duration: card.fadeFor("digest") } }
      width: parent.width
      height: parent.height
      island: card.island
      maxRows: card.maxRows
    }

    InboxPage {
      id: inboxPage
      opacity: card.shownPage === "inbox" ? 1 : 0
      visible: opacity > 0.01
      Behavior on opacity { NumberAnimation { duration: card.fadeFor("inbox") } }
      width: parent.width
      height: parent.height
      island: card.island
      maxRows: card.maxRows
    }

    DayflowPage {
      id: dayflowPage
      opacity: card.shownPage === "dayflow" ? 1 : 0
      visible: opacity > 0.01
      Behavior on opacity { NumberAnimation { duration: card.fadeFor("dayflow") } }
      width: parent.width
      height: parent.height
      island: card.island
      maxRows: card.maxRows
    }

    SettingsPage {
      id: settingsPage
      opacity: card.shownPage === "settings" ? 1 : 0
      visible: opacity > 0.01
      Behavior on opacity { NumberAnimation { duration: card.fadeFor("settings") } }
      width: parent.width
      height: parent.height
      island: card.island
      onHoldStart: card.holdStart()
      onHoldEnd: card.holdEnd()
    }
  }

  // A pending Claude Code permission request, over the current page (U4). It
  // never opens the card; it only shows once the owner has opened it.
  PermissionView {
    id: permissionView
    x: pageArea.x
    y: pageArea.y
    width: pageArea.width
    height: pageArea.height
    z: 5
    visible: card.island !== null && card.island.permissionHead !== null && card.shownPage !== ""
    request: card.island ? card.island.permissionHead : null
    position: card.island ? card.island.permissionPosition : ""
    onDecide: function(id, behavior) { if (card.island) card.island.act("permission", id, behavior) }
  }

  Item {
    id: pageRow
    x: card.pad
    y: card.height - card.pad - card.rowHeight
    width: card.width - card.pad * 2
    height: card.rowHeight

    Row {
      spacing: Commons.Style.spacing.md

      Repeater {
        model: card.chips

        // Idle chips are dimmed text on nothing; hover adds a fill; the
        // selected chip is the filled one with the selected text color.
        HoverButton {
          id: chip
          required property string modelData
          // More stays lit while one of its pages is open from the list.
          readonly property bool lit: card.page === chip.modelData
            || (chip.modelData === "more" && card.chips.indexOf(card.page) < 0)
          selected: chip.lit
          hint: chip.lit ? "" : (chip.modelData === "more" ? "More pages" : "Open " + Pages.label(chip.modelData))
          width: chipText.implicitWidth + Commons.Style.spacing.huge * 1.2
          height: card.rowHeight
          radius: height / 2
          onClicked: card.open(chip.modelData)

          Txt {
            id: chipText
            kind: "caption"
            text: Pages.label(chip.modelData)
            color: chip.lit ? Commons.Color.menu.selectedText : card.textColor
            opacity: chip.lit || chip.hovered ? 1 : 0.75
            anchors.centerIn: parent
          }
        }
      }
    }

    // Omarchy's Do Not Disturb, toggled through Omarchy's own command (R10).
    // A bell only, so six chips fit; Home has the labelled toggle.
    HoverButton {
      id: dndToggle
      visible: card.island !== null && card.island.dndAvailable === true
      readonly property bool on: card.island !== null && card.island.dndOn === true
      selected: dndToggle.on
      hint: dndToggle.on ? "Turn off Do Not Disturb" : "Turn on Do Not Disturb"
      anchors.right: pin.left
      anchors.rightMargin: Commons.Style.spacing.md
      width: card.rowHeight + Commons.Style.spacing.lg
      height: card.rowHeight
      radius: height / 2
      onClicked: if (card.island) card.island.toggleDnd()

      Txt {
        kind: "caption"
        icon: true
        text: Dnd.GLYPH
        color: dndToggle.on ? Commons.Color.accent : card.textColor
        opacity: dndToggle.on || dndToggle.hovered ? 1 : 0.75
        anchors.centerIn: parent
      }
    }

    // The only control that pins; the pinned state is drawn filled.
    HoverButton {
      id: pin
      selected: card.pinned
      hint: card.pinned ? "Unpin the card" : "Keep the card open"
      anchors.right: parent.right
      width: pinText.implicitWidth + Commons.Style.spacing.huge * 1.2
      height: card.rowHeight
      radius: height / 2
      onClicked: card.pinClicked()

      Txt {
        id: pinText
        kind: "caption"
        text: card.pinned ? "Pinned" : "Pin"
        color: card.pinned ? Commons.Color.accent : card.textColor
        opacity: card.pinned || pin.hovered ? 1 : 0.75
        anchors.centerIn: parent
      }
    }
  }
}
