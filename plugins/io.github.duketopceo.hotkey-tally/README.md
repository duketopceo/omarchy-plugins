# Hotkey Tally

A bar widget that answers "which of my keybindings do I actually use?"

Counts are aggregate and local: one JSON line per activation in
`~/.local/state/hotkey-tally/uses.jsonl`. Nothing is sent anywhere, and nothing
observes input — the tally only learns about activations that a binding
explicitly reports.

## Why binding counting is opt-in

Hyprland emits no event when a binding is dispatched. Its socket2 event stream
covers windows, workspaces, monitors, submaps and plugins; there is no `bind`
event, and the compositor offers no dispatch counter.

On this Omarchy build there is a second obstacle: `hyprctl binds -j` reports
**every** bind with `dispatcher: "__lua"` and an opaque internal `arg`, because
binds are declared in Lua. The original command cannot be recovered from that
output, so a binding cannot be wrapped after the fact by a generator.

Counting therefore has to happen where the bind is declared — in your own
`~/.config/hypr/bindings.lua`.

## Wiring a binding

```lua
local ok, tally = pcall(dofile, os.getenv("HOME") .. "/.config/omarchy/plugins/io.github.duketopceo.hotkey-tally/hotkey-tally.lua")
if not ok or type(tally) ~= "table" then tally = { bind = o.bind } end

-- counted
tally.bind("SUPER + SHIFT + W", "Omawrite", { launch = "omawrite" })
tally.bind("SUPER + M", "Blip iMessage", "blip-toggle")

-- untouched and uncounted
o.bind("SUPER + D", "Wisp push-to-talk (hold)", { launch = "wisp-trigger start" })
```

`tally.bind` records `(id, key, label, timestamp)` asynchronously and runs the same command
`o.bind` would have run. If the recording step fails it is silenced and the
original command still runs — a tally must never break a keybinding.

Binds inherited from `/usr/share/omarchy/` are **not countable**. They are
package-owned and must not be edited, and their commands are not recoverable
from `hyprctl`. To count one, shadow it explicitly:

```lua
hl.unbind("SUPER + SHIFT + N")
tally.bind("SUPER + SHIFT + N", "Editor", "omarchy-launch-editor")
```

## Using it

### Keybindings menu

`SUPER + K` opens the keybindings menu; `SUPER + SHIFT + K` orders it by usage when the local menu integration is installed. Type to filter, press Enter to run the shortcut, or Esc to close. A counted row ends in `×COUNT`.

A row the menu cannot tie to one command is shown but does nothing when picked.

To find the commands behind the rows, the menu runs your Hyprland Lua config each time its cache is out of date. While it does, `os.execute`, `os.remove`, `os.rename`, `os.tmpname`, `io.tmpfile`, and `io.open` or `io.output` for writing are stand-ins that change nothing, and `os.exit` ends the scan. A config that uses one is still listed, but is not cached, so it is read again on the next open. `io.popen` is real, because Omarchy's `require_all.lua`, `helpers.lua` and `keyboard.lua` need its output: **a command your config runs through `io.popen` does run on each scan.**

### Terminal list (TUI)

Open it with:

```
~/.config/omarchy/plugins/io.github.duketopceo.hotkey-tally/bin/hotkey-tally.py tui
```

```
s        toggle sort: a-z  <->  used
/        filter by key or action
r        reload from disk
q / Esc  quit
j / k    scroll one row
```

Rows read `KEY  xCOUNT  ACTION`. A question mark means no activation has been observed; it does not imply the binding is unused. Counts begin when a binding is wrapped.

## Key names on this MacBook Pro

The F-row is reported by Hyprland as `XF86*` symbols, because `fnmode=1` makes
the bare keys emit media codes and only `Fn+F<n>` emits a true F-key. The fork
maps those back to what is printed on the keyboard:

| Emitted symbol | Shown as | Physical key |
|---|---|---|
| `XF86MonBrightnessDown` | `F1` | brightness down |
| `XF86MonBrightnessUp` | `F2` | brightness up |
| `XF86LaunchA` | `F3` | Mission Control |
| `XF86LaunchB` | `F4` | Spotlight |
| `XF86AudioMicMute` | `F5` | dictation / mic |
| `XF86AudioPrev` | `F7` | previous track |
| `XF86AudioPlay` / `XF86AudioPause` | `F8` | play / pause |
| `XF86AudioNext` | `F9` | next track |
| `XF86AudioMute` | `F10` | mute |
| `XF86AudioLowerVolume` | `F11` | volume down |
| `XF86AudioRaiseVolume` | `F12` | volume up |

F6 (Do Not Disturb) emits nothing on this hardware, so it has no binding.
Symbols with no key on a MacBook Pro — `Eject`, `Calculator`, `Touchpad*`,
`KbdBrightness*`, `KbdLightOnOff` — are labelled `(no key)` rather than being
presented as real buttons. `XF86PowerOff` is `POWER (Touch ID)`.

## Files

| Path | Role |
|---|---|
| `bin/hotkey-tally.py` | `record`, `list`, `annotate`, `prune`, `reset` |
| `hotkey-tally.lua` | `tally.bind` / `tally.wrap` helpers for `bindings.lua` |
| `Panel.qml` | bar glyph (total) + filterable ranked list |
| `tests/` | behaviour tests, run with `uv run --with pytest python -m pytest tests/` |

## CLI

```
hotkey-tally.py record --id ID --key "SUPER + T" --label "Terminal"
hotkey-tally.py list [--all] [--json] [--limit N] [--search TEXT]
hotkey-tally.py tui [--sort config|used]
hotkey-tally.py annotate [--sort priority|used]   # filters menu records on stdin
hotkey-tally.py prune --keep 50000
hotkey-tally.py reset
```

Rows are pruned to the newest 50,000 by `prune`, or on write when
`HOTKEY_TALLY_PRUNE=1`.

## Privacy boundary

- The recorded row schema is fixed to `{id, key, label, ts}`; a test asserts it.
- No text, clipboard content, window titles, or command arguments are stored.
- No network access from any file here.
- A binding you do not wrap is invisible to this plugin.

## Shortcut identities

Counts are attributed to a normalized key and action together. Existing event rows with a key are reinterpreted using that identity. The `annotate` command joins counts to tab-separated keybinding-menu records; `--sort used` orders measured rows first. Only explicitly wrapped shortcuts are recorded.

If Hyprland reports a binding without a key, `list --all` and the TUI show no count for it. The panel and plain `list` show recorded shortcuts only, under the key they were recorded with. An old record is not guessed onto a live binding, because the shortcut may have changed since.
