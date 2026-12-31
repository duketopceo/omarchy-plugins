import QtQuick 6.11
import qs.Commons as Commons
import "Permission.js" as Permission

// A pending Claude Code permission request, drawn over the card's page (U4).
// The queue head only: tool, what it will do (plain text, already capped by
// Permission.normalize), the session folder, "1 of N", then Deny and Allow.
// Deny sits at the left edge and Allow at the right, so they are never adjacent;
// Allow alone is selected. A click answers the DISPLAYED request id, and is ignored
// for Permission.GUARD_MS after that request first renders or changes, so a click
// aimed at the previous request or the page underneath cannot answer this one.
// The press and the release must be on the same request: one swapped in while the
// button is held is never answered.
Item {
  id: view

  // Permission.head(): { id, tool, summary, folder }, or null.
  property var request: null
  // Permission.position(): "1 of N".
  property string position: ""

  // Sent with the displayed request id and "allow" or "deny".
  signal decide(string id, string behavior)

  readonly property string requestId: view.request ? view.request.id : ""
  readonly property color textColor: Commons.Color.popups.text
  readonly property int pad: Commons.Style.spacing.huge

  property var guard: Permission.guardInitial()
  // The request the held button was pressed on; "" when nothing is armed.
  property string armed: ""
  function arm() { view.armed = Permission.armPress(view.guard, view.requestId, Date.now()) }
  function disarm() { view.armed = "" }
  function see() { view.guard = Permission.guardSeen(view.guard, view.visible ? view.requestId : "", Date.now()) }
  onRequestIdChanged: view.see()
  onVisibleChanged: {
    // Closing and reopening the card counts as a fresh render.
    view.disarm()
    if (!view.visible) view.guard = Permission.guardInitial()
    else view.see()
  }
  Component.onCompleted: view.see()

  function answer(behavior) {
    var ok = Permission.releaseOk(view.armed, view.guard, view.requestId, Date.now())
    view.disarm()
    if (ok) view.decide(view.requestId, behavior)
  }

  // Covers the page underneath; swallows clicks that would reach it.
  Rectangle {
    anchors.fill: parent
    color: Commons.Color.popups.background
    MouseArea { anchors.fill: parent }
  }

  Column {
    anchors.left: parent.left
    anchors.right: parent.right
    anchors.top: parent.top
    spacing: Commons.Style.spacing.md

    Item {
      width: parent.width
      height: heading.implicitHeight
      Txt {
        id: heading
        anchors.left: parent.left
        anchors.right: count.left
        anchors.rightMargin: Commons.Style.spacing.md
        kind: "title"
        text: view.request ? "Claude wants to use " + view.request.tool : ""
      }
      Txt {
        id: count
        anchors.right: parent.right
        anchors.verticalCenter: parent.verticalCenter
        kind: "caption"
        numeric: true
        text: view.position
      }
    }

    // The whole summary, always: Permission.js drops anything over SHOW_MAX, and a long
    // unbroken token wraps anywhere instead of running off the card.
    Txt {
      width: parent.width
      wrap: true
      wrapMode: Text.WrapAtWordBoundaryOrAnywhere
      maximumLineCount: 8
      text: view.request ? view.request.summary : ""
    }

    Txt {
      width: parent.width
      kind: "caption"
      text: view.request && view.request.folder !== "" ? view.request.folder : ""
    }
  }

  HoverButton {
    id: deny
    anchors.left: parent.left
    anchors.bottom: parent.bottom
    width: Math.max(Commons.Style.space(96), (parent.width - Commons.Style.spacing.huge * 4) / 3)
    height: Commons.Style.spacing.controlHeight
    filled: true
    hint: "Deny this request"
    onPressStarted: view.arm()
    onPressCanceled: view.disarm()
    onClicked: view.answer("deny")
    Txt { anchors.centerIn: parent; kind: "label"; text: "Deny" }
  }

  HoverButton {
    id: allow
    anchors.right: parent.right
    anchors.bottom: parent.bottom
    width: deny.width
    height: Commons.Style.spacing.controlHeight
    selected: true
    hint: "Allow this request"
    onPressStarted: view.arm()
    onPressCanceled: view.disarm()
    onClicked: view.answer("allow")
    Txt { anchors.centerIn: parent; kind: "label"; text: "Allow"; color: Commons.Color.menu.selectedText }
  }
}
