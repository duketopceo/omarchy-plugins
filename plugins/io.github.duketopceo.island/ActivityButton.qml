import QtQuick 6.11
import qs.Commons as Commons
import "Tint.js" as Tint
import "Tokens.js" as Tokens
import "Icons.js" as Icons

// One activity control: a glyph or short label in a filled capsule chip, built
// on HoverButton (hover, pressed, cursor, hint). A control whose capability is
// off is disabled: dimmed, no hover, no hint. Clicking never raises the card's
// keyboard focus (KTD4); the parent only receives `clicked`.
HoverButton {
  id: btn

  property string label: ""
  property bool available: true
  property bool emphasized: false
  property color accent: Commons.Color.accent

  // The emphasized fill is the theme ink at the selected alpha laid over the
  // popup background. An art-derived accent that does not reach 3:1 on it
  // falls back to the text colour.
  readonly property color fill: Qt.tint(Commons.Color.popups.background, Qt.alpha(Commons.Color.popups.text, Commons.Style.selectedFillAlpha))
  readonly property color labelInk: Tint.contrast({ r: btn.accent.r, g: btn.accent.g, b: btn.accent.b },
                                                  { r: btn.fill.r, g: btn.fill.g, b: btn.fill.b }) >= 3
    ? btn.accent : Commons.Color.popups.text

  enabled: btn.available
  selected: btn.emphasized
  filled: true
  radius: Tokens.radius(btn.height)
  readonly property bool drawnIcon: Icons.lookup(btn.label) !== null
  implicitWidth: btn.drawnIcon ? Commons.Style.spacing.controlHeight
    : Math.max(Commons.Style.spacing.controlHeight, labelText.implicitWidth + Commons.Style.spacing.huge)
  implicitHeight: Commons.Style.spacing.controlHeight

  Icon {
    visible: btn.drawnIcon
    glyph: btn.drawnIcon ? btn.label : ""
    size: Commons.Style.font.body
    color: btn.emphasized ? btn.labelInk : Commons.Color.popups.text
    anchors.centerIn: parent
  }

  Txt {
    id: labelText
    visible: !btn.drawnIcon
    kind: "label"
    text: btn.label
    color: btn.emphasized ? btn.labelInk : Commons.Color.popups.text
    anchors.centerIn: parent
  }
}
