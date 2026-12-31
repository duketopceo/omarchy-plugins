// Pure colour helpers for the Island's artwork tint. ES5, no Qt types.
// Colours are { r, g, b } in 0..1.

function _lin(v) {
  return v <= 0.03928 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4)
}

function _luminance(c) {
  return 0.2126 * _lin(c.r) + 0.7152 * _lin(c.g) + 0.0722 * _lin(c.b)
}

// WCAG contrast ratio, 1..21.
function contrast(a, b) {
  var la = _luminance(a)
  var lb = _luminance(b)
  var hi = Math.max(la, lb)
  var lo = Math.min(la, lb)
  return (hi + 0.05) / (lo + 0.05)
}

function _saturation(c) {
  var max = Math.max(c.r, c.g, c.b)
  var min = Math.min(c.r, c.g, c.b)
  var l = (max + min) / 2
  if (max === min) return 0
  return (max - min) / (1 - Math.abs(2 * l - 1))
}

// The most saturated colour with at least 3:1 contrast on the surface, or null.
function pick(colors, surface) {
  if (!Array.isArray(colors)) return null
  var best = null
  var bestSat = -1
  for (var i = 0; i < colors.length; i++) {
    var c = colors[i]
    if (contrast(c, surface) < 3) continue
    var s = _saturation(c)
    if (s > bestSat) {
      best = c
      bestSat = s
    }
  }
  return best
}

// The colour a surface of this alpha shows over its worst backdrop for `ink`:
// white behind light ink, black behind dark ink.
function behind(surface, alpha, ink) {
  var a = Math.max(0, Math.min(1, alpha))
  var back = _luminance(ink) > _luminance(surface) ? 1 : 0
  return { r: surface.r * a + back * (1 - a), g: surface.g * a + back * (1 - a), b: surface.b * a + back * (1 - a) }
}

function _reads(under, inks) {
  for (var i = 0; i < inks.length; i++) if (contrast(under, inks[i]) < 4.5) return false
  return true
}

// washDim()'s answer when no black overlay can reach 4.5:1: drop the wash.
var NO_DIM = -1

// The smallest alpha of a black overlay on `artRgb` that holds 4.5:1 under
// every ink (one colour or a list); 0 when they already read, NO_DIM when an
// ink is too dark for a black overlay to help.
function washDim(artRgb, inks) {
  var list = Array.isArray(inks) ? inks : [inks]
  if (_reads(artRgb, list)) return 0
  if (!_reads({ r: 0, g: 0, b: 0 }, list)) return NO_DIM
  var lo = 0
  var hi = 1
  for (var i = 0; i < 16; i++) {
    var mid = (lo + hi) / 2
    var under = { r: artRgb.r * (1 - mid), g: artRgb.g * (1 - mid), b: artRgb.b * (1 - mid) }
    if (_reads(under, list)) hi = mid
    else lo = mid
  }
  return hi
}

// washDim() for a gradient: the strictest answer over its end colours, which
// bound the luminance of every colour between them. NO_DIM wins.
function washDimStops(stops, inks) {
  var out = 0
  for (var i = 0; i < stops.length; i++) {
    var d = washDim(stops[i], inks)
    if (d === NO_DIM) return NO_DIM
    out = Math.max(out, d)
  }
  return out
}

if (typeof module !== "undefined") module.exports = { contrast: contrast, pick: pick, behind: behind, washDim: washDim, washDimStops: washDimStops, NO_DIM: NO_DIM }
