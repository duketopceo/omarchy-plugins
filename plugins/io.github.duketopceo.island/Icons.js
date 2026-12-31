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
  0xF03E4: { name: "pause", fill: true, d: "M7 5.5h2.5v13H7zM14.5 5.5H17v13h-2.5z" },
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
  0xF075A: { name: "music", fill: false, d: "M9 17.5V6.5l10-2v11M9 17.5a2.5 2.5 0 1 1-5 0a2.5 2.5 0 1 1 5 0zM19 15.5a2.5 2.5 0 1 1-5 0a2.5 2.5 0 1 1 5 0z" },
  0xF0009: { name: "person", fill: false, d: "M12 3.5a8.5 8.5 0 1 0 0 17a8.5 8.5 0 1 0 0-17zM12 7.5a2.8 2.8 0 1 0 0 5.6a2.8 2.8 0 1 0 0-5.6zM6.5 18a6.5 4.5 0 0 1 11 0" },
  0xF0079: { name: "battery", fill: false, d: "M5 7h12a1.5 1.5 0 0 1 1.5 1.5v7a1.5 1.5 0 0 1-1.5 1.5H5a1.5 1.5 0 0 1-1.5-1.5v-7A1.5 1.5 0 0 1 5 7zM21 10.5v3M6.5 10v4M9.5 10v4M12.5 10v4M15.5 10v4" },
  0xF0084: { name: "battery-charging", fill: false, d: "M7.5 7H5a1.5 1.5 0 0 0-1.5 1.5v7A1.5 1.5 0 0 0 5 17h1.5M15 7h2a1.5 1.5 0 0 1 1.5 1.5v7a1.5 1.5 0 0 1-1.5 1.5h-3M21 10.5v3M12.5 5.5L8 12.5h6L9.5 19" },
  0xF00AF: { name: "bluetooth", fill: false, d: "M7 7.5l10 9-5 4.5V3l5 4.5-10 9" },
  0xF00DF: { name: "brightness", fill: false, d: "M12 8a4 4 0 1 0 0 8a4 4 0 1 0 0-8zM12 2.5V5M12 19v2.5M2.5 12H5M19 12h2.5M5.3 5.3l1.8 1.8M16.9 16.9l1.8 1.8M18.7 5.3l-1.8 1.8M7.1 16.9l-1.8 1.8" },
  0xF00ED: { name: "calendar", fill: false, d: "M5 5.5h14A1.5 1.5 0 0 1 20.5 7v12a1.5 1.5 0 0 1-1.5 1.5H5A1.5 1.5 0 0 1 3.5 19V7A1.5 1.5 0 0 1 5 5.5zM3.5 10h17M8 3v4.5M16 3v4.5" },
  0xF0100: { name: "camera", fill: false, d: "M4.5 7.5H8L9.5 5h5L16 7.5h3.5A1.5 1.5 0 0 1 21 9v9a1.5 1.5 0 0 1-1.5 1.5h-15A1.5 1.5 0 0 1 3 18V9a1.5 1.5 0 0 1 1.5-1.5zM12 9.5a3.5 3.5 0 1 0 0 7a3.5 3.5 0 1 0 0-7z" },
  0xF0150: { name: "clock", fill: false, d: "M12 3.5a8.5 8.5 0 1 0 0 17a8.5 8.5 0 1 0 0-17zM12 7.5V12l3.5 2" },
  0xF018F: { name: "copy", fill: false, d: "M9 8h10a1 1 0 0 1 1 1v10a1 1 0 0 1-1 1H9a1 1 0 0 1-1-1V9a1 1 0 0 1 1-1zM16 5a1 1 0 0 0-1-1H5a1 1 0 0 0-1 1v10a1 1 0 0 0 1 1h.5" },
  0xF01DA: { name: "download", fill: false, d: "M12 4v11M7.5 10.5L12 15l4.5-4.5M4.5 16.5V19a1 1 0 0 0 1 1h13a1 1 0 0 0 1-1v-2.5" },
  0xF0200: { name: "ethernet", fill: false, d: "M4 6.5h16V15h-3.5v3h-9v-3H4zM8 6.5V10M10.7 6.5V10M13.3 6.5V10M16 6.5V10" },
  0xF0210: { name: "fan", fill: false, d: "M12 10.3a1.7 1.7 0 1 0 0 3.4a1.7 1.7 0 1 0 0-3.4zM11.5 10.3C9 7.5 9.5 3.5 12.5 3.5C15.5 3.5 16 7.5 13.3 10.6M13.7 11.5C16.5 9 20.5 9.5 20.5 12.5C20.5 15.5 16.5 16 13.4 13.3M12.5 13.7C15 16.5 14.5 20.5 11.5 20.5C8.5 20.5 8 16.5 10.7 13.4M10.3 12.5C7.5 15 3.5 14.5 3.5 11.5C3.5 8.5 7.5 8 10.6 10.7" },
  0xF0241: { name: "bolt", fill: false, d: "M13.5 3L5.5 13.5H11L10.5 21l8-10.5H13z" },
  0xF02CB: { name: "headphones", fill: false, d: "M4.5 16v-3.5a7.5 7.5 0 0 1 15 0V16M4.5 14.5H7a1 1 0 0 1 1 1V19a1 1 0 0 1-1 1H6a1.5 1.5 0 0 1-1.5-1.5zM19.5 14.5H17a1 1 0 0 0-1 1V19a1 1 0 0 0 1 1h1a1.5 1.5 0 0 0 1.5-1.5z" },
  0xF030C: { name: "keyboard", fill: false, d: "M4 6.5h16A1.5 1.5 0 0 1 21.5 8v8a1.5 1.5 0 0 1-1.5 1.5H4A1.5 1.5 0 0 1 2.5 16V8A1.5 1.5 0 0 1 4 6.5zM6 10h.5M9 10h.5M12 10h.5M15 10h.5M17.5 10h.5M8 14h8" },
  0xF032A: { name: "leaf", fill: false, d: "M6.5 18C3 11.5 9 5 20 4.5C20.5 15.5 13 21 6.5 18M4.5 20.5C7 15.5 10.5 12 14.5 9.5" },
  0xF035B: { name: "memory", fill: false, d: "M3.5 7.5h17v8h-17zM6.5 15.5V18M9.5 15.5V18M14.5 15.5V18M17.5 15.5V18M7.5 10v3M12 10v3M16.5 10v3" },
  0xF0369: { name: "message", fill: false, d: "M5 4.5h14A1.5 1.5 0 0 1 20.5 6v9a1.5 1.5 0 0 1-1.5 1.5h-9L5.5 20v-3.5H5A1.5 1.5 0 0 1 3.5 15V6A1.5 1.5 0 0 1 5 4.5zM7.5 9h9M7.5 12.5h6" },
  0xF036D: { name: "mic-off", fill: false, d: "M9 6.5a3 3 0 0 1 6 0V10M9 9v2a3 3 0 0 0 4.7 2.5M5.5 11a6.5 6.5 0 0 0 10.5 5.1M18.5 11a6.5 6.5 0 0 1-.6 2.7M12 17.5v3M3.5 3.5l17 17" },
  0xF0379: { name: "display", fill: false, d: "M4 4.5h16A1.5 1.5 0 0 1 21.5 6v9a1.5 1.5 0 0 1-1.5 1.5H4A1.5 1.5 0 0 1 2.5 15V6A1.5 1.5 0 0 1 4 4.5zM12 16.5V20M8 20h8" },
  0xF03CC: { name: "open", fill: false, d: "M10 6H6a1.5 1.5 0 0 0-1.5 1.5V18A1.5 1.5 0 0 0 6 19.5h10.5A1.5 1.5 0 0 0 18 18v-4M14 4.5h5.5V10M19.5 4.5L11 13" },
  0xF03D8: { name: "palette", fill: false, d: "M12 3.5a8.5 8.5 0 1 0 0 17c1.5 0 2-1.1 1.5-2.2c-.6-1.4 .2-2.8 1.8-2.8H18a2.5 2.5 0 0 0 2.5-2.5c0-5.2-3.8-9.5-8.5-9.5zM7.5 11h.5M9.5 7.5h.5M14 7.5h.5M17 11h.5" },
  0xF0425: { name: "power", fill: false, d: "M12 3.5v8M7.5 6.5a8 8 0 1 0 9 0" },
  0xF0493: { name: "settings", fill: false, d: "M10.2 5.2L10.7 3.1L13.3 3.1L13.8 5.2L15.5 5.9L17.4 4.8L19.2 6.6L18.1 8.5L18.8 10.2L20.9 10.7L20.9 13.3L18.8 13.8L18.1 15.5L19.2 17.4L17.4 19.2L15.5 18.1L13.8 18.8L13.3 20.9L10.7 20.9L10.2 18.8L8.5 18.1L6.6 19.2L4.8 17.4L5.9 15.5L5.2 13.8L3.1 13.3L3.1 10.7L5.2 10.2L5.9 8.5L4.8 6.6L6.6 4.8L8.5 5.9zM12 9a3 3 0 1 0 0 6a3 3 0 1 0 0-6z" },
  0xF04C5: { name: "speedometer", fill: false, d: "M4.5 18a8.5 8.5 0 1 1 15 0zM12 14l4-4.5" },
  0xF051F: { name: "hourglass", fill: false, d: "M6.5 3.5h11M6.5 20.5h11M8 3.5V7c0 2.5 4 3.5 4 5c0 1.5-4 2.5-4 5v3.5M16 3.5V7c0 2.5-4 3.5-4 5c0 1.5 4 2.5 4 5v3.5" },
  0xF057E: { name: "volume", fill: false, d: "M4 9.5h3.5L12 5.5v13l-4.5-4H4zM15.5 9a4 4 0 0 1 0 6M18 6.5a7.5 7.5 0 0 1 0 11" },
  0xF0581: { name: "volume-off", fill: false, d: "M4 9.5h3.5L12 5.5v13l-4.5-4H4zM15.5 9.5l5 5M20.5 9.5l-5 5" },
  0xF0582: { name: "vpn", fill: false, d: "M12 3l7.5 3v5c0 5-3.2 8.3-7.5 10c-4.3-1.7-7.5-5-7.5-10V6zM12 8.5a1.8 1.8 0 1 0 0 3.6a1.8 1.8 0 1 0 0-3.6zM12 12.1V16" },
  0xF05A9: { name: "wifi", fill: false, d: "M3 9a13.5 13.5 0 0 1 18 0M6 12.5a9 9 0 0 1 12 0M9 16a4.5 4.5 0 0 1 6 0M12 19.5v.1" },
  0xF05D1: { name: "balance", fill: false, d: "M12 4v16M7.5 20h9M4.5 7h15M4.5 7L2 13a2.8 2.8 0 0 0 5 0zM19.5 7L17 13a2.8 2.8 0 0 0 5 0z" },
  0xF061A: { name: "chip", fill: false, d: "M7 7h10v10H7zM10 10h4v4h-4zM9.5 3.5V7M14.5 3.5V7M9.5 17v3.5M14.5 17v3.5M3.5 9.5H7M3.5 14.5H7M17 9.5h3.5M17 14.5h3.5" },
  0xF062E: { name: "sliders", fill: false, d: "M4 6.5h9M17 6.5h3M15 4.5v4M4 12h3M11 12h9M9 10v4M4 17.5h9M17 17.5h3M15 15.5v4" },
  0xF06B0: { name: "update", fill: false, d: "M19.5 12a7.5 7.5 0 1 1-2.2-5.3M19.5 3.5v4h-4M12 8v4.5l3 1.5" }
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
