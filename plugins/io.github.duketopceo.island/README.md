# Island

Island lives in the center of the Omarchy bar. Its pill shows the time and
what is happening now; the card drops from it when the pointer rests on it or
you click it, and closes on its own when the pointer leaves.

P1 is the shell (pill, hover open and close, fixed-size card, fullscreen
step-aside, settings). P2 adds the live activities below. 0.3.0 brings it
close to Apple's Dynamic Island (see Presentation). 0.4.0 splits the card into
pages (see Pages). 0.4.1 polishes every surface (see Controls) and puts Blip in the Island. 0.4.3 adds Omarchy's agent marks (looked up at run time) for Claude and Antigravity, a thumbnail grid for Shots, and contact names for one-on-one chats from Blip's stored group names. 0.4.2 redraws Agents,
System, Dayflow, More and Messages as tiles, rings and badges in a proportional sans face
(`sansFont`). 0.5.0 adds the activity layer (two-slot pill) and agent
shortcuts. 0.6.0 answers Claude Code permission prompts from the card, shows
each Claude session's latest steps, counts down `omarchy-reminder`, keeps a
file shelf, offers an opt-in notification inbox, and lets your scripts post
display-only live activities (see Claude Code hooks and Scripting). 0.7.0 is a
redesign (see What changed in 0.7.0). 0.8.0 moves Island into the bar (see What
changed in 0.8.0).

## What changed in 0.8.0

- Island is part of the bar, not a window above it. The plugin is now a service
  (all sources, settings and IPC) plus a bar widget that draws the pill in the
  bar's `center` section. Place it once:

  ```sh
  omarchy bar put io.github.duketopceo.island center
  ```

  Without the widget on the bar nothing shows except an IPC-summoned card
  (`qs -p /usr/share/omarchy/shell ipc call island open settings`).
- The card and alerts drop from the pill, opening any other bar panel closes
  Island, and Island closes when another bar panel opens.
- Notched laptop screen: Omarchy draws the bar's center section beside the
  right section there (not at the camera), so the pill sits there as a plain
  capsule with no camera ears. External screens keep it at the true center.
- Split pill: a second live activity pulls out of the pill as its own capsule
  and rejoins it when it ends (one liquid body; reduce motion crossfades).
  Tapping it opens Music, Inbox, Agents or Home with that activity on top.
- Album-art wash on the Home media hero as well as the open player, dimmed when
  needed to keep text at 4.5:1.
- Clipboard on Home: the three newest text clips from CopyQ, read through the
  `lukedaduke.copyq` plugin (API-key shaped clips stay in its hot vault). Click a
  clip to copy it again, or the header to open the CopyQ overlay. Settings,
  Pages, Clipboard (on by default; hidden when that plugin is not installed).
- Background blur now reaches the card on every screen, the notched one
  included (see Background blur).
- AI digest (opt-in, off by default): see AI digest.
- Island stroke icons everywhere, and grouped inset sections on every page.

### AI digest

Settings, Pages, "AI digest" (off by default) adds a Digest page that sums up
the Inbox and today's calendar in a few lines, on demand (Make digest) or on a
schedule. It calls OpenRouter with a key from omaseal (`openrouter/<account>`,
read at call time, sent only in the request's Authorization header). What is
sent: for each of the newest 30 inbox items, the notification title (the app
name when there is none, up to 60 characters) and the first 80 characters of
the body, and today's event titles (up to 80 characters) and times; links,
4 to 10 digit codes and key-shaped strings are replaced before anything is cut,
and apps you exclude are left out. A daily spend cap is checked against each
call's worst case before it is made, and a reply without a cost counts as the
whole cap. A model whose price cannot be bounded is refused, and so is every
digest while the spend file (`~/.local/state/omarchy/island/digest-spend.json`)
is unreadable; delete it to start over. Options go in Island's `shell.json`
entry:

```json
{ "id": "io.github.duketopceo.island", "digests": true,
  "digest": { "cap": 0.05, "model": "google/gemini-2.5-flash-lite", "account": "island",
              "schedule": "manual", "everyHours": 6, "excludeApps": ["1Password"] } }
```

`cap` is dollars per day (at most 1); `schedule` is `manual` or `every_hours`
(at least 1 hour). The Inbox only fills while Island owns notifications (see
the notification inbox), so with that off a digest covers the calendar only.

Pending owner checks for 0.8.0 (live desktop, not verified here): hover and
click open from the bar pill and the card stays open moving onto it; another
bar panel closes Island; the split pill with music plus a timer; the art wash
with bright album art; the Clipboard copy-back; blur with your rule on the
laptop screen; a real digest (costs money).

## What changed in 0.7.0

- One shape that morphs: the pill, the alert and the card are the same body, resized by springs.
- Springs, not fixed-time tweens: an interrupted open or close continues from where it is.
- Live-first Home: what needs you or is running comes first, quick actions after.
- Grouped Settings: sections (Activities, Agents, Pages, Appearance) in a scrolling card.
- Agents are off by default (0.7.0): the island shows your day, not agent prompts. Turn on Settings > Agents to bring back the Agents page, the "needs you" alert and the working glow.
- One type scale and one shape family across every page.
- Edge light and background blur, both described below. Edge light is on by default; background blur is off.

### Edge light

A 2 px line along the bottom edge of the compact pill, inside its outline, showing the top
state. With nothing live it is off and nothing repaints.

| Mode | When | Look |
|---|---|---|
| breathe | one or more agents are working | accent line, opacity eases between 0.35 and 1 every 2.4 s |
| fill | the top activity reports progress (a running timer, or a posted `island-live` entry with `progress`) | accent line, width is the progress |
| sweep | a new alert arrives, once per alert | an urgent-colour highlight crosses left to right in 0.6 s |

Under reduce-motion breathe is a static line, fill is set instantly and sweep fades in and out in
place. The `edgeLight` setting (Settings, Appearance) turns it off.

### Background blur

The `glass` setting (Settings, Appearance, "Background blur"; default off) lowers the card and
alert surface to 78% opacity on every screen, the notched laptop screen included, so a compositor
blur can show through (0.8.0: the card drops from the bar, not over the camera). The pill itself
is part of the bar and follows the bar's own background (`omarchy bar background`).
Island only makes the surface translucent: the blur itself is a Hyprland layer rule you add
yourself. Island never changes Hyprland config. In your Lua config (for example
`~/.config/hypr/hyprland.lua`):

```lua
hl.layer_rule({
  match = { namespace = "^omarchy-island$" },
  blur = true,
  ignore_alpha = 0.3,
})
```

Then run `hyprctl reload && hyprctl configerrors`. Without the rule the setting only makes the
surface slightly see-through. To undo, remove the rule and turn the setting off.

Pending owner checks for 0.7.0 (live desktop, not verified here): the edge light breathes while
an agent works; background blur with your rule shows blur behind the card; with nothing live,
Island uses no idle CPU in `top`, and with agents working the breathe loop stays under 1% CPU.

## Pages

The Agents source checks for attention every 15 seconds in the background (3 seconds
while its page is open). A waiting agent stays visible in the pill, and a measured
working-to-done transition produces a short notice. Standalone Codex processes are
listed only when their window can be identified; their status remains unknown.
The More page opens Notification Center when it is installed and enabled.
Recently written `.part` and `.crdownload` files in the Downloads directory show
received bytes, not a percentage; this is a recent-activity signal and excludes
downloads elsewhere. A running `omarchy update` shows an update activity without
claiming a percentage. Both signals are checked every 10 seconds.

The card opens on Home. The chip row under it holds Home, Music, Agents,
System and More; a page shows only when its source is detected (Home, System
and More always). Shots, Messages and Dayflow are listed under More, and one
of them takes a chip before More while it has something live (an unseen
screenshot, an unread message, Dayflow recording or paused), in that order of
preference: Messages, Shots, Dayflow, never more than six chips. Settings is
under More. Every page is as tall as its content; the height and the chip row
are fixed when the card opens or the page changes, never while it is open.

| Page | Shows | Source | Detected when |
|---|---|---|---|
| Home | time, date, weather, battery, Tailscale and VPN dots, Do Not Disturb bell, mic and camera dots; the live activities as rows with their controls (next calendar event first, with Join); Do Not Disturb and mic-mute toggles | activities below; `bin/island-status home`; Omarchy's `omarchy-weather-status`; `wpctl` | always |
| Music | the Now Playing view (art, scrubber, controls) | MPRIS | a player has a track |
| Agents | a grid of tiles (three columns, six at most): app icon or lettered circle, session name, host and one status mark (urgent dot needs you, pulsing accent dot working, check done, dim dot idle); needs-you, working, done first; the rest fold into a "+N idle" tile; click focuses the terminal window | `bin/island-agents` (`herdr-app ls`, `~/.claude/sessions`, `hyprctl clients`) | `herdr-app` exists or `~/.claude/sessions` exists |
| System | three rings (battery with a bolt while charging, CPU, memory), chips for network, Tailscale and fan mode (the fan chip opens the Resource & Fan panel), and a power-profile segmented control (`powerprofilesctl set`, only names `powerprofilesctl list` printed; hidden while power-profiles-daemon is not running) | `bin/island-status system` | always |
| Shots | a grid of the newest Snapdex screenshot thumbnails (two rows of four, rounded, decoded small); the caption is the hover hint; click opens one | `~/Pictures/Screenshots/index.md` | `snapdex-ctl` exists |
| Messages | unread chats as tiles: avatar (initials, or a person glyph for an unnamed chat), name, unread badge; Open Blip. Never message text | Blip's `~/.local/state/blip/state.json` | that file exists |
| Dayflow | a recording indicator (pulsing dot, or a pause glyph), Pause or Resume (`dayflow pause`, `dayflow resume`) and tiles for frames today, last frame ("2 min ago") and storage; blocks pending only when above zero | `dayflow status --json` | `dayflow` exists |

- Weather runs Omarchy's own `omarchy-weather-status`, which asks the same
  service Omarchy's bar weather already polls. The Island runs it only while
  Omarchy's weather widget is in the bar and the Home page is open, at most
  every 30 minutes.
- System values are sampled every 2 s only while the System page is open;
  agents every 3 s only while Agents is open. Home, Shots, Messages and Dayflow
  sources read once per open (Blip's file is watched).
- An agent session's click runs `herdr-app do agent.focus --terminal <id>` for
  herdr sessions, then `hyprctl dispatch 'hl.dsp.focus({ window = "address:0x..." })'`.
  Claude Code background sessions have no window and no action.

## Controls

Every clickable thing on the card is one `HoverButton.qml` (the Action button,
page chips, Pin, the bell, tiles, list rows, transport keys). It has an instant
hover fill (a border change for outlined buttons), a pressed state (darker
fill, scale 0.96), the pointing-hand cursor and a short hint ("Open in Music",
"Join meeting", "Pause timer") drawn by the card after the pointer rests 400 ms.
A disabled control is dimmed with no hover, press or hint; a display-only row
(`passive`) is neither. Text uses `Txt.qml` (heading, body, caption; `muted`
dims one step), and empty pages use `EmptyNote.qml` (one centered muted line).
The rules are in `Controls.js`, tested without Qt by the umbrella repo's
`tests/test_island_controls.py` (this mirror carries no tests of its own).

Blip: the pill shows a small accent dot beside the time while any unmuted chat
has unread messages; Home shows "N unread" in its header (nothing at zero) and
opens Messages; each unread chat row on Messages opens that chat through Blip's
`nixfred.blip notified <chat>` IPC (passed as an argv list; an id Blip would
not accept just opens Blip); muted chats are listed last and dimmed.

## Presentation

- **Black on the notch.** On a MacBook panel with a camera cutout the closed
  pill is pure black, so it merges with the cutout. Text and
  accents keep the theme's colors (the theme background is used for text when
  the theme's text would not read on black). The open card and alerts use the
  theme's popup colors on every screen; screens without a cutout keep the
  theme-colored pill.
- **Spring morph.** Opening, and an alert growing, overshoot slightly and
  settle; closing eases out. The pill's width follows its content (each ear
  56 to 120 px). With reduced motion (Hyprland animations off) everything
  snaps.
- **Split pill.** With two live activities the pill pulls apart into two
  capsules like one liquid body: the higher-priority activity stays with the
  clock and privacy dots, the other gets its glyph and short text in a capsule
  to the right; they rejoin when one ends. Hovering the first opens the card as
  usual; the second opens on click, not hover. Clicking it opens that
  activity's page (media: Music, notification: Inbox, agents: Agents, anything
  else: Home with it on top). With reduced motion the second capsule fades in
  and out instead.
- **Alerts.** For about 3 s the island grows to say: charging started
  (battery ring and percent), timer done, a Bluetooth audio device connected
  (name and battery), Do Not Disturb on or off, and microphone muted or on.
  An alert never takes keyboard focus, never shows under a fullscreen window
  (it is dropped, not saved for later) or while the card is open, and ends
  as soon as the pointer comes to rest on the pill. The mic-mute alert follows
  the volume HUD's rule: it shows only after you disable `omarchy.osd`,
  because Omarchy's OSD already shows mic mute.
- **Hover intent.** The card opens when the pointer arrives and rests, not
  when it passes over. When the open delay runs out while the pointer is
  still moving fast (0.5 px/ms or more over the last 80 ms), the Island looks
  again 40 ms later instead of opening; a pointer that leaves first never
  opens it. Clicking the pill still opens it at once.

## Live activities

What is happening now shows in the pill's right ear (glyph and a short form,
such as `0:12` or `46%`); with nothing live the ear shows the date. A second
live activity shows in the split pill's second capsule. On the card's Home
page up to three activities get a row each with their controls (the timer keeps
pause or resume, +1 min and cancel); the media row opens Music. While the card
is open nothing moves under the pointer: a new activity takes a free row, never
the top.

| Activity | Source | Card controls | Priority |
|---|---|---|---|
| Claude permission prompt (opt-in) | `bin/island-claude-hook` over `permission.sock` (see Claude Code hooks) | tool, command or path, folder, Deny and Allow; never opens the card by itself | 95 |
| Dictation | the local `wordink` CLI | Stop (transcribes and pastes, like the shortcut) | 90 |
| Screen recording | Omarchy's recorder (`omarchy screenrecord`) | elapsed time, Stop (`omarchy-capture-screenrecording --stop-recording`) | 88 |
| Notification banner (opt-in inbox) | the Island's own notification server, only while you have turned `omarchy.notifications` off | app, title; click opens Inbox | 85 |
| Volume and brightness (opt-in) | PipeWire default sink, internal backlight | level bar, about 1.6 s | 80 |
| Agent needs you | `bin/island-agents` | count of sessions waiting; opens Agents | 70 |
| Timer | the Island's own | pause or resume, +1 min, cancel | 70 |
| Reminder | `omarchy-reminder show --json` (polled every 60 s and when the card opens; read-only) | countdown to the next pending reminder (`4:59` under 10 min, `12m`, `1h 5m`), label and fire time on the card; no controls | 60 |
| Omarchy update, downloads | `bin/island-transfers` | progress | 55, 50 |
| Media | MPRIS | art, title and artist, scrub, previous, play or pause, next | 50 |
| Calendar | `bin/island-calendar` (see below) | next event title and time, Join for a meeting link | 40 |
| Charging | `/sys/class/power_supply` | percent and time to full, about 6 s | 30 |
| Bluetooth audio | BlueZ through Quickshell | name and battery; card only, never the pill | 20 |
| File shelf | files dropped on the pill | "N on shelf"; card only | 10 |
| Your scripts | `bin/island-live` (see Scripting) | text and a card line; display only | 20-45, always below Island's own attention activities |

- Media stays for 10 minutes after a player pauses. The pill shows the album
  art as a rounded thumbnail on the left and equalizer bars on the right (still
  and dim when paused), with no title text, so it stays narrow: the camera plus
  the two small ears on a notch screen, a tight pill elsewhere. The card is as
  tall as the Now Playing block needs: large rounded art, the player's icon and
  name, title, artist (or album, which is the show for podcasts), a progress bar
  with elapsed and remaining time, and large previous, play or pause, next
  glyphs, on a wash of the art's color.
- Album art loads from `file:` and `data:` URLs always, and from the player's
  `https:` URL (Spotify, browsers) when "Load album art from the web" is on
  (default). That is one image request to the host in the URL, held in memory
  only (see `docs/data-lifecycle.json`, `island_album_art`). URLs with
  credentials, `http:`, loopback or IP-literal hosts are never loaded. While the
  art loads, or if it fails or the setting is off, a music glyph stands in.
- The charging notice shows when the battery starts charging. With a charge
  limit, plugging in at or above the limit reports "Not charging", so no
  notice shows.
- The equalizer and progress bar take a color from the loaded art (any art
  that loads, including `https:` and `data:`); with no art they use the theme
  accent.
- A missing tool hides its activity and shows no error.

### Calendar

`bin/island-calendar` reads the next 24 hours of timed events (all-day events
are skipped) from the first source that exists, in this order: Omarchy's
calendar file (`~/.local/state/omarchy/calendar-events.json`, written by
`omarchy-calendar-sync-all`), `khal`, `gcalcli`, then evolution-data-server.
That source is used even when nothing is due, so later sources are not run
on every poll; only a tool that fails falls through to the next. It is
read-only and makes no network call of its own; `gcalcli` talks to Google as
it always does. The Island runs it once a minute, or every 10 minutes while
no source exists.

- When a long event is already under way, the next meeting still gets its
  countdown and Join; the long event shows only when nothing else is coming.

- Within 10 minutes of the start the ear counts down (`in 8m`), then shows
  `now` for the event's first 10 minutes. Otherwise the event is a card row
  only: `Title · 09:30`.
- **Join** shows when the event's link, location or notes hold an https
  Zoom (`zoom.us` and its subdomains), Google Meet or Microsoft Teams link,
  matched on the exact host (a plain hostname only: no user part, backslash
  or escapes). It opens the link with `xdg-open`.
- With no calendar source the activity never shows.

### Indicators

Indicators do not count as activities and never take the ear.

- **Mic and camera in use:** an orange dot (microphone) and a green dot
  (camera) right of the camera cutout. The microphone counts PipeWire capture
  streams the way Omarchy's bar does, minus passive and monitor streams (the
  Asahi DSP always captures); the camera counts the owner's processes holding a
  `/dev/video*` capture device open (`bin/island-camera`, one long-running
  watcher; codec nodes such as `avd` do not count). The hues are Apple's; their
  saturation and lightness come from the theme's urgent color.
- **Do Not Disturb:** a bell-off glyph beside the time while Omarchy's
  notifications are silenced. The card's Do Not Disturb button runs
  `omarchy-toggle-notification-silencing`. Both hide when `omarchy.notifications`
  is disabled.

### Timer

Start it by IPC or from a keybinding you add yourself:

```bash
qs -p /usr/share/omarchy/shell ipc call island timer 5m   # also 90s, 1h30m, or 10 (minutes); up to 24 h
```

For example, in your own `~/.config/hypr/bindings.lua` (the Island never edits
it):

```lua
o.bind("SUPER + ALT + T", "Island timer 5 min", "/usr/bin/qs -p /usr/share/omarchy/shell ipc call island timer 5m")
```

When it reaches zero the ear shows `Done` for 8 s and one desktop notification
is sent through Omarchy's notification service (when `notify-send` exists). A
timer lives in memory: restarting the shell drops it.

### Volume and brightness HUD

Off unless you turn off Omarchy's own OSD; the Island never does that for you:

```bash
omarchy-plugin-disable omarchy.osd
```

Disabling `omarchy.osd` also drops its microphone-mute, keyboard-brightness
and media popups; the Island shows only output volume, mute and the internal
backlight. `omarchy-plugin-enable omarchy.osd` brings Omarchy's OSD back and
the Island's HUD stops. The HUD only reads; it never changes either level.

## Scripting

Any script can post a live activity with `bin/island-live` (the plugin's
`bin/` directory); `LIVE.md` is the full contract.

```sh
island-live set build --text "Deploy" --progress 0.4 --priority live
island-live drop build
island-live list
```

Entries are display only, expire on their own (5 minutes unless refreshed,
1 hour at most), are limited to 8, and rank at 45 or below. Turn them off with
the `live` setting.

## Install

Requires Omarchy with Quickshell, Hyprland, Python 3 and `qs`. Optional
integrations appear only when their corresponding applications are available.
For example, the Agents page uses Herdr or Claude Code; Notification Center,
Dayflow, WordInk, Blip and Snapdex each need their own installation.

```bash
omarchy plugin add https://github.com/duketopceo/omarchy-island.git --enable
```

To remove it:

```bash
omarchy plugin remove io.github.duketopceo.island
```

For development from the `omarchy-plugins` umbrella repository, use its
`scripts/install.sh --link` installer instead.

## Claude Code hooks

The `claude/` directory is a Claude Code plugin (`island-claude`) that sends
permission prompts and session steps to the Island through
`bin/island-claude-hook`. It does not edit `~/.claude/settings.json`. Hooks:
`PermissionRequest` (blocking, 120 s) and async `SessionStart`,
`UserPromptSubmit`, `PreToolUse`, `Stop`, `SubagentStop`, `SessionEnd` (5 s).
No `PostToolUse` hook runs.

Install once, as the owner, from the installed plugin directory:

```bash
claude plugin marketplace add ~/.config/omarchy/plugins/io.github.duketopceo.island/claude
claude plugin install island-claude@island-local
```

Remove:

```bash
claude plugin uninstall island-claude@island-local
claude plugin marketplace remove island-local
```

How a permission prompt behaves:

- The helper asks the Island on `$XDG_RUNTIME_DIR/island/permission.sock` and
  first checks that the socket peer is the Omarchy shell: the `quickshell`
  binary started with `-p /usr/share/omarchy/shell`, your home, and no
  `LD_*`, QML import or Qt plugin path variables. If it is not (for example a
  second `quickshell` some command started with its own config), nothing is
  sent.
- It prints Allow or Deny only for an answer you clicked, within 90 s. In every
  other case it prints nothing and Claude Code shows its normal terminal
  prompt: Island not running, permissions off, window hidden (fullscreen), no
  answer in time, a closed socket, malformed input, any error.
- `AskUserQuestion` and plan approval (`ExitPlanMode`) always go to the
  terminal. Only Bash (the command), WebFetch (the URL) and the built-in file
  tools Edit, MultiEdit, NotebookEdit, Write and Read (the path) are offered
  to the Island, and only when the command, URL or path is at most 200
  characters, so the card always shows all of what Allow approves. MCP and
  every other tool, and anything longer, go to the terminal. The answer is
  Allow once or Deny, never a saved rule. For file tools the card shows the
  path, not the new contents.
- With the setting on, a pending prompt shows "Allow?" in the pill (with a
  count above one) at the top priority, but never opens the card by itself.
  Open the card with the usual hover: it shows the tool, the command or path,
  the session folder, "1 of N", then Deny and Allow, over the current page.
  Clicks are ignored for 0.4 s after a request first shows or changes. Only
  the oldest request can be answered. A prompt you answer in the terminal
  disappears from the card. With several screens, the Island treats prompts as
  hidden (and the terminal answers) only when every screen is under fullscreen.
- Steps (`Edits Island.qml`, `Runs pytest`) are kept in
  `$XDG_RUNTIME_DIR/island/claude/` (tmpfs). A shell command shows only its
  program name; prompts, tool output and file contents are never stored.

## Settings

Settings live in this plugin's own entry in `shell.json` (`plugins[]`); the
Island writes nothing else there.

| Key | Default | Range | Meaning |
|---|---|---|---|
| `openDelay` | 140 | 0-600 ms | pointer rest time before the card opens |
| `closeDelay` | 450 | 150-1500 ms | time outside the hot zone before the card closes |
| `cameraWidth` | 0 | 0-4000 px | logical camera width override, 0 = auto |
| `dictation` | true | true/false | show the WordInk dictation activity |
| `media` | true | true/false | show the MPRIS media activity |
| `webArt` | true | true/false | load album art from the web (the player's `https:` art URL) |
| `charging` | true | true/false | show the charging notice |
| `hud` | true | true/false | show the volume and brightness level once `omarchy.osd` is disabled |
| `screenRecording` | true | true/false | show Omarchy's screen recording |
| `privacy` | true | true/false | show the mic and camera dots |
| `dnd` | true | true/false | show Do Not Disturb and its card button |
| `bluetooth` | true | true/false | show Bluetooth audio devices |
| `calendar` | true | true/false | show the next calendar event (off stops the poll) |
| `reminders` | true | true/false | show the countdown of the next `omarchy-reminder` timer (off stops the poll) |
| `alerts` | true | true/false | show transient alerts |
| `weather` | true | true/false | show the weather on Home (only while Omarchy's weather widget is in the bar) |
| `agents` | false | true/false | show the Agents page (off stops its reads) |
| `messages` | true | true/false | show the Messages page from Blip's unread counts |
| `dayflow` | true | true/false | show the Dayflow page |
| `shots` | true | true/false | show the Shots page |
| `live` | true | true/false | show live activities posted by your scripts (off stops the poll) |
| `permissions` | false | true/false | answer Claude Code permission prompts from the card (needs the `island-claude` plugin above; off closes the socket and every prompt stays in the terminal) |
| `sansFont` | true | true/false | draw the card and pill in Adwaita Sans (falls back to the shell font when it is not installed); off keeps the shell's monospace face |

The Settings page in the card edits all of these.

## The bar clock

The pill covers the center of the bar, where the stock clock sits. To hide the
clock, run this yourself:

```bash
omarchy plugin disable omarchy.clock
```

The Island never runs it and never edits the bar layout.

## Probe

`bin/island-probe` prints one JSON object (platform, which optional tools
exist, including Omarchy's own commands in `/usr/share/omarchy/bin`, display
cutouts, device model, battery and backlight names). It checks existence only
and makes no network calls.

## Omacontrol shortcuts

The Island can open Omacontrol
(`io.github.twiking.omacontrol`), the third-party settings window, on one page.
The controls show only while its manifest is in `~/.config/omarchy/plugins/`
and `shell.json` does not list it in `disabledPlugins`; otherwise nothing
omacontrol-related is drawn. No Omacontrol code is copied here.

- Settings page: a row of shortcuts under the toggles (Network, Bluetooth,
  Sound, Displays, Power, Keyboard, Appearance, All settings), each with a hint.
- More page: an "Omacontrol" tile that opens the window on its last page.
- Each click runs `qs -p /usr/share/omarchy/shell ipc call omacontrol showPage <page>`
  (or `open`) as an argv list, with the page id taken from the fixed list in
  `Omacontrol.js`, then closes the card so the window is not covered.
- IPC: `act omacontrol <page>` does the same and returns `unknown` for an id
  outside the list or when Omacontrol is unavailable. The tile uses `open`,
  not `show`: the `qs` client reads a bare `show` itself and never reaches
  Omacontrol's `show()`.

## IPC

One target, `island`. Calls act on the screen under the pointer (read once
from `hyprctl cursorpos -j`; the focused monitor only when that fails), except
`close` and `state`, which cover every screen.

```bash
qs -p /usr/share/omarchy/shell ipc call island toggle
qs -p /usr/share/omarchy/shell ipc call island open agents     # home, music, agents, system, more,
                                                               # shots, messages, dayflow, settings; now = home
qs -p /usr/share/omarchy/shell ipc call island focus
qs -p /usr/share/omarchy/shell ipc call island close
qs -p /usr/share/omarchy/shell ipc call island state           # JSON, one object per screen
qs -p /usr/share/omarchy/shell ipc call island timer 5m        # "ok" or "invalid"
qs -p /usr/share/omarchy/shell ipc call island act media toggle
qs -p /usr/share/omarchy/shell ipc call island preview charging # sample alert
qs -p /usr/share/omarchy/shell ipc call island inbox open          # or clear; "off" unless the Island owns notifications
qs -p /usr/share/omarchy/shell ipc call island quiet toggle          # focus mode: on, off or toggle
```

`act <id> <action>` does what the matching card control does and returns `ok`
or `unknown`: `dictation stop`; `screenrec stop`; `media toggle|next|previous`;
`timer pause|resume|add|cancel` (`add` is +1 min). `preview <kind>` shows a
sample alert (`charging`, `timer`, `bluetooth`, `dnd`, `mic`) and returns `ok`,
`off` (alerts disabled) or `unknown`.

`open <page>` opens that page when it exists and Home otherwise.
`open`, `toggle` and `focus` give the card keyboard focus. An IPC-opened card
stays until the pointer has entered and left it, or 5 s pass untouched.
`state` reports per screen: `screen`, `state`, `flags`, the hot-zone `rect`
(and `pillRect`, `cardRect` (the open card's committed height), `origin`,
`window`, `pinCenter`, `hidden`, `mediaTint`), the
`top` and `second` activity ids, the card's `held` order, `activities`
(every live activity's `id`, `priority`, `text` and `card`), `presentation`
(`mode`: compact, alert or expanded; `surface`; pill and ear width), the shown `alert`, the card's `page`, `chips` and `more` list (as
committed when it last opened), and `indicators` (`mic`, `camera`, `dnd`,
`dndAvailable`, `recording`, `micMuted`).

## Hover check

`bin/island-hover-check` is a live check, not part of CI. It moves the real
pointer with `hyprctl dispatch 'hl.dsp.cursor.move({ x = X, y = Y })'`, reads
`island state` after each step, and walks the open, stay-open, click/pin and
Esc cases (AE1, AE2, AE3, AE5) on every screen, with single jumps and with
interpolated steps. It repeats 20 times, exits non-zero on the first mismatch,
and puts the pointer back where it started.

```bash
bin/island-hover-check                                      # 20 runs, all screens
bin/island-hover-check --runs 3 --screens eDP-1 --mode steps
```

Run it on an unlocked desktop with the Island loaded; it refuses to start when
it cannot read the island state or the session reports locked. The click and
Esc cases need `ydotool` (with `ydotoold` running) and `wtype`; without them
those cases are reported as skipped and the exit status is 2 (`--allow-skip`
makes it 0). Pass `--open-delay` and `--close-delay` if you changed the
settings, and `--qs-args` to select a different running shell. Exit status:
0 passed, 1 mismatch, 2 refused or skipped, 3 the `--deadline` ran out.
