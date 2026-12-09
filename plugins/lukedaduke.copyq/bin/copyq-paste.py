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
import re
import subprocess
import sys
from pathlib import Path

from copyq_config import config_path

HYPRCTL = os.environ.get("HYPRCTL_BIN", "/usr/bin/hyprctl")
UNIVERSAL = "universal"
NONE = "none"
# A chord reaches a Lua string literal, so keep it to keys and modifiers.
_SAFE_CHORD = re.compile(r"[A-Za-z0-9 +_\-]+")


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
        str(key).lower(): normalize_chord(value)
        for key, value in raw.items()
        if isinstance(value, str) and value.strip()
    }


def normalize_chord(value: str) -> str:
    """Fold a config value to canonical form so wording cannot miss a keyword.

    A value like " none " or "Universal" would otherwise become a literal chord
    keyed on the word, dispatch nothing, and return non-zero with no signal.
    """
    words = value.split()
    if not words:
        return ""
    joined = " ".join(words).lower()
    if joined in {NONE, UNIVERSAL}:
        return joined
    return " ".join(words).upper()


def active_window() -> dict:
    try:
        proc = subprocess.run(
            [HYPRCTL, "-j", "activewindow"],
            check=False,
            capture_output=True,
            timeout=3,
        )
        data = json.loads(proc.stdout or b"{}")
    except (OSError, subprocess.SubprocessError, ValueError):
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
    """Send one chord as down, a 50ms hold, then up.

    Both states go out in a single dispatch with the release on a compositor
    timer. Two separate dispatches leave a synthetic modifier held if the
    second one fails, and the callers swallow a non-zero exit.
    """
    parts = chord.split()
    if not parts:
        return False
    key = parts[-1]
    mods = " ".join(parts[:-1])
    if not _SAFE_CHORD.fullmatch(chord):
        return False
    down = f'hl.dsp.send_key_state({{ mods = "{mods}", key = "{key}", state = "down" }})'
    up = f'hl.dsp.send_key_state({{ mods = "{mods}", key = "{key}", state = "up" }})'
    return dispatch(
        f"function() hl.dispatch({down}) "
        f'hl.timer(function() hl.dispatch({up}) end, {{ timeout = 50, type = "oneshot" }}) end'
    )


def paste() -> int:
    # The default has no overrides, so the window lookup would only confirm
    # "universal" — skip the subprocess when there is nothing to match against.
    overrides = load_paste_apps()
    chord = resolve_chord(active_window() if overrides else {}, overrides)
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
