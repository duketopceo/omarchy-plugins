// Island's own icon set: stroke paths on a 24-unit grid (1.5 px rounded
// strokes at any size), drawn by Icon.qml in the theme colour. Keyed by the
// Nerd Font code point the rest of the plugin already passes around, so a glyph
// string from any module finds its drawn icon; a glyph with no entry here falls
// back to the Nerd Font character. `fill` icons are also filled (media keys).
// ES5, no Qt types; node tests load it with require().

var GRID = 24
var STROKE = 1.5

var ICONS = {
  0xF040A: { name: "play", fill: true, d: "M8 5.5v13l10.5-6.5z" },
  0xF03E4: { name: "pause", fill: true, d: "M7.5 5.5h3v13h-3zM13.5 5.5h3v13h-3z" },
  0xF04AD: { name: "next", fill: true, d: "M5.5 6.5l8.5 5.5-8.5 5.5zM18 6.5v11" },
  0xF04AE: { name: "previous", fill: true, d: "M18.5 6.5L10 12l8.5 5.5zM6 6.5v11" },
  0xF04DB: { name: "stop", fill: true, d: "M7 7h10v10H7z" },
  0xF044A: { name: "record", fill: true, d: "M12 6.5a5.5 5.5 0 1 0 0 11a5.5 5.5 0 1 0 0-11z" },
  0xF0156: { name: "close", fill: false, d: "M6.5 6.5l11 11M17.5 6.5l-11 11" },
  0xF012C: { name: "check", fill: false, d: "M5 12.5l4.5 4.5L19 7.5" },
  0xF036C: { name: "mic", fill: false, d: "M12 3.5a3 3 0 0 0-3 3V11a3 3 0 0 0 6 0V6.5a3 3 0 0 0-3-3zM5.5 11a6.5 6.5 0 0 0 13 0M12 17.5v3" },
  0xF009A: { name: "bell", fill: false, d: "M6 16.5V11a6 6 0 0 1 12 0v5.5l1.5 1.5h-15zM10 20.5a2 2 0 0 0 4 0" },
  0xF024B: { name: "folder", fill: false, d: "M3.5 7.5A1.5 1.5 0 0 1 5 6h4l2 2h8a1.5 1.5 0 0 1 1.5 1.5v8A1.5 1.5 0 0 1 19 19H5a1.5 1.5 0 0 1-1.5-1.5z" },
  0xF13AB: { name: "timer", fill: false, d: "M12 21a7.5 7.5 0 1 0 0-15a7.5 7.5 0 1 0 0 15zM12 9.5v4l2.5 1.5M10 2.5h4M18.5 6l1.5-1.5" },
  0xF1ADE: { name: "timer-paused", fill: false, d: "M12 21a7.5 7.5 0 1 0 0-15a7.5 7.5 0 1 0 0 15zM10.5 11v5M13.5 11v5M10 2.5h4M18.5 6l1.5-1.5" },
  0xF009B: { name: "bell-off", fill: false, d: "M8.5 6.5A6 6 0 0 1 18 11v4M18 18H4.5L6 16.5V11a6 6 0 0 1 .5-2.5M10 20.5a2 2 0 0 0 4 0M3.5 3.5l17 17" },
  0xF075A: { name: "music", fill: false, d: "M9 17.5V6.5l10-2v11M9 17.5a2.5 2.5 0 1 1-5 0a2.5 2.5 0 1 1 5 0zM19 15.5a2.5 2.5 0 1 1-5 0a2.5 2.5 0 1 1 5 0z" }
}

// The code point of a one-glyph string (a surrogate pair or a BMP char), or -1.
function codePoint(s) {
  s = String(s === null || s === undefined ? "" : s)
  if (s.length === 2) {
    var hi = s.charCodeAt(0), lo = s.charCodeAt(1)
    if (hi >= 0xD800 && hi <= 0xDBFF && lo >= 0xDC00 && lo <= 0xDFFF) return (hi - 0xD800) * 0x400 + (lo - 0xDC00) + 0x10000
    return -1
  }
  return s.length === 1 ? s.charCodeAt(0) : -1
}

// The drawn icon for a glyph string, or null when it falls back to the font.
function lookup(glyph) { return ICONS[codePoint(glyph)] || null }

if (typeof module !== "undefined") module.exports = { GRID: GRID, STROKE: STROKE, ICONS: ICONS, codePoint: codePoint, lookup: lookup }
