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

// The smallest alpha of a black overlay on `artRgb` that holds 4.5:1 under
// `textRgb`; 0 when it already does, or when the text is too dark for a black
// overlay to help.
function washDim(artRgb, textRgb) {
  var black = { r: 0, g: 0, b: 0 }
  if (contrast(artRgb, textRgb) >= 4.5 || contrast(black, textRgb) < 4.5) return 0
  var lo = 0
  var hi = 1
  for (var i = 0; i < 16; i++) {
    var mid = (lo + hi) / 2
    var under = { r: artRgb.r * (1 - mid), g: artRgb.g * (1 - mid), b: artRgb.b * (1 - mid) }
    if (contrast(under, textRgb) >= 4.5) hi = mid
    else lo = mid
  }
  return hi
}

if (typeof module !== "undefined") module.exports = { contrast: contrast, pick: pick, washDim: washDim }
