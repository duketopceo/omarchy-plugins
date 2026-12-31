# machine/

Index of the `omarchy` laptop so another agent can rebuild it.

Start at [INDEX.md](INDEX.md), then follow [RESTORE.md](RESTORE.md).

| File | What |
|---|---|
| `INDEX.md` | Inventory |
| `RESTORE.md` | Ordered restore steps + paste prompt |
| `bar-layout.json` | Sanitized Omarchy bar + idle |
| `plugins.json` | First-party + marketplace plugin remotes |
| `packages-explicit.txt` | `pacman -Qe` names |
| `packages-foreign.txt` | AUR/foreign names |
| `mise.toml` | mise tools pin |
| `bin/yay` | yay guard: no sudo loop without a terminal |
| `bin/omarchy-menu-keybindings` | fork of the Omarchy keybindings menu with hotkey-tally counts and `--sort=used`; re-diff after `omarchy update` |
| `bin/homeindex` | Omarchy menu helper for `~/INDEX.md`, lanes and the home-index audit |

Secrets are not here. Private config: `duketopceo/dotfiles`. Agent constitution: `duketopceo/luke-agents`.

## homeindex menu entry

`bin/homeindex` replaces the old `lukedaduke.homeindex` plugin (a plugin was
the wrong shape for a menu script). Link it onto PATH, then add an entry to
`~/.config/omarchy/extensions/omarchy-menu.jsonc`:

```bash
ln -sf "$PWD/machine/bin/homeindex" ~/.local/bin/homeindex
```

```jsonc
"home-index": {
  "icon": "󰋜",
  "label": "Home Index",
  "description": "Open ~/INDEX.md (homeindex open <lane> | audit | rebuild)",
  "when": "command -v homeindex",
  "action": "homeindex open"
}
```

Missing tools, timeouts and missing lanes become a notification (stderr when
`notify-send` is absent) and exit 0, so the menu never shows a traceback.
