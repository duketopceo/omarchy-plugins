# AGENTS.md — CopyQ (`lukedaduke.copyq`)

> This file is the agent entry point for this repo.
> Full agent context lives at: https://github.com/duketopceo/luke-agents

Inherits from [luke-agents/AGENTS.md](https://github.com/duketopceo/luke-agents/blob/main/AGENTS.md). This file specializes; it does not replace.

## What This Repo Does

Paste-like Omarchy Quickshell overlay for clipboard history. Stock CopyQ owns
capture, history storage, and MCP. This plugin is the theme-native picker:
one centered history window, pins, image thumbs, and a ~30m Fernet hot
vault for API-key-shaped clips.

## Provenance — edit in the umbrella, not here

This repo is the published subtree of
[`duketopceo/omarchy-plugins`](https://github.com/duketopceo/omarchy-plugins) at
`plugins/lukedaduke.copyq/`. `scripts/publish.sh` runs `git subtree split` and
fast-forwards this repo's `main`. **A commit made directly here is deleted on the
next publish.** Make the change in the umbrella, then
`scripts/publish.sh lukedaduke.copyq`.

## Layout

| Path | Role |
|---|---|
| `manifest.json` | Plugin contract. `kinds: ["overlay"]`, `entryPoints.overlay` |
| `Overlay.qml` | Picker UI (one centered window) |
| `Query.js` | Pure filter-query parser/matcher for the overlay (`tag:`, `pinned:`, `type:`, `hot:` + free text); ES5, node-tested |
| `bin/copyq-list.py` | Pins + clipboard JSON; harvests key-shaped clips into hot vault; parallel image thumbs; carries CopyQ item `tags` |
| `bin/copyq-locate.py` | Verify or re-locate a row by content fingerprint (`--fp`) |
| `bin/copyq_fp.py` | FNV-1a32 text / sha256 image fingerprints, shared list↔act |
| `bin/copyq_config.py` | `~/.config/lukedaduke.copyq/config.json` loader (defaults when absent) |
| `bin/copyq_hotkeys.py` | Fernet vault under `$XDG_RUNTIME_DIR` (~30m TTL); list/activate/drop |
| `bin/copyq-activate.sh` | `select` + optional `paste` by index/tab; `--fp` verifies content first; `--hot-id` for vault |
| `bin/copyq-paste.py` | Sends the paste chord for the focused app; per-app overrides from `pasteApps` |
| `bin/copyq-remove.sh` | Remove by index/tab (`--fp` verifies first), or drop vault entry via `--hot-id` |
| `bin/copyq-pin.sh` | Pin clipboard row into the pins tab (`--pins-tab`, default `Pins`), or unpin |
| `bin/copyq-tag.sh` | Add/remove/clear a CopyQ native item tag (`plugins.itemtags`) by index/tab, `--fp` verifies first |

## Runtime Contract

- Overlay kind: summon/hide via `omarchy-shell shell summon|hide lukedaduke.copyq`.
- One window only. A legacy `{"mode":"cursor"}` payload opens the same window.
- Theme only through `qs.Commons` `Color` / `Style` — no hardcoded theme hex.
- Fixed `/usr/bin/copyq` and `/usr/bin/python3` (helpers honor `COPYQ_BIN` for tests).
- Every `Text` that binds clip or status strings uses `textFormat: Text.PlainText`.
- Dismiss goes through `shell.hide(manifest.id)`. Do not call `copyq toggle` /
  `copyq show` from the overlay.
- Clipboard tab is `&clipboard`; pins live in the configured tab (default `Pins`).
- Row delete is always explicit (`Ctrl+Del` / `Shift+Backspace`) — typing can never delete.
- Activate/remove/pin/tag carry `--fp` fingerprints so clipboard churn cannot retarget an act.
- Tags are CopyQ native item tags (`plugins.itemtags`), never a sidecar store. Tag
  names are normalised to `a-z 0-9 . _ + -` before reaching the Lua literal, both in
  `bin/copyq-tag.sh` and in the overlay's `Ctrl+T` prompt.
- Filter operators (`tag:`, `pinned:`, `type:`, `hot:`) live only in `Query.js`; the
  overlay must not reimplement matching. A token that is not a valid operator stays
  free text (see "Search operators" in `README.md`).
- Paste never types the clip. `copyq paste` cannot synthesize a chord on Wayland, so
  `bin/copyq-paste.py` sends one instead. Default is Omarchy's `o.universal_paste`
  (Ctrl+V, Ctrl+Shift+V on the `terminal` tag). `wtype` turns every `\n` into Return
  and submits multi-line clips line by line, so it must never be the fallback.
- Per-app override: `pasteApps` in `~/.config/lukedaduke.copyq/config.json`, keyed by
  window class or `tag:<name>`. Values: `"universal"`, an explicit chord
  (`"CTRL SHIFT V"`), or `"none"` (copy only). Class beats tag; both beat the default.

## Agent Instructions

- Do not fork or patch the CopyQ package for UI.
- Do not add a second clipboard watcher.
- Keep SUPER+C / SUPER+V as Omarchy universal copy/paste; this plugin owns history chords only.
- Keep SUPER+ALT+V silent (`copyq next`) — no toast.
