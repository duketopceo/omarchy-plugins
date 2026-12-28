// Island's Clipboard section (0.8.0 U5): rows from bin/island-clipboard, which
// reads the owner's CopyQ plugin. ES5, no Qt types; node tests load it.

// -> [{ index, fp, label }] with each label collapsed to one line; [] when the
// read failed or CopyQ is not available.
function rows(data) {
  if (!data || data.ok !== true || !data.rows || !data.rows.length) return []
  var out = []
  for (var i = 0; i < data.rows.length && out.length < 3; i++) {
    var r = data.rows[i]
    if (!r) continue
    var label = String(r.text === null || r.text === undefined ? "" : r.text).replace(/\s+/g, " ").replace(/^\s+|\s+$/g, "")
    if (label === "") continue
    out.push({ index: Number(r.index), fp: String(r.fp || ""), label: label })
  }
  return out
}

// The argv that copies one row back; [] for a row that cannot be copied.
function copyArgv(helper, row) {
  if (!row || !(row.index >= 0) || !/^[ti][0-9a-f]+:[0-9]+$/.test(String(row.fp || ""))) return []
  return [String(helper), "copy", String(Math.floor(row.index)), String(row.fp)]
}

if (typeof module !== "undefined") module.exports = { rows: rows, copyArgv: copyArgv }
