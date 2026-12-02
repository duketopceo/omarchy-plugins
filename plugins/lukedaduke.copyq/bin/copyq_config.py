#!/usr/bin/env python3
"""Shared config for the CopyQ plugin helpers.

Reads $XDG_CONFIG_HOME/lukedaduke.copyq/config.json (or ~/.config/lukedaduke.copyq/config.json).
Missing file or bad JSON yields defaults — config is opt-in, never required.
"""
from __future__ import annotations

import json
import os
from pathlib import Path

DEFAULTS: dict = {
    "rowLimit": 80,
    "pinsTab": "Pins",
    "hotVault": True,
    "hotVaultTtlSecs": 30 * 60,
    # Per-app paste chord overrides, keyed by window class or "tag:<name>".
    # Values: "universal" (defer to Omarchy), an explicit chord like
    # "CTRL SHIFT V", or "none" (copy only). See bin/copyq-paste.py.
    "pasteApps": {},
}


def config_path() -> Path:
    xdg = os.environ.get("XDG_CONFIG_HOME")
    base = Path(xdg) if xdg else Path(os.environ.get("HOME", "/tmp")) / ".config"
    return base / "lukedaduke.copyq" / "config.json"


def load() -> dict:
    cfg = dict(DEFAULTS)
    try:
        raw = config_path().read_text()
        data = json.loads(raw)
    except (OSError, json.JSONDecodeError, UnicodeDecodeError):
        return cfg
    if not isinstance(data, dict):
        return cfg
    for key in DEFAULTS:
        if key in data and type(data[key]) is type(DEFAULTS[key]):
            cfg[key] = data[key]
    return cfg
