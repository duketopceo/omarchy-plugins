// The Settings page's sections (KTD8, DESIGN.md "Page: settings"). ES5, no Qt types.
// One source for section order and toggle membership: every toggle key appears in
// exactly one group, and every key is a boolean default in Settings.js. A new setting
// adds a row here; the page renders whatever this lists.
//
// `helper` is optional caption text drawn under the group's rows.

var GROUPS = [
  { id: "activities", title: "Activities", toggles: [
    { key: "dictation", label: "Dictation" },
    { key: "media", label: "Media" },
    { key: "charging", label: "Charging" },
    { key: "hud", label: "Volume" },
    { key: "screenRecording", label: "Screen recording" },
    { key: "privacy", label: "Privacy dots" },
    { key: "dnd", label: "Do Not Disturb" },
    { key: "bluetooth", label: "Bluetooth" },
    { key: "calendar", label: "Calendar" },
    { key: "reminders", label: "Reminders" },
    { key: "alerts", label: "Alerts" },
    { key: "weather", label: "Weather" },
    { key: "live", label: "Live" }
  ] },
  { id: "agents", title: "Agents", toggles: [
    { key: "agents", label: "Agents" },
    { key: "steps", label: "Steps" },
    { key: "permissions", label: "Claude permissions" }
  ] },
  { id: "pages", title: "Pages", toggles: [
    { key: "messages", label: "Messages" },
    { key: "dayflow", label: "Dayflow" },
    { key: "shots", label: "Shots" },
    { key: "shelf", label: "Shelf" },
    { key: "clipboard", label: "Clipboard" },
    { key: "notifications", label: "Inbox" },
    { key: "digests", label: "AI digest" }
  ] },
  { id: "appearance", title: "Appearance", toggles: [
    { key: "sansFont", label: "Sans font" },
    { key: "edgeLight", label: "Edge light" },
    { key: "glass", label: "Background blur",
      helper: "Needs the layer rule from the README. Applies to the capsule only; cutout screens stay opaque." }
  ] }
]

// Keys the toggles fall back to when no settings object is loaded yet: on, except the
// two opt-in pages and the glass look (Settings.js DEFAULTS).
var OFF_BY_DEFAULT = { agents: true, digests: true, notifications: true, permissions: true, glass: true }

function defaultFor(key) { return OFF_BY_DEFAULT[key] !== true }

if (typeof module !== "undefined") {
  module.exports = { GROUPS: GROUPS, OFF_BY_DEFAULT: OFF_BY_DEFAULT, defaultFor: defaultFor }
}
