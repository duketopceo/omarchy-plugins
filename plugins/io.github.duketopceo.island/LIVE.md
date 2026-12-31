# Live activities for scripts

A script can show a short live activity in the Island with `bin/island-live`.
The contract is display only: an entry cannot open a link, run a command or
pick an arbitrary glyph, and it cannot outrank the Island's own attention
activities. Turn the whole feature off with the `live` setting.

## Commands

```
island-live set <id> --text TEXT [--card TEXT] [--glyph NAME]
                     [--priority critical|live|timed|info]
                     [--progress 0..1] [--ttl SECONDS]
island-live drop <id>
island-live list
```

`set` posts a new entry or refreshes an existing one (the expiry restarts).
`drop` removes one; dropping an entry that is not there succeeds. `list` prints
`{"ok": true, "entries": [...]}` with the valid, unexpired entries.

Exit codes: 0 done, 1 refused (limit reached, unsafe directory, write failure,
no `XDG_RUNTIME_DIR`), 2 bad arguments. Nothing is written when a command fails.

## Fields

| Field | Required | Rule |
|---|---|---|
| `id` | yes | `^[a-z0-9._-]{1,40}$`. At most 8 entries exist at once; a ninth `set` is refused until one is dropped or expires. |
| `--text` | yes | The pill text. Control characters become spaces; shown clamped to 40 characters. Plain text only. |
| `--card` | no | The card line, clamped to 120 characters. Defaults to the text. |
| `--glyph` | no | A lowercase glyph name from the Island's allowlist (`Glyphs.js`: for example `bell`, `check`, `clock`, `bolt`, `cpu`, `message`). An unknown name shows the default glyph (`bolt`). Free text and codepoints are not accepted. |
| `--priority` | no, default `live` | `critical` 45, `live` 40, `timed` 30, `info` 20. Every value ranks below dictation, notifications, agent attention, the timer, reminders, updates and downloads. |
| `--progress` | no | A number from 0 to 1, shown as a percentage on the card line. |
| `--ttl` | no, default 300 | Seconds until the entry expires without a refresh. Values above 3600 are clamped to 3600. |

There is no `open`, command, argv or URL field. A hand-written entry that
carries one has it ignored.

## Where entries live

`$XDG_RUNTIME_DIR/island/live/<id>.json` (tmpfs): directories mode 0700, files
mode 0600, symlinks never followed, files not owned by you ignored. The Island
reads them every 2 seconds while any exist and every 10 seconds otherwise. They
are gone at logout. Only the helper's fields (`id`, `text`, `card`, `glyph`,
`priority`, `progress`, `ttl`, `updated`) are read.

## Example

```sh
for i in 1 2 3 4 5; do
  island-live set build --text "Deploy" --card "Step $i of 5" --progress "0.$((i * 2 - 1))" --ttl 60
  sleep 5
done
island-live drop build
```
