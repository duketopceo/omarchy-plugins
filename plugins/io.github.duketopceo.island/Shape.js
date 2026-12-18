// Path builder for the Island's one morphing body (KTD4). ES5, no Qt types.
//
// build(width, height, radius, ear, cutout) returns the body outline as plain
// segments, in a frame where x = 0 is the left tip of the left ear (so every
// coordinate is >= 0 and the item that draws it sits `inset` px left of the
// body edge):
//   cutout true  -> the body is fused to the top screen edge: a flat top run,
//                   a concave ear (a fillet of size `ear`) at each top corner,
//                   rounded bottom corners. `rim` is the sides and bottom only.
//   cutout false -> a closed four-corner capsule; `rim` is the whole outline.
// Corners are cubic curves with handle length K * r (K = 0.6, a little squarer
// than a circle's 0.5523, so they read as continuous-corner squircles).
// Segments: {t:"M",x,y} {t:"L",x,y} {t:"C",c1x,c1y,c2x,c2y,x,y} {t:"Z"}.

var K = 0.6

function _n(v) {
  var n = Number(v)
  return isFinite(n) && n > 0 ? n : 0
}

function _m(x, y) { return { t: "M", x: x, y: y } }
function _l(x, y) { return { t: "L", x: x, y: y } }
function _c(a, b, c, d, x, y) { return { t: "C", c1x: a, c1y: b, c2x: c, c2y: d, x: x, y: y } }

// Right edge down to the bottom-left corner, starting at (right, from): the
// shared sides-and-bottom run of both outlines.
function _sidesAndBottom(left, right, bottom, r, from) {
  var k = K * r
  return [
    _l(right, bottom - r),
    _c(right, bottom - r + k, right - r + k, bottom, right - r, bottom),
    _l(left + r, bottom),
    _c(left + r - k, bottom, left, bottom - r + k, left, bottom - r),
    _l(left, from)
  ]
}

function build(width, height, radius, ear, cutout) {
  var w = _n(width), h = _n(height)
  var r = Math.min(_n(radius), w / 2, h / 2)
  var e = cutout ? Math.min(_n(ear), Math.max(0, h - r)) : 0
  var ke = K * e, kr = K * r
  var fill, rim
  if (cutout) {
    var left = e, right = w + e
    fill = [_m(0, 0), _l(w + 2 * e, 0),
            _c(w + 2 * e - ke, 0, right, e - ke, right, e)]
      .concat(_sidesAndBottom(left, right, h, r, e))
      .concat([_c(left, e - ke, ke, 0, 0, 0), { t: "Z" }])
    rim = [_m(right, e)].concat(_sidesAndBottom(left, right, h, r, e))
  } else {
    fill = [_m(r, 0), _l(w - r, 0),
            _c(w - r + kr, 0, w, r - kr, w, r)]
      .concat(_sidesAndBottom(0, w, h, r, r))
      .concat([_c(0, r - kr, r - kr, 0, r, 0), { t: "Z" }])
    rim = fill
  }
  return { width: w, height: h, radius: r, ear: e, inset: e, fill: fill, rim: rim }
}

function _num(v) { return String(Math.round(v * 1000) / 1000) }

// SVG path data for a segment list, for QtQuick.Shapes PathSvg.
function svg(segs) {
  var out = []
  for (var i = 0; i < segs.length; i++) {
    var s = segs[i]
    if (s.t === "Z") out.push("Z")
    else if (s.t === "C") out.push("C " + [s.c1x, s.c1y, s.c2x, s.c2y, s.x, s.y].map(_num).join(" "))
    else out.push(s.t + " " + _num(s.x) + " " + _num(s.y))
  }
  return out.join(" ")
}

if (typeof module !== "undefined") module.exports = { K: K, build: build, svg: svg }
