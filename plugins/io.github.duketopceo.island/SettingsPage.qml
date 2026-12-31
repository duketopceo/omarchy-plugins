import QtQuick 6.11
import qs.Commons as Commons
import qs.Ui
import "Omacontrol.js" as Omacontrol
import "Glyphs.js" as Glyphs
import "Motion.js" as Motion
import "SettingsGroups.js" as SettingsGroups

// Settings: grouped sections (SettingsGroups.js, KTD8) of toggles in two columns,
// the hover delays under Appearance, and the Omacontrol shortcuts. Edits save once
// per commit (one spin step, one finished text entry or one toggle) into this
// plugin's own shell.json entry, through the root's saveSettings(). The page is a
// Flickable inside the card: wheel steps 56 px (two rows) with the snap preset, a 24 px
// fade marks a side with more content, and the scroll resets when the card opens.
Item {
  id: page

  // The Island root: settings, entryExists and saveSettings(edit).
  property var island: null
  // "saved" | "unchanged" | "noentry" from the last commit.
  property string lastResult: ""

  signal holdStart()
  signal holdEnd()

  readonly property int openDelay: island && island.settings ? island.settings.openDelay : 140
  readonly property int closeDelay: island && island.settings ? island.settings.closeDelay : 450
  readonly property bool omacontrol: !!island && island.omacontrolAvailable === true
  readonly property bool needsEntry: (island && !island.entryExists) || page.lastResult === "noentry"
  // Who shows notifications now (Notifs.ownership): the state line and the
  // exact Omarchy command, as text only. The Island never runs it.
  readonly property var own: island && island.notifOwnership ? island.notifOwnership : null
  // The HUD only shows once the owner has turned off Omarchy's own OSD.
  readonly property bool hudWaiting: island && island.settings && island.settings.hud === true && !island.hudEffective

  // A text field with focus keeps the card open (R10).
  property bool openFocus: false
  property bool closeFocus: false
  readonly property bool editing: page.openFocus || page.closeFocus
  property bool holding: false
  onEditingChanged: page.syncHold()
  Component.onDestruction: if (page.holding) page.holdEnd()

  function syncHold() {
    if (page.editing === page.holding) return
    page.holding = page.editing
    if (page.holding) page.holdStart()
    else page.holdEnd()
  }

  function commit(edit) {
    if (!page.island) return
    page.lastResult = page.island.saveSettings(edit)
  }

  // The card sizes this page from its content, like every page (KTD2); the card
  // caps it at its maximum height and the Flickable scrolls the rest.
  function count() { return 0 }
  function heightFor(n) { return settingsColumn.implicitHeight }

  // Pixels per wheel notch: two 28 px rows with their 8 px gap (DESIGN.md).
  readonly property real wheelStep: 56
  readonly property real fadeH: Commons.Style.space(24)

  onVisibleChanged: if (page.visible) { wheelAnim.stop(); flick.contentY = 0 }

  // One section's toggles in two columns, then its helper lines.
  component ToggleGrid: Column {
    id: grid
    property var items: []
    spacing: Commons.Style.spacing.sm

    Grid {
      columns: 2
      columnSpacing: Commons.Style.spacing.huge
      rowSpacing: Commons.Style.spacing.lg

      Repeater {
        model: grid.items

        Toggle {
          required property var modelData
          width: (grid.width - Commons.Style.spacing.huge) / 2
          height: Commons.Style.spacing.controlHeight
          label: modelData.label
          titleSize: Commons.Style.font.body
          checked: page.island && page.island.settings ? page.island.settings[modelData.key] === true : SettingsGroups.defaultFor(modelData.key)
          foreground: Commons.Color.popups.text
          onClicked: {
            var edit = {}
            edit[modelData.key] = !checked
            page.commit(edit)
          }
        }
      }
    }

    Repeater {
      model: grid.items

      Txt {
        required property var modelData
        // A Column gives an invisible item no space; a height bound to
        // implicitHeight here looped through the wrapped width (0.8.0 Section).
        visible: modelData.helper !== undefined
        kind: "caption"
        wrap: true
        width: grid.width
        text: modelData.helper !== undefined ? modelData.label + ": " + modelData.helper : ""
      }
    }
  }

  Flickable {
    id: flick
    anchors.fill: parent
    clip: true
    contentWidth: width
    contentHeight: settingsColumn.implicitHeight
    boundsBehavior: Flickable.StopAtBounds
    flickableDirection: Flickable.VerticalFlick

    // Wheel notches step 56 px, eased with the snap preset; drag and flick stay Qt's.
    WheelHandler {
      acceptedDevices: PointerDevice.Mouse | PointerDevice.TouchPad
      onWheel: function(event) {
        var max = Math.max(0, flick.contentHeight - flick.height)
        // Touchpads report pixel deltas: follow them 1:1, no easing.
        if (event.pixelDelta.y !== 0) {
          wheelAnim.stop()
          flick.contentY = Math.max(0, Math.min(max, flick.contentY - event.pixelDelta.y))
          return
        }
        if (event.angleDelta.y === 0) return
        var base = wheelAnim.running ? wheelAnim.to : flick.contentY
        var to = Math.max(0, Math.min(max, base - (event.angleDelta.y > 0 ? 1 : -1) * page.wheelStep))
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
      id: settingsColumn
      width: flick.width
      spacing: Commons.Style.spacing.lg

      Repeater {
        model: SettingsGroups.GROUPS

        Section {
          id: section
          required property var modelData
          width: settingsColumn.width
          header: section.modelData.title

          // The delays and the album-art toggle belong to Appearance.
          Item {
            visible: section.modelData.id === "appearance"
            width: section.width
            height: visible ? delays.implicitHeight + Commons.Style.spacing.lg * 2 : 0

            Row {
              id: delays
              x: section.inset
              y: Commons.Style.spacing.lg
              spacing: Commons.Style.spacing.huge * 2
              NumberField {
                id: openField
                label: "Open delay (ms)"
                from: 0
                to: 600
                stepSize: 10
                value: page.openDelay
                foreground: Commons.Color.popups.text
                onModified: function(newValue) { page.commit({ openDelay: newValue }) }
                Binding { target: page; property: "openFocus"; value: openField.field.activeFocus; when: openField.visible }
              }

              NumberField {
                id: closeField
                label: "Close delay (ms)"
                from: 150
                to: 1500
                stepSize: 50
                value: page.closeDelay
                foreground: Commons.Color.popups.text
                onModified: function(newValue) { page.commit({ closeDelay: newValue }) }
                Binding { target: page; property: "closeFocus"; value: closeField.field.activeFocus; when: closeField.visible }
              }

              Toggle {
                width: section.width - section.inset * 2 - openField.width - closeField.width - Commons.Style.spacing.huge * 4
                anchors.bottom: parent.bottom
                label: "Load album art from the web"
                titleSize: Commons.Style.font.body
                checked: page.island && page.island.settings ? page.island.settings.webArt === true : true
                foreground: Commons.Color.popups.text
                onClicked: page.commit({ webArt: !checked })
              }
            }
          }

          Item {
            width: section.width
            height: toggleGrid.implicitHeight + Commons.Style.spacing.lg * 2

            ToggleGrid {
              id: toggleGrid
              x: section.inset
              y: Commons.Style.spacing.lg
              width: section.width - section.inset * 2
              items: section.modelData.toggles
            }
          }
        }
      }

    // System settings: shortcuts into Omacontrol, drawn only while it is
    // available. Each opens its window on one page and closes the card.
    Row {
      id: shortcuts
      visible: page.omacontrol
      spacing: Commons.Style.spacing.sm
      readonly property real cellW: (page.width - Commons.Style.spacing.sm * (Omacontrol.SHORTCUTS.length - 1)) / Omacontrol.SHORTCUTS.length

      Repeater {
        model: Omacontrol.SHORTCUTS

        Item {
          id: shortcut
          required property var modelData
          width: shortcuts.cellW
          height: Commons.Style.space(48)

          Plate {
            anchors.fill: parent
          }

          HoverButton {
            anchors.fill: parent
            hint: Omacontrol.hint(shortcut.modelData.id)
            onClicked: page.island.openOmacontrol(shortcut.modelData.id)

            Icon {
              anchors.horizontalCenter: parent.horizontalCenter
              anchors.top: parent.top
              anchors.topMargin: Commons.Style.spacing.md
              size: Commons.Style.font.heading
              glyph: Glyphs.glyph(shortcut.modelData.glyph)
            }

            Txt {
              kind: "caption"
              anchors.horizontalCenter: parent.horizontalCenter
              anchors.bottom: parent.bottom
              anchors.bottomMargin: Commons.Style.spacing.sm
              width: Math.min(implicitWidth, parent.width - Commons.Style.spacing.md * 2)
              horizontalAlignment: Text.AlignHCenter
              text: shortcut.modelData.label
            }
          }
        }
      }
    }

    Txt {
      visible: page.own !== null
      kind: "caption"
      wrap: true
      // opacity is the Txt default; a warning is drawn at full strength.
      opacity: page.own !== null && page.own.warning === true ? 1 : 0.65
      text: page.own === null ? "" : page.own.text + (page.own.command !== "" ? " " + page.own.command : "")
      width: page.width
    }

    Txt {
      visible: page.hudWaiting
      kind: "caption"
      wrap: true
      text: "Volume shows here once Omarchy's OSD is off (omarchy-plugin-disable omarchy.osd)."
      width: page.width
    }

    // R5: with no Island widget on the bar, say how to place it.
    Txt {
      visible: page.island !== null && Object.keys(page.island.barItems || {}).length === 0
      kind: "caption"
      wrap: true
      text: "Island is not on the bar yet. Place it with: omarchy bar put io.github.duketopceo.island center"
      width: parent.width
    }

    Txt {
      visible: page.needsEntry
      kind: "caption"
      wrap: true
      text: "Enable the Island plugin first: there is no settings entry to save to yet."
      width: parent.width
    }
    }
  }

  // Overflow cue: a fade of the body surface at an edge with more content, hidden at
  // the ends. Purely visual: it never takes input.
  Rectangle {
    id: topFade
    anchors.top: parent.top
    width: parent.width
    height: page.fadeH
    visible: !flick.atYBeginning
    enabled: false
    gradient: Gradient {
      GradientStop { position: 0; color: Commons.Color.popups.background }
      GradientStop { position: 1; color: Qt.alpha(Commons.Color.popups.background, 0) }
    }
  }

  Rectangle {
    id: bottomFade
    anchors.bottom: parent.bottom
    width: parent.width
    height: page.fadeH
    visible: !flick.atYEnd
    enabled: false
    gradient: Gradient {
      GradientStop { position: 0; color: Qt.alpha(Commons.Color.popups.background, 0) }
      GradientStop { position: 1; color: Commons.Color.popups.background }
    }
  }
}
