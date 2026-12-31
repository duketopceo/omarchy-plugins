#!/usr/bin/env python3
"""Emit CopyQ history as JSON for the Omarchy overlay.

Row providers (see PROVIDERS at the bottom) each emit the same entry dict
shape; main() merges them and prints one payload. The CopyQ history
provider uses a single `eval` dump for Pins + &clipboard (fast), then
fetches image thumbnails in parallel, content-keyed for cache hits.
Fixed CopyQ path; COPYQ_BIN override for tests.
"""
from __future__ import annotations

import json
import os
import re
import signal
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

_BIN = Path(__file__).resolve().parent
if str(_BIN) not in sys.path:
    sys.path.insert(0, str(_BIN))
from copyq_config import load as load_config
from copyq_fp import image_fp
from copyq_hotkeys import classify_secret, harvest_texts, list_overlay_entries

COPYQ = os.environ.get("COPYQ_BIN", "/usr/bin/copyq")
MAX_LIMIT = 200
MAX_READ = 8_192
# Caps a runaway eval dump. Full text travels up to TEXT_MAX per row now,
# so the cap sits above MAX_LIMIT * TEXT_MAX plus slack.
DUMP_MAX_BYTES = 1_500_000
MAX_IMAGE_PREVIEW = 2_000_000
TEXT_MAX = 4_096
CLIPBOARD_TAB = "&clipboard"
IMAGE_MIMES = (
    "image/png",
    "image/jpeg",
    "image/jpg",
    "image/webp",
    "image/bmp",
    "image/gif",
)
RUN_TIMEOUT = 3.0
HELPER_ALARM_SECS = 8
IMAGE_WORKERS = 4
ENV = {"PATH": "/usr/bin:/bin", "HOME": os.environ.get("HOME", "")}

# CopyQ script: dump previews in-process (one spawn). LIMIT and PINSTAB are
# substituted. fp is FNV-1a32 over UTF-16 code units — identical to
# copyq_fp.text_fp, so list-time and act-time fingerprints agree.
_DUMP_SCRIPT = r"""
function entryTags(i) {
  // CopyQ's native item tags. An absent plugin yields [] rather than failing
  // the whole dump, so the picker still lists rows without tag support.
  try { return plugins.itemtags.tags(i) || []; } catch (e) { return []; }
}
function fp(t) {
  var h = 2166136261;
  for (var i = 0; i < t.length; ++i) { h ^= t.charCodeAt(i); h = Math.imul(h, 16777619) >>> 0; }
  return "t" + h.toString(16) + ":" + t.length;
}
function dump(tabName, limit, pinned) {
  tab(tabName);
  var n = Math.min(count(), limit);
  var rows = [];
  for (var i = 0; i < n; ++i) {
    var fmts = str(read("?", i)).split("\n");
    var image = "";
    for (var f = 0; f < fmts.length; ++f) {
      var m = fmts[f];
      if (m.indexOf("image/") === 0) { image = m; break; }
    }
    if (image !== "") {
      rows.push({
        index: i,
        tab: tabName,
        pinned: pinned,
        type: "image",
        mime: image,
        fp: "",
        preview: "Image",
        text: "",
        tags: entryTags(i),
        previewPath: ""
      });
      continue;
    }
    var t = str(read(i));
    if (t.replace(/\s+/g, "") === "") continue;
    var one = t.replace(/\r/g, "").replace(/\n/g, " ");
    var trimmed = one.replace(/^\s+|\s+$/g, "");
    var keyish = /^(sk-|sk-or-v1-|sk-ant-|gh[pousr]_|github_pat_|xox[baprs]-|AIza|AKIA|Bearer\s)/i.test(trimmed);
    if (keyish && trimmed.length > 512) keyish = false;
    // Preview only: collapse whitespace runs and trim so rows align.
    var prev = one.replace(/\s+/g, " ").replace(/^ | $/g, "");
    if (!keyish && prev.length > 160) prev = prev.substring(0, 160) + "…";
    var text = keyish ? trimmed : t;
    if (text.length > TEXTMAX) text = text.substring(0, TEXTMAX);
    rows.push({
      index: i,
      tab: tabName,
      pinned: pinned,
      type: "text",
      mime: "text/plain",
      fp: fp(t),
      preview: keyish ? trimmed : prev,
      text: text,
      keyish: keyish,
      tags: entryTags(i),
      previewPath: ""
    });
  }
  return { rows: rows, total: count() };
}
var pinPack = { rows: [], total: 0 };
try { pinPack = dump(PINSTAB, LIMIT, true); } catch (e) { pinPack = { rows: [], total: 0 }; }
var remaining = LIMIT - pinPack.rows.length;
if (remaining < 1) remaining = 1;
var clipPack = dump("&clipboard", remaining, false);
var all = pinPack.rows.concat(clipPack.rows);
print(JSON.stringify({
  ok: true,
  pinCount: pinPack.total,
  clipCount: clipPack.total,
  count: pinPack.total + clipPack.total,
  entries: all
}));
"""


def _limit_from_argv(default: int) -> int:
    # `--bench N` must honour N: it used to swallow the count, so `--bench 200`
    # silently measured the 80-row default.
    args = [a for a in sys.argv[1:] if a != "--bench"]
    if not args:
        return default
    try:
        value = int(args[0])
    except ValueError:
        return default
    return max(1, min(value, MAX_LIMIT))


def _run(
    args: list[str],
    *,
    timeout: float = RUN_TIMEOUT,
    text: bool = True,
    max_bytes: int | None = None,
) -> subprocess.CompletedProcess[str] | subprocess.CompletedProcess[bytes]:
    """Run CopyQ with an optional stdout byte cap (kill child on overflow)."""
    if max_bytes is None:
        return subprocess.run(
            args,
            check=False,
            capture_output=True,
            text=text,
            timeout=timeout,
            env=ENV,
        )
    proc = subprocess.Popen(
        args,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=False,
        env=ENV,
    )
    assert proc.stdout is not None
    chunks: list[bytes] = []
    total = 0
    try:
        while True:
            block = proc.stdout.read(min(65_536, max_bytes + 1 - total))
            if not block:
                break
            total += len(block)
            if total > max_bytes:
                proc.kill()
                chunks.append(block[: max(0, max_bytes - (total - len(block)))])
                break
            chunks.append(block)
        stdout = b"".join(chunks)
        try:
            proc.wait(timeout=timeout)
        except subprocess.TimeoutExpired:
            proc.kill()
            proc.wait(timeout=1)
            raise
        stderr = proc.stderr.read() if proc.stderr else b""
    finally:
        if proc.poll() is None:
            proc.kill()
    if text:
        return subprocess.CompletedProcess(
            args,
            proc.returncode if proc.returncode is not None else 1,
            stdout.decode("utf-8", errors="replace"),
            stderr.decode("utf-8", errors="replace"),
        )
    return subprocess.CompletedProcess(
        args,
        proc.returncode if proc.returncode is not None else 1,
        stdout,
        stderr,
    )


def _preview(text: str) -> str:
    one = " ".join(text.split())
    if len(one) > 160:
        return one[:160] + "…"
    return one


def _preview_dir() -> Path:
    runtime = os.environ.get("XDG_RUNTIME_DIR")
    if not runtime:
        runtime = os.path.join(
            "/tmp", f"lukedaduke.copyq-{os.getuid()}-{os.getpid()}"
        )
    path = Path(runtime) / "lukedaduke.copyq"
    path.mkdir(parents=True, exist_ok=True, mode=0o700)
    try:
        os.chmod(path, 0o700)
    except OSError:
        pass
    return path


def _copyq_args(*parts: str, tab: str | None = None) -> list[str]:
    args = [COPYQ]
    if tab:
        args.extend(["tab", tab])
    args.extend(parts)
    return args


def _read_image(index: int, tab: str, mime: str) -> bytes | None:
    try:
        proc = _run(
            _copyq_args("read", mime, str(index), tab=tab),
            text=False,
            timeout=5.0,
            max_bytes=MAX_IMAGE_PREVIEW,
        )
    except (OSError, subprocess.TimeoutExpired):
        return None
    if not proc.stdout:
        return None
    return proc.stdout[:MAX_IMAGE_PREVIEW]


def _image_ext(mime: str) -> str:
    m = mime.lower()
    if "jpeg" in m or m.endswith("/jpg"):
        return "jpg"
    if "webp" in m:
        return "webp"
    if "gif" in m:
        return "gif"
    if "bmp" in m:
        return "bmp"
    return "png"


def _thumb_for_entry(entry: dict) -> None:
    """Fetch one image's bytes: set fp (content-keyed) and previewPath."""
    mime = str(entry.get("mime") or "")
    tab = str(entry.get("tab") or CLIPBOARD_TAB)
    try:
        index = int(entry.get("index"))
    except (TypeError, ValueError):
        return
    if mime not in IMAGE_MIMES and not mime.lower().startswith("image/"):
        return
    data = _read_image(index, tab, mime)
    if not data:
        return
    fp = image_fp(data)
    entry["fp"] = fp
    out = _preview_dir() / f"preview-{fp[1:]}.{_image_ext(mime)}"
    # Content-keyed name: same image → same file, no rewrite.
    if not out.exists():
        try:
            out.write_bytes(data)
        except OSError:
            return
    entry["previewPath"] = str(out)


def _dump_eval(limit: int, pins_tab: str) -> dict[str, object]:
    # Single-pass substitution: a pins tab named e.g. "TEXTMAX" must not be
    # mangled by a later replace.
    script = re.sub(
        r"\bLIMIT\b|\bPINSTAB\b|\bTEXTMAX\b",
        lambda m: {
            "LIMIT": str(limit),
            "PINSTAB": json.dumps(pins_tab),
            "TEXTMAX": str(TEXT_MAX),
        }[m.group(0)],
        _DUMP_SCRIPT,
    )
    try:
        proc = _run([COPYQ, "eval", "--", script], timeout=5.0, max_bytes=DUMP_MAX_BYTES)
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise RuntimeError(f"copyq_eval:{exc}") from exc
    raw = (proc.stdout or "").strip()
    if proc.returncode != 0 or not raw:
        err = (proc.stderr or "").strip() or f"exit:{proc.returncode}"
        raise RuntimeError(f"copyq_eval:{err}")
    try:
        payload = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise RuntimeError(f"copyq_eval:json:{exc}") from exc
    if not isinstance(payload, dict) or payload.get("ok") is not True:
        raise RuntimeError("copyq_eval:bad_payload")
    entries = payload.get("entries")
    if not isinstance(entries, list):
        raise RuntimeError("copyq_eval:bad_entries")
    image_entries = [
        e for e in entries if isinstance(e, dict) and e.get("type") == "image"
    ]
    if image_entries:
        with ThreadPoolExecutor(max_workers=IMAGE_WORKERS) as pool:
            list(pool.map(_thumb_for_entry, image_entries))
    return payload


# --- Row providers ---------------------------------------------------------
# A provider returns (entries, meta). Entries carry the shared row shape the
# overlay consumes; meta keys fold into the status payload. Register a new
# row source by adding it to PROVIDERS — nothing else in main() changes.


def _history_provider(cfg: dict, limit: int) -> tuple[list[dict], dict]:
    payload = _dump_eval(limit, str(cfg["pinsTab"]))
    entries = payload.get("entries")
    if not isinstance(entries, list):
        entries = []

    # Pull API-key shaped clips into the encrypted hot vault, then hide the
    # plaintext rows from the main list.
    candidates: list[str] = []
    kept: list[dict] = []
    for entry in entries:
        if not isinstance(entry, dict):
            continue
        text = str(entry.get("text") or entry.get("preview") or "")
        entry.pop("keyish", None)
        # Prefix alone is not enough: `sk-example` matches the eval hint
        # and fails classify_secret, so it must stay a normal row.
        if cfg["hotVault"] and classify_secret(text):
            candidates.append(text)
            continue
        if entry.get("type") == "text":
            # Leading spaces/newlines pushed rows out of line in the overlay.
            entry["preview"] = _preview(str(entry.get("preview") or text))
        kept.append(entry)

    meta: dict = {
        "pinCount": int(payload.get("pinCount") or 0),
        "clipCount": int(payload.get("clipCount") or 0),
    }

    if not cfg["hotVault"] or not candidates:
        return kept, meta

    try:
        harvest_texts(candidates, ttl_secs=int(cfg["hotVaultTtlSecs"]))
    except OSError:
        meta["hotError"] = "hot_vault_unavailable"
        # Keep the secret out of the payload, but do not pretend the clip vanished.
        for _text in candidates:
            kept.insert(
                0,
                {
                    "index": -1,
                    "tab": "hot",
                    "pinned": False,
                    "hot": False,
                    "type": "text",
                    "fp": "",
                    "preview": "Key hidden — vault unavailable",
                    "text": "",
                    "previewPath": "",
                    "mime": "text/plain",
                },
            )
    return kept, meta


def _hot_provider(cfg: dict, _limit: int) -> tuple[list[dict], dict]:
    if not cfg["hotVault"]:
        return [], {"hotCount": 0}
    try:
        rows = list_overlay_entries()
    except OSError:
        return [], {"hotCount": 0, "hotError": "hot_vault_unavailable"}
    # Hot rows pin to the top of the list, so they merge ahead of history
    # even though this provider runs last (harvest must happen first).
    return rows, {"hotCount": len(rows), "prepend": True}


PROVIDERS = (_history_provider, _hot_provider)


def main() -> int:
    bench = "--bench" in sys.argv
    t0 = time.monotonic()
    signal.signal(signal.SIGALRM, lambda *_: (_ for _ in ()).throw(SystemExit(1)))
    signal.alarm(HELPER_ALARM_SECS)
    try:
        if not os.path.isfile(COPYQ) or not os.access(COPYQ, os.X_OK):
            print(
                json.dumps({"ok": False, "error": "copyq_missing", "entries": []}),
                flush=True,
            )
            return 1

        cfg = load_config()
        limit = _limit_from_argv(int(cfg["rowLimit"]))

        merged: list[dict] = []
        meta: dict = {}
        error: str | None = None
        for provider in PROVIDERS:
            try:
                rows, pmeta = provider(cfg, limit)
            except RuntimeError as exc:
                error = str(exc)
                continue
            if pmeta.pop("prepend", False):
                merged = rows + merged
            else:
                merged.extend(rows)
            meta.update(pmeta)

        if error is not None and not merged and not meta.get("hotCount"):
            print(
                json.dumps({"ok": False, "error": error, "entries": []}),
                flush=True,
            )
            return 1

        payload: dict = {
            "ok": True,
            "entries": merged,
            "pinCount": meta.get("pinCount", 0),
            "clipCount": meta.get("clipCount", 0),
            "hotCount": meta.get("hotCount", 0),
            "count": int(meta.get("pinCount") or 0)
            + int(meta.get("clipCount") or 0)
            + int(meta.get("hotCount") or 0),
        }
        if meta.get("hotError"):
            payload["hotError"] = meta["hotError"]

        print(json.dumps(payload, ensure_ascii=False), flush=True)
        if bench:
            print(
                f"bench: {int((time.monotonic() - t0) * 1000)}ms "
                f"entries={len(merged)}",
                file=sys.stderr,
            )
        return 0
    finally:
        signal.alarm(0)


if __name__ == "__main__":
    raise SystemExit(main())
