# CopyQ Clipboard

Paste-like Omarchy clipboard overlay backed by stock CopyQ. History and MCP stay
in CopyQ; this plugin is the picker surface and follows the active Omarchy theme
via `qs.Commons` Color / Style.

## Install

```bash
omarchy plugin add https://github.com/duketopceo/omarchy-copyq
omarchy plugin enable lukedaduke.copyq
```

Requires `/usr/bin/copyq` running as a daemon (`copyq --start-server`).

## Use

```bash
omarchy-shell shell summon lukedaduke.copyq
omarchy-shell shell hide lukedaduke.copyq
```

Typical Hyprland chords (stash-canonical bindings):

```text
SUPER + SHIFT + V  →  clipboard history (the one window)
SUPER + ALT + V    →  silent copyq next (no UI)
```

| Key | Action |
|---|---|
| Type | Filter loaded rows (text + images + pins) |
| Click row | Paste that item (old keys included) |
| `↑` / `↓` or `Ctrl+J` / `Ctrl+K` | Move selection |
| `Page Up` / `Page Down` / `Home` / `End` | Jump in list |
| `Enter` | Select in CopyQ and attempt paste |
| `Shift+Enter` | Select onto clipboard only |
| `Ctrl+Delete` / `Shift+Backspace` | Remove selected row (always explicit — typing can never delete) |
| `Ctrl+P` / right-click | Pin clipboard row, or unpin if already on `Pins` |
| `r` / `Ctrl+R` | Reload history (`r` when search is empty; `Ctrl+R` always) |
| `Esc` / click scrim | Dismiss |

## Notes

- Pins appear above clipboard history. Right-click / `Ctrl+P` on a pin removes it.
- **Hot keys (~30 min):** clips that look like API keys (`sk-…`, `sk-or-v1-…`, `sk-ant-…`, `gh*_…`, `github_pat_…`, Slack `xox…`, etc.) are harvested into an encrypted Fernet vault under `$XDG_RUNTIME_DIR/lukedaduke.copyq/` (0600 key + ciphertext). The overlay shows a masked `⏱` row at the top; Enter decrypts and pastes. Delete drops the vault entry. Expires after ~30 minutes or reboot (runtime dir). Plaintext key rows are hidden from the main history list while vaulted.
- Image rows show a thumbnail preview written under `$XDG_RUNTIME_DIR/lukedaduke.copyq/` (content-keyed filename, fetched in parallel).
- Search matches the full clip text (up to 4 KB per row), not just the 160-char preview.
- Rows are content-addressed: activate/pin/remove verify the row's fingerprint and re-locate it if clipboard churn shifted indexes, so a paste or delete can never hit the wrong item.
- Paste sends the focused app's own paste chord, never the clip text. When `copyq paste` cannot inject keys (it usually cannot on Wayland), `bin/copyq-paste.py` dispatches [Omarchy's universal paste](https://github.com/omacom-io/omarchy) — `Ctrl+V`, or `Ctrl+Shift+V` for windows carrying the `terminal` tag. Typing the clip is never a fallback: every newline would become a Return and submit a multi-line clip line by line. Per-app overrides live in `pasteApps` (see Config).
- Opening the overlay calls `copyq hide` so the stock Qt window stays closed on these chords.
- History load uses one CopyQ `eval` dump (not one process per row).
- Requires Python `cryptography` (Fernet) for the hot-key vault.
- Not in scope: Clipboard Plus color tools, Kisaku annotate, draft/actions menu.

## Config

Optional `~/.config/lukedaduke.copyq/config.json` — missing file or bad JSON uses defaults:

```json
{
  "rowLimit": 80,
  "pinsTab": "Pins",
  "hotVault": true,
  "hotVaultTtlSecs": 1800,
  "pasteApps": {}
}
```

`rowLimit` caps history rows (1–200); `pinsTab` names the CopyQ tab used for pins; `hotVault` disables the key vault entirely when false.

`pasteApps` overrides the paste chord per application, keyed by window class or `tag:<name>`. Each value is `"universal"` (defer to Omarchy, the default), an explicit chord such as `"CTRL SHIFT V"`, or `"none"` to copy without pasting. Class beats tag, tag beats the default:

```json
{
  "pasteApps": {
    "SomeTuiThatIsNotTagged": "CTRL SHIFT V",
    "slack": "none",
    "tag:floaty": "CTRL SHIFT INSERT"
  }
}
```

## License

MIT
