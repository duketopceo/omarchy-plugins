#!/usr/bin/env python3
"""Resolve a CopyQ row by stored index + content fingerprint.

Clipboard churn shifts indexes between the overlay's list and the act.
verify at the stored index first; on mismatch, a bounded eval scan
re-locates the row by fingerprint. Prints the resolved index, or exits
non-zero when the content is gone — callers must never act on a miss.

  copyq-locate.py --tab <name> --index <n> --fp <fp>

COPYQ_BIN override honored like the other helpers.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
from pathlib import Path

_BIN = Path(__file__).resolve().parent
if str(_BIN) not in sys.path:
    sys.path.insert(0, str(_BIN))
from copyq_fp import MAX_SCAN_ROWS, image_fp, is_image_fp

COPYQ = os.environ.get("COPYQ_BIN", "/usr/bin/copyq")
ENV = {"PATH": "/usr/bin:/bin", "HOME": os.environ.get("HOME", "")}
RUN_TIMEOUT = 3.0

# Resolve a text fingerprint in one eval: try the hint index first, then a
# bounded scan. Math.imul is required — `h * 16777619` silently degrades to
# float64 past 2^53 and diverges from Python's exact FNV. No quit() in this
# engine; `break` and a single print keep exit codes clean.
_FIND_TEXT_SCRIPT = r"""
function fp(t) {
  var h = 2166136261;
  for (var i = 0; i < t.length; ++i) { h ^= t.charCodeAt(i); h = Math.imul(h, 16777619) >>> 0; }
  return "t" + h.toString(16) + ":" + t.length;
}
function isImageRow(i) {
  var fmts = str(read("?", i)).split("\n");
  for (var f = 0; f < fmts.length; ++f) {
    if (fmts[f].indexOf("image/") === 0) return true;
  }
  return false;
}
tab(TABNAME);
var want = WANTFP;
var hint = HINTIDX;
var n = Math.min(count(), SCANMAX);
var found = -1;
if (hint >= 0 && hint < count() && !isImageRow(hint) && fp(str(read(hint))) === want) {
  found = hint;
}
for (var i = 0; found < 0 && i < n; ++i) {
  if (isImageRow(i)) continue;
  if (fp(str(read(i))) === want) { found = i; break; }
}
print(String(found));
"""

# Same walk for image rows: emit index+mime for each, Python hashes bytes.
_FIND_IMAGE_SCRIPT = r"""
tab(TABNAME);
var n = Math.min(count(), SCANMAX);
var rows = [];
for (var i = 0; i < n; ++i) {
  var fmts = str(read("?", i)).split("\n");
  for (var f = 0; f < fmts.length; ++f) {
    if (fmts[f].indexOf("image/") === 0) { rows.push({index: i, mime: fmts[f]}); break; }
  }
}
print(JSON.stringify(rows));
"""


def _run(args: list[str], *, timeout: float = RUN_TIMEOUT, text: bool = True):
    return subprocess.run(
        args, check=False, capture_output=True, text=text, timeout=timeout, env=ENV
    )


def _verify_image(index: int, tab: str, fp: str) -> bool:
    """Read the row at index and compare its image bytes to fp."""
    fmts = _run([COPYQ, "tab", tab, "read", "?", str(index)], timeout=2.0)
    mime = ""
    for line in (fmts.stdout or "").splitlines():
        if line.startswith("image/"):
            mime = line
            break
    if not mime:
        return False
    proc = _run(
        [COPYQ, "tab", tab, "read", mime, str(index)], timeout=3.0, text=False
    )
    data = proc.stdout if isinstance(proc.stdout, bytes) else b""
    return bool(data) and image_fp(data) == fp


def _render(script: str, subs: dict[str, str]) -> str:
    """Single-pass substitution: inserted values are never rescanned, so a
    tab name or fp that happens to match a placeholder survives verbatim."""
    pattern = "|".join(rf"\b{re.escape(k)}\b" for k in subs)
    return re.sub(pattern, lambda m: subs[m.group(0)], script)


def _locate_text(tab: str, index: int, fp: str) -> int:
    script = _render(
        _FIND_TEXT_SCRIPT,
        {
            "TABNAME": json.dumps(tab),
            "WANTFP": json.dumps(fp),
            "HINTIDX": str(index),
            "SCANMAX": str(MAX_SCAN_ROWS),
        },
    )
    proc = _run([COPYQ, "eval", "--", script], timeout=5.0)
    if proc.returncode != 0:
        return -1
    try:
        return int((proc.stdout or "").strip() or "-1")
    except ValueError:
        return -1


def _scan_image(tab: str, fp: str) -> int:
    script = _render(
        _FIND_IMAGE_SCRIPT,
        {"TABNAME": json.dumps(tab), "SCANMAX": str(MAX_SCAN_ROWS)},
    )
    proc = _run([COPYQ, "eval", "--", script], timeout=5.0)
    if proc.returncode != 0:
        return -1
    try:
        rows = json.loads(proc.stdout or "[]")
    except json.JSONDecodeError:
        return -1
    for row in rows if isinstance(rows, list) else []:
        try:
            idx = int(row["index"])
            mime = str(row["mime"])
        except (KeyError, TypeError, ValueError):
            continue
        data = _run(
            [COPYQ, "tab", tab, "read", mime, str(idx)], timeout=3.0, text=False
        )
        payload = data.stdout if isinstance(data.stdout, bytes) else b""
        if payload and image_fp(payload) == fp:
            return idx
    return -1


def locate(tab: str, index: int, fp: str) -> int:
    if is_image_fp(fp):
        if _verify_image(index, tab, fp):
            return index
        return _scan_image(tab, fp)
    return _locate_text(tab, index, fp)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Resolve a CopyQ row by fingerprint")
    parser.add_argument("--tab", default="&clipboard")
    parser.add_argument("--index", type=int, required=True)
    parser.add_argument("--fp", required=True)
    args = parser.parse_args(argv)

    if not os.path.isfile(COPYQ) or not os.access(COPYQ, os.X_OK):
        return 1
    try:
        resolved = locate(args.tab, args.index, args.fp)
    except (OSError, subprocess.TimeoutExpired):
        return 1
    if resolved < 0:
        return 1
    print(resolved)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
