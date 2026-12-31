// Sizes, type roles and layout constants for the Island, from DESIGN.md. ES5, no Qt
// types, and no colours (colour comes from Omarchy Color tokens). The pixel values are
// at Omarchy's default font base-size 12; QML scales them through Style.space() and
// Style.font.*. Contrast helpers take {r,g,b} triples in 0..1 as arrays [r, g, b].

// Spacing grid: Omarchy Style.spacing keys.
var spacing = { hair: 1, sm: 4, lg: 8, xxl: 12, huge: 18, control: 28 }

// Tile-height grid: n units of `control` plus (n - 1) gaps of `lg`.
function tileHeight(n) { return n * spacing.control + (n - 1) * spacing.lg }

// Card height = band + inset + content + gap + chip row + inset.
function cardHeight(contentH) {
  return spacing.control + spacing.huge + contentH + spacing.lg + spacing.control + spacing.huge
}

// Radius rule: R(h) = min(h / 2, 14 + 0.1 * (h - 28), 32).
function radius(h) { return Math.min(h / 2, 14 + 0.1 * (h - 28), 32) }
function innerRadius(outer, inset) { return Math.max(0, outer - inset) }
function plateRadius(outer, inset) { return Math.max(8, outer - inset) }

// Type roles -> Omarchy Style.font key. Card pages keep label and caption at body size
// (R12); only the compact pill uses the smaller keys.
var typeRoles = {
  largeTitle:  { font: "display",   weight: "bold",     colour: "text" },
  headline:    { font: "heading",   weight: "semibold", colour: "text" },
  display:     { font: "display",   weight: "bold",     colour: "text" },
  title:       { font: "heading",   weight: "bold",     colour: "text" },
  body:        { font: "body",      weight: "regular",  colour: "text" },
  label:       { font: "body",      weight: "semibold", colour: "text" },
  caption:     { font: "body",      weight: "regular",  colour: "muted" },
  pill:        { font: "bodySmall", weight: "regular",  colour: "text" },
  pillCaption: { font: "caption",   weight: "regular",  colour: "muted" }
}
var icon = { control: "icon", tileHead: "iconLarge", pill: "iconSmall" }

var EDGE_LIGHT_H = 2

// Window margin (KTD5): largest ear + open overshoot + rim. Overshoot is
// Motion.maxOvershoot(open, 422) = 2.66 px, rounded up; a test pins this against Motion.js.
var EAR_MAX = 16
var OPEN_OVERSHOOT_PX = 3

function windowMargin() {
  var side = EAR_MAX + OPEN_OVERSHOOT_PX + spacing.hair
  var bottom = OPEN_OVERSHOOT_PX + spacing.hair
  return { side: side, bottom: bottom, top: { cutout: 0, capsule: bottom } }
}

// ---- contrast (WCAG 2 relative luminance) ----

var CONTRAST_FLOOR = 4.5

function _lin(c) { return c <= 0.03928 ? c / 12.92 : Math.pow((c + 0.055) / 1.055, 2.4) }
function luminance(c) { return 0.2126 * _lin(c[0]) + 0.7152 * _lin(c[1]) + 0.0722 * _lin(c[2]) }
function contrast(a, b) {
  var la = luminance(a), lb = luminance(b)
  return (Math.max(la, lb) + 0.05) / (Math.min(la, lb) + 0.05)
}

// Caption colour: Color.muted when it meets the floor on the surface; otherwise the text
// colour blended toward the surface as far as it can go while still meeting the floor.
function captionColor(muted, text, surface) {
  if (contrast(muted, surface) >= CONTRAST_FLOOR) return muted
  function mix(t) {
    return [text[0] + (surface[0] - text[0]) * t, text[1] + (surface[1] - text[1]) * t,
            text[2] + (surface[2] - text[2]) * t]
  }
  if (contrast(text, surface) < CONTRAST_FLOOR) return text
  var lo = 0, hi = 1
  for (var i = 0; i < 40; i++) {
    var mid = (lo + hi) / 2
    if (contrast(mix(mid), surface) >= CONTRAST_FLOOR) lo = mid; else hi = mid
  }
  return mix(lo)
}

if (typeof module !== "undefined") {
  module.exports = {
    spacing: spacing, tileHeight: tileHeight, cardHeight: cardHeight,
    radius: radius, innerRadius: innerRadius, plateRadius: plateRadius,
    typeRoles: typeRoles, icon: icon, EDGE_LIGHT_H: EDGE_LIGHT_H,
    EAR_MAX: EAR_MAX, OPEN_OVERSHOOT_PX: OPEN_OVERSHOOT_PX, windowMargin: windowMargin,
    CONTRAST_FLOOR: CONTRAST_FLOOR, luminance: luminance, contrast: contrast, captionColor: captionColor
  }
}
