#!/usr/bin/env python3
"""Paste the clipboard into the focused window, with per-app chord overrides.

Omarchy already picks the right chord per app: `o.universal_paste` sends Ctrl+V,
and Ctrl+Shift+V when the focused window carries the `terminal` tag. That
already covers terminals, so this helper defers to it by default.

The override exists for the gaps where that heuristic is wrong for a specific
app — a TUI that is not tagged terminal, an app that needs the literal chord, or
one that should never auto-paste. Configured per class (or tag) in
`$XDG_CONFIG_HOME/lukedaduke.copyq/config.json`:

    "pasteApps": {
      "foot": "universal",          # defer to Omarchy (default behaviour)
      "SomeTui": "CTRL SHIFT V",    # explicit chord
      "slack": "none"               # copy only, never synthesise a paste
    }

Never types the clip. Typing turns every newline into Return, which submits a
multi-line clip line by line.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import time
from pathlib import Path

HYPRCTL = os.environ.get("HYPRCTL_BIN", "/usr/bin/hyprctl")
UNIVERSAL = "universal"
NONE = "none"
KEY_GAP_SECS = 0.05


def config_path() -> Path:
    xdg = os.environ.get("XDG_CONFIG_HOME")
    base = Path(xdg) if xdg else Path(os.environ.get("HOME", "/tmp")) / ".config"
    return base / "lukedaduke.copyq" / "config.json"


def load_paste_apps() -> dict[str, str]:
    """Per-app paste overrides. Missing or malformed config yields {}."""
    try:
        data = json.loads(config_path().read_text())
    except (OSError, json.JSONDecodeError, UnicodeDecodeError):
        return {}
    if not isinstance(data, dict):
        return {}
    raw = data.get("pasteApps")
    if not isinstance(raw, dict):
        return {}
    return {
        str(key).lower(): str(value)
        for key, value in raw.items()
        if isinstance(value, str) and value.strip()
    }


def active_window() -> dict:
    try:
        proc = subprocess.run(
            [HYPRCTL, "-j", "activewindow"],
            check=False,
            capture_output=True,
            timeout=3,
        )
        data = json.loads(proc.stdout or b"{}")
    except (OSError, subprocess.SubprocessError, json.JSONDecodeError, ValueError):
        return {}
    return data if isinstance(data, dict) else {}


def resolve_chord(window: dict, overrides: dict[str, str]) -> str:
    """Class match wins over tag match; both fall back to Omarchy's heuristic."""
    window_class = str(window.get("class") or "").lower()
    if window_class and window_class in overrides:
        return overrides[window_class]
    for tag in window.get("tags") or []:
        name = str(tag).rstrip("*").lower()
        if f"tag:{name}" in overrides:
            return overrides[f"tag:{name}"]
    return UNIVERSAL


def dispatch(expression: str) -> bool:
    try:
        proc = subprocess.run(
            [HYPRCTL, "dispatch", expression],
            check=False,
            capture_output=True,
            timeout=3,
        )
    except (OSError, subprocess.SubprocessError):
        return False
    return proc.returncode == 0


def send_chord(chord: str) -> bool:
    """Split "CTRL SHIFT V" into a mods string and key; send down then up."""
    parts = chord.split()
    if not parts:
        return False
    key = parts[-1]
    mods = " ".join(parts[:-1])
    down = dispatch(
        f'hl.dsp.send_key_state({{ mods = "{mods}", key = "{key}", state = "down" }})'
    )
    if not down:
        return False
    time.sleep(KEY_GAP_SECS)
    return dispatch(
        f'hl.dsp.send_key_state({{ mods = "{mods}", key = "{key}", state = "up" }})'
    )


def paste() -> int:
    chord = resolve_chord(active_window(), load_paste_apps())
    if chord.lower() == NONE:
        return 0
    if chord.lower() == UNIVERSAL:
        return 0 if dispatch("o.universal_paste") else 1
    return 0 if send_chord(chord) else 1


def main(argv: list[str] | None = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    if args and args[0] in {"--help", "-h"}:
        print(__doc__.strip())
        return 0
    if args and args[0] == "--resolve":
        window = active_window()
        print(resolve_chord(window, load_paste_apps()))
        return 0
    return paste()


if __name__ == "__main__":
    raise SystemExit(main())
