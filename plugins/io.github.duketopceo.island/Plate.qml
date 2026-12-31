import QtQuick 6.11
import qs.Commons as Commons
import "Tokens.js" as Tokens
import "Geom.js" as Geom

// The soft rounded plate every tile sits on (Agents, System, Dayflow, More,
// Home). Nothing but a fill and a corner radius, so the pages share one look.
// The fill is the theme ink at Omarchy's normal state alpha; the radius is the
// concentric plate radius inside the card's outer radius and its inset.
Rectangle {
  id: plate

  // One step stronger for a plate that is the page's one hero.
  property bool strong: false

  radius: Tokens.plateRadius(Tokens.radius(Geom.CARD_H), Commons.Style.spacing.huge)
  color: Qt.alpha(Commons.Color.popups.text, plate.strong ? Commons.Style.hoverFillAlpha : Commons.Style.normalFillAlpha)
}
