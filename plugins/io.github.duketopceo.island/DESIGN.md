# Island 0.7.0 design contract

Approval: pending owner review in the 0.7.0 PR.

Status: proposal. This document is the contract the 0.7.0 redesign is built against (plan KTD1, requirement R1).
Nothing in `*.qml` changes until the owner has reviewed it. Once approved it governs layout and sizing; the active
Omarchy theme governs all colour. Numbers marked (proposed) are new choices for the owner to redirect; every other
number is read from the shipped code (`Geom.js`, `Presentation.js`, `Pages.js`, `Activity.js`) or from Omarchy's `Style.qml`.

`tests/test_island_design_contract.py` checks that every id in `Pages.js` `PAGE_IDS` has a `## Page: <id>` section with an
`### Empty state` and an `### Source unavailable` subsection, that each named surface has a heading, and that the motion
table names open, resize, close and snap. A page added later cannot skip this document.

## How to read the mockups

- Scale is true: 1 column = 8 logical px, 1 row = 16 logical px (the monospace aspect). The card interior is 720 x 380 px = 90 x 23.75 columns by rows.
- The outline is the body edge and takes no space. Gaps of 8 px are half a row: where a gap is drawn it is a full blank row (16 px), so a mockup can be up to a row or two taller than the pixel numbers; the numbers in the text govern.
- Glyphs are written as `[g]` or `(name)`; the real glyph comes from `Glyphs.js`. `( Label )` is a capsule button or chip; the selected chip is `(( Label ))`.
- Markers `(a)`, `(b)` point at a table below the mockup that gives the item's tap action.
- Pixel values are at Omarchy's default `[font] base-size = 12`. They scale with `Style.font.*` and `Style.space()`.

## Foundations

### Spacing grid

Base unit 4 px (`Style.spacing.sm`). Only these steps are used; every gap, inset and padding is one of them, through `Style.space()` / `Style.spacing.*`.

| Step | px | Omarchy key | Use |
|---|---|---|---|
| hair | 1 | `spacing.hairline` | rim width |
| sm | 4 | `spacing.sm` | gap inside a control (glyph to label) |
| lg | 8 | `spacing.lg` | gap between tiles, rows and chips |
| xxl | 12 | `spacing.xxl` | plate inner padding |
| huge | 18 | `spacing.huge` | card inset (all four sides) |
| control | 28 | `spacing.controlHeight` | height of every row, chip, button, toggle |

The card inset (18) is the inner margin between the body edge and content, and is the same on all four sides.

### Tile-height grid

Unit U = 28 px (`controlHeight`), gap G = 8 px (`spacing.lg`). A tile or row is n units plus (n - 1) gaps, so stacked items and side-by-side items line up on every page.

| Name | n | Height px | Use |
|---|---|---|---|
| row | 1 | 28 | header line, chip row, quick actions, toggle row, single-line list row |
| tile-s | 2 | 64 | two-line list row (Shelf, Inbox), small tile (Agents, More, Messages) |
| tile | 3 | 100 | Home tile, ring tile, stat tile, empty and unavailable states |
| hero | 3 | 100 | Home hero (full width, same height as a tile) |
| tall | 4 | 136 | Music art block |

Card height = band 28 + inset 18 + content + gap 8 + chip row 28 + inset 18. The content area is at most 280 px, so the card is at most 380 px (`Geom.CARD_H`).
The card is as tall as its page. A page change resizes it with the resize preset (see Motion).

### Type scale

Role to Omarchy font key to px (default base 12). Card pages use label and caption at body size (R12: no text under 12 px outside the compact pill).
Muted text is `Color.muted` at full opacity, never an opacity-dimmed foreground (R12).

| Role | Omarchy key | px | Weight | Colour | Where |
|---|---|---|---|---|---|
| display | `font.display` | 24 | bold | `popups.text` | one big number: ring percentage, idle clock |
| title | `font.heading` | 16 | bold | `popups.text` | page title line, track title, hero title |
| body | `font.body` | 12 | regular | `popups.text` | names and values |
| label | `font.body` | 12 | semibold | `popups.text` | section headers, button text, chip text |
| caption | `font.body` | 12 | regular | `Color.muted` | summaries, secondary lines, tile captions |
| pill | `font.bodySmall` | 11 | regular | `popups.text` | compact pill ear text only |
| pill-caption | `font.caption` | 10 | regular | `Color.muted` | compact pill secondary text only |

Typeface is `Face.qml` / `Fonts.js`, unchanged. Icons: `font.icon` (14) in controls, `font.iconLarge` (18) in tile heads, `font.iconSmall` (11) in the pill; all from `Glyphs.js`.

### Radius rule

- Body outer radius grows with height: `R(h) = min(h / 2, 14 + 0.1 * (h - 28), 32)` (proposed). Compact 28 px gives 14 (a full capsule), alert 76 px gives 19, card 208 px and taller gives 32.
- Inner surfaces are concentric: plate radius = max(8, R - inset). In the card that is 32 - 18 = 14.
- Controls (buttons, chips, tags, toggles) are capsules: radius = height / 2. No square or outlined-square buttons (R16).
- On a cutout screen the top corners are replaced by concave ears (16 px fillet, proposed) and the top edge carries no rim; sides and bottom keep the 1 px rim.

### State fills

Every hover, pressed and selected fill is an Omarchy state token, never a literal alpha.

| State | Token | Default alpha | Behaviour |
|---|---|---|---|
| normal | `Style.normalFillFor` | 0.04 | plate and tile fill |
| hover | `Style.hoverFill` | 0.08 | instant (0 ms) |
| pressed | `Style.pressedFill` | 0.22 | scale 0.96 with the snap preset |
| selected | `Style.selectedFill` | 0.18 | current chip, active segment |

### Contrast and hit target

- Contrast floor: 4.5:1 for body, label and caption roles against the body surface (the surface is pure black on cutout screens, `Color.popups.background` on capsule screens). Pill roles are held to 4.5:1 as well.
- If a theme's `Color.muted` is below 4.5:1 against the surface, caption text uses `Color.popups.text` blended toward the surface just far enough to reach 4.5:1. Both ends are theme tokens. U2 pins the check against the installed Omarchy themes.
- Hit target: every interactive element is at least 24 x 24 px. Controls are 28 px; a smaller visual (the 8 px mic and camera dots, the pin) gets a 24 px minimum hit area.

### Window margin rule

The window is fixed at the card size plus a margin, so ears and open overshoot are never cut (KTD5).

`side margin = max ear (16) + open overshoot (3) + rim (1) = 20 px` on the left and right; `bottom margin = overshoot (3) + rim (1) = 4 px`; top margin 0 on a cutout screen (fused to the edge), 4 px on a capsule screen (proposed).

Overshoot: the open preset has bounce 0.15, damping ratio 0.85, so peak overshoot is exp(-pi * 0.85 / sqrt(1 - 0.85^2)) = 0.63% of travel. Largest travel is 422 px (width, compact to card), so overshoot is under 3 px.
`Zone.js` `CARD_SLOP` stays unchanged as the input-mask slop.

## Motion

Springs follow the SwiftUI duration and bounce model, integrated in `Motion.js` (KTD3). For preset duration d and bounce b:
stiffness k = (2 pi / d)^2, damping ratio z = 1 - b, damping c = 4 pi z / d, unit mass.

| Preset | Duration | Bounce | Used for |
|---|---|---|---|
| open | 0.5 s | 0.15 | compact to card, compact to alert, re-hover reversal |
| resize | 0.4 s | 0 | page change while open, alert to card |
| close | 0.32 s | 0 | card to compact, alert to compact |
| snap | 0.2 s | 0 | hero crossfade on Home, old page fading out before a shrink, press-scale release |

| Timing | Value | Rule |
|---|---|---|
| reveal | 120 ms fade | content fades in once the body is near-settled: within 4 px of target and slower than 20 px/s (`Motion.nearSettled`). Every page's content sits at least 20 px inside the body edge, so a body 4 px short of target never clips text |
| leave | 90 ms fade | on close, content fades out first, then the body runs the close spring |
| reduce-motion | 120 ms ease | every preset becomes a 120 ms ease; `Style.duration()` returning 0 makes it an instant set |
| intent to readable | 450 ms max | open intent to readable content, measured frame by frame in U3 |
| hover | 0 ms | hover fill is instant |
| edge light | see Edge light | breathe, fill and sweep all follow reduce-motion |

Decision (lfg run, owner to confirm): the near-settled gate is 4 px, not the plan's 1 px. With the open preset (d = 0.5 s, z = 0.85) the error envelope is about e^(-10.7 t); a 1 px gate on a 422 px travel is reached near 0.57 s, while 4 px is reached near 0.44 s, inside the 450 ms budget. The content inset (20 px) keeps R6 true. U3 measures the real number frame by frame.

### Rules

- Opening has a small visible bounce (open preset). Resizing while open has none. Closing is faster than opening (0.32 s against 0.5 s). Content leaves before the body shrinks.
- Page change, new page shorter: the old page fades out (snap preset), then the body runs the resize spring. New page taller: the body grows first, the new page fades in at near-settle. Both pages keep the larger of the two layout heights during the change, so nothing reflows and no frame shows clipped text.
- With nothing live and the card closed, no animation runs and nothing repaints (R22).

### Interrupt edges

Every spring retargets from its current value and velocity, never from rest.

```text
  Compact --hover / summon (open)--> Opening --near-settled--> Card --page change (resize)--> Resizing
     |  ^                              |  ^                      |  ^                           |
     |  | alert timeout (close)        |  | re-hover             |  +------- settled -----------+
     |  |                      close   |  | (reverse)     close  |
     v  |                      intent  v  |               intent v
   Alert                             Leaving <--------------- (content out 90 ms)
   (open preset on arrival)             |  ^
                                        |  | re-hover (reverse from current velocity)
                                        v  |
  Compact <---- settled ------------- Closing  (close preset)
```

| From | Event | To | Preset | Note |
|---|---|---|---|---|
| Compact | hover intent or summon | Opening | open | |
| Opening | close intent | Leaving | close | goes straight to Leaving; no content was shown yet |
| Opening | near-settled | Card | - | content fades in 120 ms |
| Card | page change | Resizing | resize | shrink: old page out first; grow: body first |
| Resizing | settled | Card | - | |
| Card | close intent | Leaving | - | content out 90 ms |
| Leaving | content gone | Closing | close | |
| Leaving | re-hover | Opening | open | reverses; retargets from current velocity |
| Closing | re-hover | Opening | open | reverses from current velocity |
| Closing | settled | Compact | - | pill content fades in |
| Compact | alert arrives | Alert | open | |
| Alert | timeout | Compact | close | |
| Card | alert arrives | Card | - | unchanged behavior (R21): the alert does not replace the open card |
| Alert | click | as today | - | unchanged behavior (R21) |

## Surface: Compact

The pill. Height 28 px (`Geom.COMPACT_H`), width = max(220, camera + 2 x 56), clamped to screen width - 16. Left ear: time (and the Do Not Disturb glyph). Right ear: the top live activity, or the short date when nothing is live. Pill text is 11 px / 10 px.

Cutout screen (matched camera cutout, example 186 px camera = 23 columns, width 298 px = 37 columns). Fused to the top edge, concave ears, no rim on top:

```text
──────╯                                   ╰──────   screen top edge, concave ears
      │12:41      [camera cutout]    [g]2:41│
      ╰───────────────────────────────────╯
```

Capsule screen (no matched cutout: virtual 160 px camera gap, width 272 px = 34 columns). Detached, four rounded corners, 4 px below the top edge:

```text
╭────────────────────────────────╮
│12:41                    [g]2:41│
╰────────────────────────────────╯
```

Nothing live: right ear shows the short date (`Fri 18`). Mic and camera dots sit in a reserved slot at the inner edge of the right ear.

## Surface: Two-slot

The second live activity is a detached 28 px bubble beside the pill (8 px gap), drawn when a second non-cardOnly activity is live. Example: media on top, a timer second.

```text
──────╯                                   ╰──────   ╭────╮
      │12:41      [camera cutout]    [g]2:41│   │[g] │
      ╰───────────────────────────────────╯   ╰────╯
```

## Surface: Media pill

While media is the top activity the right ear takes the Dynamic-Island look: a 20 px rounded album-art thumbnail and three equalizer bars tinted from the art (no title text; the title is on the card). The time stays left. The equalizer stops at reduce-motion.

```text
──────╯                                   ╰──────
      │12:41      [camera cutout]     [a]|||│
      ╰───────────────────────────────────╯
```

## Surface: Alert

A transient alert, 360 x 76 px (`Presentation.ALERT_W/H`) = 45 x 4.75 columns by rows. A 28 px glyph plate (or a level ring when the alert carries a level, such as charging), the title over the detail, each one line and elided. The size never changes with the text.

```text
 ╭───────────────────────────────────────────╮
 │ ╭───╮  Charging                           │
 │ │[g]│  Battery 82%, 14 W                  │
 │ ╰───╯                                     │
 ╰───────────────────────────────────────────╯
```

Cutout screen: top edge fused with concave ears. Capsule screen: four rounded corners as drawn. Plate radius = max(8, 19 - 12) = 8.

## Surface: Permission card

A pending Claude Code permission request, drawn over the card's page. The queue head only: tool, the plain-text action, the session folder, `1 of N`, then Deny at the left edge and Allow at the right edge so they are never adjacent. Allow alone is filled. A click answers the displayed request id and is ignored for `Permission.GUARD_MS` after the request first renders or changes. The press and the release must be on the same request. Text with a line break, control, bidirectional or zero-width character is never shown here; the terminal asks instead. Home never approves or dismisses inline; this is the only place that does.

```text
╭──────────────────────────────────────────────────────────────────────────────────────────╮
│  12:41  14C                                                                  Fri 18 Dec  │
│                                                                                          │
│                                                                                          │
│  ╭────────────────────────────────────────────────────────────────────────────────────╮  │
│  │  Claude Code wants to run                                                 1 of 3   │  │
│  │                                                                                    │  │
│  │  [g]  Bash                                                                         │  │
│  │                                                                                    │  │
│  │  git push origin docs/island-ui-redesign-plan                                      │  │
│  │                                                                                    │  │
│  │  ~/Documents/github/island                                                         │  │
│  │                                                                                    │  │
│  │                                                                                    │  │
│  │                                                                                    │  │
│  │                                                                                    │  │
│  │  ( Deny )                                                           (( Allow ))    │  │
│  │                                                                                    │  │
│  ╰────────────────────────────────────────────────────────────────────────────────────╯  │
│                                                                                          │
│                                                                                          │
│                                                                                          │
│  ( Home ) ( Music ) ( Agents ) ( System ) ( More )                       (bell) (pin)    │
│                                                                                          │
│                                                                                          │
╰──────────────────────────────────────────────────────────────────────────────────────────╯
```

## Page: home

The page every open starts on. It leads with one hero: the top of `Activity.layout(list, [], false, now)` in plain priority order (not the card's held slots), so a newly live higher-priority item takes the hero; a hero change crossfades with the snap preset. Items that need the owner (agent attention, a pending permission) that are not the hero take the first tile. Home returns at most three tiles plus compact rows and quick actions. An empty source is never a tile (R10). Each item opens a page or runs its own control; nothing is approved or dismissed inline (R11, KTD6).

Tap actions: agents to Agents; unread to Inbox; media (outside its transport keys) to Music; agenda to Dayflow when Dayflow is enabled, otherwise none; glance none.

### Before (0.6.0, the screenshot this redesign replaces)

Three fixed tiles, all empty-state messages, so Home shows nothing useful. This is the state R10 forbids.

```text
╭──────────────────────────────────────────────────────────────────────────────────────────╮
│  12:41  14C                                                                  Fri 18 Dec  │
│                                                                                          │
│                                                                                          │
│  12:41  Fri 18 Dec  14C Clear                                   (dot)(dot) (bell) (mic)  │
│                                                                                          │
│  ╭──────────────────────────╮ ╭──────────────────────────╮ ╭──────────────────────────╮  │
│  │                          │ │                          │ │                          │  │
│  │                          │ │                          │ │                          │  │
│  │     Nothing playing      │ │     Calendar is off      │ │   Reading system state   │  │
│  │                          │ │                          │ │                          │  │
│  ╰──────────────────────────╯ ╰──────────────────────────╯ ╰──────────────────────────╯  │
│                                                                                          │
│  ( DND )  ( Mic mute )  ( Timer 5:00 )                                                   │
│                                                                                          │
│                                                                                          │
│                                                                                          │
│                                                                                          │
│                                                                                          │
│                                                                                          │
│                                                                                          │
│                                                                                          │
│  (( Home )) ( Music ) ( Agents ) ( System ) ( More )                     (bell) (pin)    │
│                                                                                          │
│                                                                                          │
╰──────────────────────────────────────────────────────────────────────────────────────────╯
```

### Home busy

Agents need the owner and there are unread notifications. Hero: agent attention (priority 70). Tiles: unread, up next, glance. Hero 100 px, tiles 100 px, quick actions 28 px, header 28 px.

```text
╭──────────────────────────────────────────────────────────────────────────────────────────╮
│  12:41  14C                                                                  Fri 18 Dec  │
│                                                                                          │
│                                                                                          │
│  12:41  Fri 18 Dec  14C Clear                                   (dot)(dot) (bell) 3 (mic)│
│                                                                                          │
│  ╭─ (a) ──────────────────────────────────────────────────────────────────────────────╮  │
│  │  [person]  2 agents need you                                                       │  │
│  │                                                                                    │  │
│  │  claude-code: island-ui    herdr: pace-api                                >  Agents│  │
│  │                                                                                    │  │
│  ╰────────────────────────────────────────────────────────────────────────────────────╯  │
│  ╭─ (b) ────────────────────╮ ╭─ (c) ────────────────────╮ ╭─ (d) ────────────────────╮  │
│  │  [bell] Inbox            │ │  [cal] Up next           │ │  [bat] Glance            │  │
│  │                          │ │                          │ │                          │  │
│  │  3 unread                │ │  14:00 Design review     │ │  Battery 82%  CPU 12%    │  │
│  │  Build failed on main    │ │  ( Join )                │ │  Memory 41%              │  │
│  ╰──────────────────────────╯ ╰──────────────────────────╯ ╰──────────────────────────╯  │
│                                                                                          │
│  ( DND )  ( Mic mute )  ( Timer 5:00 )                                                   │
│                                                                                          │
│                                                                                          │
│  (( Home )) ( Music ) ( Agents ) ( System ) ( More )                     (bell) (pin)    │
│                                                                                          │
│                                                                                          │
╰──────────────────────────────────────────────────────────────────────────────────────────╯
```

| Marker | Item | Tap action |
|---|---|---|
| (a) | hero: agents need you | opens Agents |
| (b) | unread notifications | opens Inbox (only while the Island owns notifications) |
| (c) | up next | opens Dayflow when enabled, otherwise none; Join opens the meeting link |
| (d) | glance | none |
| quick | DND, mic mute, timer | each runs its own control |

### Home media

Media is playing and nothing needs the owner. Hero: media (priority 50). Tiles: up next and glance; unread is added as a third tile when present.

```text
╭──────────────────────────────────────────────────────────────────────────────────────────╮
│  12:41  14C                                                                  Fri 18 Dec  │
│                                                                                          │
│                                                                                          │
│  12:41  Fri 18 Dec  14C Clear                                   (dot)(dot) (bell) (mic)  │
│                                                                                          │
│  ╭─ (a) ──────────────────────────────────────────────────────────────────────────────╮  │
│  │ ╭────────╮  Weightless                              (b) ( |< )  (( > ))  ( >| )    │  │
│  │ │        │  Marconi Union  -  Ambient 1                                            │  │
│  │ │ [art]  │                                                                         │  │
│  │ │        │  0:42  ━━━━━━━o────────────────  3:15                                   │  │
│  ╰─╰────────╯─────────────────────────────────────────────────────────────────────────╯  │
│  ╭─ (c) ──────────────────────────────────╮ ╭─ (d) ───────────────────────────────────╮  │
│  │  [cal] Up next                         │ │  [bat] Glance                           │  │
│  │                                        │ │                                         │  │
│  │  14:00 Design review                   │ │  Battery 82%  CPU 12%  Memory 41%       │  │
│  │  ( Join )                              │ │                                         │  │
│  ╰────────────────────────────────────────╯ ╰─────────────────────────────────────────╯  │
│                                                                                          │
│  ( DND )  ( Mic mute )  ( Timer 5:00 )                                                   │
│                                                                                          │
│                                                                                          │
│  (( Home )) ( Music ) ( Agents ) ( System ) ( More )                     (bell) (pin)    │
│                                                                                          │
│                                                                                          │
╰──────────────────────────────────────────────────────────────────────────────────────────╯
```

| Marker | Item | Tap action |
|---|---|---|
| (a) | hero: now playing | tap outside the keys opens Music |
| (b) | transport keys | previous, play or pause, next (each key 28 px) |
| (c) | up next | opens Dayflow when enabled, otherwise none |
| (d) | glance | none |

### Home idle

Nothing live: a calm summary of time, next event and status, with no tiles. The card is shorter: header 28 + 8 + summary 100 + 8 + quick 28 gives a 272 px card.

```text
╭──────────────────────────────────────────────────────────────────────────────────────────╮
│  12:41  14C                                                                  Fri 18 Dec  │
│                                                                                          │
│                                                                                          │
│  12:41  Fri 18 Dec  14C Clear                                   (dot)(dot) (bell) (mic)  │
│                                                                                          │
│  ╭─ (a) ──────────────────────────────────────────────────────────────────────────────╮  │
│  │  12:41                        [cal] Next: Design review 14:00  (in 1 h 19 min)     │  │
│  │  Friday 18 December           ( Join )                                             │  │
│  │  14C, clear                                                                        │  │
│  │  Battery 82%   CPU 12%   Memory 41%   Agents: 1 idle   Inbox: clear                │  │
│  ╰────────────────────────────────────────────────────────────────────────────────────╯  │
│                                                                                          │
│  ( DND )  ( Mic mute )  ( Timer 5:00 )                                                   │
│                                                                                          │
│  (( Home )) ( Music ) ( Agents ) ( System ) ( More )                     (bell) (pin)    │
│                                                                                          │
│                                                                                          │
╰──────────────────────────────────────────────────────────────────────────────────────────╯
```

| Marker | Item | Tap action |
|---|---|---|
| (a) | next event | opens Dayflow when enabled, otherwise none; Join opens the meeting link |
| status line | battery, CPU, memory, agents, inbox | none |
| quick | DND, mic mute, timer | each runs its own control |

### Empty state

Content area 100 px tall (3 rows of the tile grid). The card resizes to fit it with the resize preset.

```text
 ╭────────────────────────────────────────────────────────────────────────────────────╮
 │                                        [g]                                         │
 │                                                                                    │
 │                                    Nothing live                                    │
 │             Home shows the idle layout above instead of an empty tile              │
 ╰────────────────────────────────────────────────────────────────────────────────────╯
```

### Source unavailable

```text
 ╭────────────────────────────────────────────────────────────────────────────────────╮
 │                                        [g]                                         │
 │                                                                                    │
 │                             A source is not available                              │
 │          Its tile is left out; no placeholder. Calendar off: no Up next.           │
 ╰────────────────────────────────────────────────────────────────────────────────────╯
```

Home is never an empty state: with no source it is the idle layout. A source that is off or not answering is omitted from tiles, the header weather and the status line.

## Page: music

The Now Playing view: art, title, artist, scrubber and transport. Present only while a player is detected and the Music setting is on (`Pages.exists`). Tap on the art or title is not an action; the keys and the scrubber are.

```text
╭──────────────────────────────────────────────────────────────────────────────────────────╮
│  12:41  14C                                                                  Fri 18 Dec  │
│                                                                                          │
│                                                                                          │
│  ╭────────────────────────────────────────────────────────────────────────────────────╮  │
│  │ ╭──────────────────╮   Weightless                                                  │  │
│  │ │                  │   Marconi Union  -  Ambient 1                                 │  │
│  │ │                  │                                                               │  │
│  │ │   [album art]    │                                                               │  │
│  │ │                  │   0:42  ━━━━━━━o──────────────────────  3:15                  │  │
│  │ │                  │                                                               │  │
│  │ │                  │   ( |< )  (( > ))  ( >| )                                ( vol ) │
│  │ ╰──────────────────╯                                                               │  │
│  ╰────────────────────────────────────────────────────────────────────────────────────╯  │
│  ( Home ) (( Music )) ( Agents ) ( System ) ( More )                     (bell) (pin)    │
│                                                                                          │
│                                                                                          │
╰──────────────────────────────────────────────────────────────────────────────────────────╯
```

### Empty state

Content area 100 px tall (3 rows of the tile grid). The card resizes to fit it with the resize preset.

```text
 ╭────────────────────────────────────────────────────────────────────────────────────╮
 │                                        [g]                                         │
 │                                                                                    │
 │                                  Nothing playing                                   │
 │                         Start a player and it appears here                         │
 ╰────────────────────────────────────────────────────────────────────────────────────╯
```

### Source unavailable

```text
 ╭────────────────────────────────────────────────────────────────────────────────────╮
 │                                        [g]                                         │
 │                                                                                    │
 │                               No media player found                                │
 │    Island reads MPRIS players; the Music chip is hidden while none is detected     │
 ╰────────────────────────────────────────────────────────────────────────────────────╯
```

## Page: agents

herdr and Claude Code sessions as tiles, the ones that need the owner first (`Agents.js` orders and collapses them). A tile is 64 px: app icon (a lettered circle when the theme has none), session name, host, one status mark: solid urgent dot for needs-you, pulsing accent dot for working, check for done, dim dot for idle. At most six tiles; idle sessions collapse into `+N idle`. Tap focuses the session's terminal.

```text
╭──────────────────────────────────────────────────────────────────────────────────────────╮
│  12:41  14C                                                                  Fri 18 Dec  │
│                                                                                          │
│                                                                                          │
│  ╭──────────────────────────╮ ╭──────────────────────────╮ ╭──────────────────────────╮  │
│  │ [C] island-ui            │ │ [H] pace-api             │ │ [C] wisp                 │  │
│  │ claude-code . (!) needs  │ │ herdr . (!) needs you    │ │ codex . (*) working      │  │
│  ╰──────────────────────────╯ ╰──────────────────────────╯ ╰──────────────────────────╯  │
│                                                                                          │
│  ╭──────────────────────────╮ ╭──────────────────────────╮ ╭──────────────────────────╮  │
│  │ [C] kate                 │ │ [H] docs                 │ │ +3 idle                  │  │
│  │ claude-code . (v) done   │ │ herdr . (.) idle         │ │                          │  │
│  ╰──────────────────────────╯ ╰──────────────────────────╯ ╰──────────────────────────╯  │
│  ( Home ) ( Music ) (( Agents )) ( System ) ( More )                     (bell) (pin)    │
│                                                                                          │
│                                                                                          │
╰──────────────────────────────────────────────────────────────────────────────────────────╯
```

### Empty state

Content area 100 px tall (3 rows of the tile grid). The card resizes to fit it with the resize preset.

```text
 ╭────────────────────────────────────────────────────────────────────────────────────╮
 │                                        [g]                                         │
 │                                                                                    │
 │                                 No agent sessions                                  │
 │                      Claude Code and herdr sessions show here                      │
 ╰────────────────────────────────────────────────────────────────────────────────────╯
```

### Source unavailable

```text
 ╭────────────────────────────────────────────────────────────────────────────────────╮
 │                                        [g]                                         │
 │                                                                                    │
 │                            Agent sources not answering                             │
 │                       Check herdr and the Claude Code hooks                        │
 ╰────────────────────────────────────────────────────────────────────────────────────╯
```

## Page: system

Three rings (Battery, CPU, Memory) with the percentage in the middle (display role) and a one-word caption, a row of chips (network, Tailscale, fan) and the power-profile segmented control. Sampled only while the page is open. The fan chip opens Resource & Fan when that plugin is installed.

```text
╭──────────────────────────────────────────────────────────────────────────────────────────╮
│  12:41  14C                                                                  Fri 18 Dec  │
│                                                                                          │
│                                                                                          │
│  ╭──────────────────────────╮ ╭──────────────────────────╮ ╭──────────────────────────╮  │
│  │         ( 82% )          │ │         ( 12% )          │ │         ( 41% )          │  │
│  │                          │ │                          │ │                          │  │
│  │                          │ │                          │ │                          │  │
│  │         Battery          │ │           CPU            │ │          Memory          │  │
│  ╰──────────────────────────╯ ╰──────────────────────────╯ ╰──────────────────────────╯  │
│                                                                                          │
│  ( Wi-Fi: home )  ( Tailscale: on )  ( Fan: 0 rpm )                                      │
│                                                                                          │
│  (( Balanced ))  ( Performance )  ( Power saver )                                        │
│  ( Home ) ( Music ) ( Agents ) (( System )) ( More )                     (bell) (pin)    │
│                                                                                          │
│                                                                                          │
╰──────────────────────────────────────────────────────────────────────────────────────────╯
```

### Empty state

Content area 100 px tall (3 rows of the tile grid). The card resizes to fit it with the resize preset.

```text
 ╭────────────────────────────────────────────────────────────────────────────────────╮
 │                                        [g]                                         │
 │                                                                                    │
 │                                Reading system state                                │
 │                          The helper has not answered yet                           │
 ╰────────────────────────────────────────────────────────────────────────────────────╯
```

### Source unavailable

```text
 ╭────────────────────────────────────────────────────────────────────────────────────╮
 │                                        [g]                                         │
 │                                                                                    │
 │                              System data unavailable                               │
 │                          The system helper did not answer                          │
 ╰────────────────────────────────────────────────────────────────────────────────────╯
```

## Page: more

A launcher grid of the pages that are not in the chip row. Tile 64 px: an icon over a short name; Messages carries its unread count in a corner badge, Shots a dot while a screenshot is unseen. Order: Shots, Messages, Dayflow, Shelf, Inbox, Settings (Pages.js `MORE_ORDER`, then Settings). Tap opens the page.

```text
╭──────────────────────────────────────────────────────────────────────────────────────────╮
│  12:41  14C                                                                  Fri 18 Dec  │
│                                                                                          │
│                                                                                          │
│  ╭───────────────────╮ ╭───────────────────╮ ╭───────────────────╮ ╭───────────────────╮ │
│  │       [g] *       │ │       [g] 3       │ │        [g]        │ │        [g]        │ │
│  │       Shots       │ │     Messages      │ │      Dayflow      │ │       Shelf       │ │
│  ╰───────────────────╯ ╰───────────────────╯ ╰───────────────────╯ ╰───────────────────╯ │
│                                                                                          │
│  ╭───────────────────╮ ╭───────────────────╮                                             │
│  │        [g]        │ │        [g]        │                                             │
│  │       Inbox       │ │     Settings      │                                             │
│  ╰───────────────────╯ ╰───────────────────╯                                             │
│  ( Home ) ( Music ) ( Agents ) ( System ) (( More ))                     (bell) (pin)    │
│                                                                                          │
│                                                                                          │
╰──────────────────────────────────────────────────────────────────────────────────────────╯
```

### Empty state

Content area 100 px tall (3 rows of the tile grid). The card resizes to fit it with the resize preset.

```text
 ╭────────────────────────────────────────────────────────────────────────────────────╮
 │                                        [g]                                         │
 │                                                                                    │
 │                                   Only Settings                                    │
 │       More always lists Settings, so it is never empty; the grid is one tile       │
 ╰────────────────────────────────────────────────────────────────────────────────────╯
```

### Source unavailable

```text
 ╭────────────────────────────────────────────────────────────────────────────────────╮
 │                                        [g]                                         │
 │                                                                                    │
 │                               A page's source is off                               │
 │              Its tile is hidden; the rest of the grid keeps its order              │
 ╰────────────────────────────────────────────────────────────────────────────────────╯
```

## Page: shots

Captioned screenshots as a grid of rounded thumbnails, newest first: two rows of four, each decoded small and asynchronously. Tap opens the picture through the root's `openShot()`. The caption is the hover hint.

```text
╭──────────────────────────────────────────────────────────────────────────────────────────╮
│  12:41  14C                                                                  Fri 18 Dec  │
│                                                                                          │
│                                                                                          │
│  ╭───────────────────╮ ╭───────────────────╮ ╭───────────────────╮ ╭───────────────────╮ │
│  │                   │ │                   │ │                   │ │                   │ │
│  │      [thumb]      │ │      [thumb]      │ │      [thumb]      │ │      [thumb]      │ │
│  │                   │ │                   │ │                   │ │                   │ │
│  ╰───────────────────╯ ╰───────────────────╯ ╰───────────────────╯ ╰───────────────────╯ │
│                                                                                          │
│  ╭───────────────────╮ ╭───────────────────╮ ╭───────────────────╮ ╭───────────────────╮ │
│  │                   │ │                   │ │                   │ │                   │ │
│  │      [thumb]      │ │      [thumb]      │ │      [thumb]      │ │      [thumb]      │ │
│  │                   │ │                   │ │                   │ │                   │ │
│  ╰───────────────────╯ ╰───────────────────╯ ╰───────────────────╯ ╰───────────────────╯ │
│  ( Home ) ( Music ) ( Agents ) ( System ) (( Shots )) ( More )           (bell) (pin)    │
│                                                                                          │
│                                                                                          │
╰──────────────────────────────────────────────────────────────────────────────────────────╯
```

### Empty state

Content area 100 px tall (3 rows of the tile grid). The card resizes to fit it with the resize preset.

```text
 ╭────────────────────────────────────────────────────────────────────────────────────╮
 │                                        [g]                                         │
 │                                                                                    │
 │                            No captioned screenshots yet                            │
 │               Take one with the screenshot binds and it appears here               │
 ╰────────────────────────────────────────────────────────────────────────────────────╯
```

### Source unavailable

```text
 ╭────────────────────────────────────────────────────────────────────────────────────╮
 │                                        [g]                                         │
 │                                                                                    │
 │                           Screenshots folder unreadable                            │
 │                   Island could not read the screenshot directory                   │
 ╰────────────────────────────────────────────────────────────────────────────────────╯
```

## Page: messages

Blip's unread chats as tiles in two columns: avatar circle (initials, or a person glyph for a nameless chat), the chat name, an unread badge. A summary tag and Open Blip sit on top. Tap opens that chat through `openBlipChat()`. Muted chats are dimmed with an outlined badge. Counts only; message text is never read.

```text
╭──────────────────────────────────────────────────────────────────────────────────────────╮
│  12:41  14C                                                                  Fri 18 Dec  │
│                                                                                          │
│                                                                                          │
│  (3 unread chats)                                                          ( Open Blip ) │
│                                                                                          │
│  ╭────────────────────────────────────────╮  ╭────────────────────────────────────────╮  │
│  │ (MO)  Mom                         (2)  │  │ (DE)  Design team                 (2)  │  │
│  │                                        │  │                                        │  │
│  ╰────────────────────────────────────────╯  ╰────────────────────────────────────────╯  │
│                                                                                          │
│  ╭────────────────────────────────────────╮  ╭────────────────────────────────────────╮  │
│  │ (AL)  Alex                        (2)  │  │ (KA)  Kate                        (2)  │  │
│  │                                        │  │                                        │  │
│  ╰────────────────────────────────────────╯  ╰────────────────────────────────────────╯  │
│                                                                                          │
│  ╭────────────────────────────────────────╮  ╭────────────────────────────────────────╮  │
│  │ (OP)  Ops                         (2)  │  │ (SA)  Sam (muted)                 (2)  │  │
│  │                                        │  │                                        │  │
│  ╰────────────────────────────────────────╯  ╰────────────────────────────────────────╯  │
│  ( Home ) ( Music ) ( Agents ) ( System ) (( Messages )) ( More )        (bell) (pin)    │
│                                                                                          │
│                                                                                          │
╰──────────────────────────────────────────────────────────────────────────────────────────╯
```

### Empty state

Content area 100 px tall (3 rows of the tile grid). The card resizes to fit it with the resize preset.

```text
 ╭────────────────────────────────────────────────────────────────────────────────────╮
 │                                        [g]                                         │
 │                                                                                    │
 │                                   All caught up                                    │
 │                            Unread Blip chats show here                             │
 ╰────────────────────────────────────────────────────────────────────────────────────╯
```

### Source unavailable

```text
 ╭────────────────────────────────────────────────────────────────────────────────────╮
 │                                        [g]                                         │
 │                                                                                    │
 │                                Blip is not running                                 │
 │                       Open Blip and unread chats will appear                       │
 ╰────────────────────────────────────────────────────────────────────────────────────╯
```

## Page: dayflow

A hero row (recording indicator, state word, the one action that fits the state, Open Dayflow when its panel is installed) over three stat tiles: frames today, last frame as relative time, storage. A Blocks pending line shows only when there are some. Buttons run `dayflow pause|resume`.

```text
╭──────────────────────────────────────────────────────────────────────────────────────────╮
│  12:41  14C                                                                  Fri 18 Dec  │
│                                                                                          │
│                                                                                          │
│  ╭────────────────────────────────────────────────────────────────────────────────────╮  │
│  │  (rec) Recording                                    ( Pause )   ( Open Dayflow )   │  │
│  │                                                                                    │  │
│  ╰────────────────────────────────────────────────────────────────────────────────────╯  │
│                                                                                          │
│  ╭──────────────────────────╮ ╭──────────────────────────╮ ╭──────────────────────────╮  │
│  │ Frames today             │ │ Last frame               │ │ Storage                  │  │
│  │                          │ │                          │ │                          │  │
│  │ 1,284                    │ │ 12 s ago                 │ │ 3.2 GB                   │  │
│  │                          │ │                          │ │                          │  │
│  ╰──────────────────────────╯ ╰──────────────────────────╯ ╰──────────────────────────╯  │
│                                                                                          │
│  Blocks pending: 2                                                                       │
│  ( Home ) ( Music ) ( Agents ) ( System ) (( Dayflow )) ( More )         (bell) (pin)    │
│                                                                                          │
│                                                                                          │
╰──────────────────────────────────────────────────────────────────────────────────────────╯
```

### Empty state

Content area 100 px tall (3 rows of the tile grid). The card resizes to fit it with the resize preset.

```text
 ╭────────────────────────────────────────────────────────────────────────────────────╮
 │                                        [g]                                         │
 │                                                                                    │
 │                                No frames yet today                                 │
 │          Dayflow is installed but has recorded nothing; Resume starts it           │
 ╰────────────────────────────────────────────────────────────────────────────────────╯
```

### Source unavailable

```text
 ╭────────────────────────────────────────────────────────────────────────────────────╮
 │                                        [g]                                         │
 │                                                                                    │
 │                               Dayflow did not answer                               │
 │                    Open the Dayflow app, then reopen this page                     │
 ╰────────────────────────────────────────────────────────────────────────────────────╯
```

## Page: shelf

Files dropped on the pill, newest first. Four rows of 64 px show at once; a longer shelf scrolls one row per wheel notch, with a thin mark at the right edge. An empty page keeps room for the first file dropped while it is open. Each row is the file name over its folder, with open, show in folder, copy path and remove. The shelf holds references only and empties itself after an hour.

```text
╭──────────────────────────────────────────────────────────────────────────────────────────╮
│  12:41  14C                                                                  Fri 18 Dec  │
│                                                                                          │
│                                                                                          │
│  ╭────────────────────────────────────────────────────────────────────────────────────╮  │
│  │  design.pdf                                   ( open ) ( folder ) ( copy ) ( x )   │  │
│  │  ~/Downloads                                                                       │  │
│  ╰────────────────────────────────────────────────────────────────────────────────────╯  │
│                                                                                          │
│  ╭────────────────────────────────────────────────────────────────────────────────────╮  │
│  │  shot-01.png                                  ( open ) ( folder ) ( copy ) ( x )   │  │
│  │  ~/Pictures                                                                        │  │
│  ╰────────────────────────────────────────────────────────────────────────────────────╯  │
│                                                                                          │
│  ╭────────────────────────────────────────────────────────────────────────────────────╮  │
│  │  notes.md                                     ( open ) ( folder ) ( copy ) ( x )   │  │
│  │  ~/Documents                                                                       │  │
│  ╰────────────────────────────────────────────────────────────────────────────────────╯  │
│  ( Home ) ( Music ) ( Agents ) ( System ) (( Shelf )) ( More )           (bell) (pin)    │
│                                                                                          │
│                                                                                          │
╰──────────────────────────────────────────────────────────────────────────────────────────╯
```

### Empty state

Content area 100 px tall (3 rows of the tile grid). The card resizes to fit it with the resize preset.

```text
 ╭────────────────────────────────────────────────────────────────────────────────────╮
 │                                        [g]                                         │
 │                                                                                    │
 │                              Drop files on the island                              │
 │                        Dropped files wait here for an hour                         │
 ╰────────────────────────────────────────────────────────────────────────────────────╯
```

### Source unavailable

```text
 ╭────────────────────────────────────────────────────────────────────────────────────╮
 │                                        [g]                                         │
 │                                                                                    │
 │                            The shelf could not be read                             │
 │            Dropped files are held in memory; restart the shell to reset            │
 ╰────────────────────────────────────────────────────────────────────────────────────╯
```

## Page: inbox

Notifications the Island received while it owns them, newest first, as many as fit (three rows of 64 px under a 28 px header). An empty page keeps room for the first one that arrives while it is open. The header carries the focus switch, `N held` while focus holds notifications, and Clear all. Each row is app and title over the body, its default action only when the sender declared one, and dismiss. Present only while the Island owns notifications.

```text
╭──────────────────────────────────────────────────────────────────────────────────────────╮
│  12:41  14C                                                                  Fri 18 Dec  │
│                                                                                          │
│                                                                                          │
│  (( Focus ))  2 held                                                     ( Clear all )   │
│                                                                                          │
│  ╭────────────────────────────────────────────────────────────────────────────────────╮  │
│  │  Mail  Build failed on main                                         ( open ) ( x ) │  │
│  │  Details of the notification body                                                  │  │
│  ╰────────────────────────────────────────────────────────────────────────────────────╯  │
│                                                                                          │
│  ╭────────────────────────────────────────────────────────────────────────────────────╮  │
│  │  Calendar  Design review in 10 min                                  ( open ) ( x ) │  │
│  │  Details of the notification body                                                  │  │
│  ╰────────────────────────────────────────────────────────────────────────────────────╯  │
│                                                                                          │
│  ╭────────────────────────────────────────────────────────────────────────────────────╮  │
│  │  Blip  Mom: dinner at 7                                             ( open ) ( x ) │  │
│  │  Details of the notification body                                                  │  │
│  ╰────────────────────────────────────────────────────────────────────────────────────╯  │
│  ( Home ) ( Music ) ( Agents ) ( System ) (( Inbox )) ( More )           (bell) (pin)    │
│                                                                                          │
│                                                                                          │
╰──────────────────────────────────────────────────────────────────────────────────────────╯
```

### Empty state

Content area 100 px tall (3 rows of the tile grid). The card resizes to fit it with the resize preset.

```text
 ╭────────────────────────────────────────────────────────────────────────────────────╮
 │                                        [g]                                         │
 │                                                                                    │
 │                                  No notifications                                  │
 │              New ones appear here while the Island owns notifications              │
 ╰────────────────────────────────────────────────────────────────────────────────────╯
```

### Source unavailable

```text
 ╭────────────────────────────────────────────────────────────────────────────────────╮
 │                                        [g]                                         │
 │                                                                                    │
 │                       The Island does not own notifications                        │
 │  Another daemon holds them; turn the setting on and disable omarchy.notifications  │
 ╰────────────────────────────────────────────────────────────────────────────────────╯
```

## Page: settings

Grouped, scrolling sections (KTD8): Activities, Agents, Pages, Appearance, then the Omacontrol shortcuts while it is available. Each section is a label-role header over rows of toggles (label left, capsule switch right) in two columns; a row is 28 px with an 8 px gap. New settings add rows; existing controls never shrink. Section order and membership come from `SettingsGroups.js`; every toggle key appears exactly once.

Scroll spec:

- The page is a `Flickable` inside the card. Card height is the maximum, 380 px; the viewport is the 280 px content area.
- Wheel: 56 px per notch (two rows), eased with the snap preset. Drag scrolls with the pointer; release flicks with Qt's default deceleration.
- Overflow cue: a 24 px fade of the body surface colour at the top and bottom edge, shown only on a side that has more content, hidden at the ends. No scrollbar.
- Scroll position resets to the top each time the card opens.
- Page change to Settings from a shorter page uses the resize preset like any other page.

```text
╭──────────────────────────────────────────────────────────────────────────────────────────╮
│  12:41  14C                                                                  Fri 18 Dec  │
│                                                                                          │
│                                                                                          │
│  Activities                                                                              │
│                                                                                          │
│  Dictation             (on  )      Media                 (on  )                          │
│                                                                                          │
│  Charging              (on  )      Hud                   (on  )                          │
│                                                                                          │
│  Screen recording      (on  )      Privacy dots          (on  )                          │
│                                                                                          │
│  Agents                                                                                  │
│                                                                                          │
│  Agents                (on  )      Claude permissions    (off )                          │
│                                                                                          │
│  Pages                                                                                   │
│                                                                                          │
│  Messages              (on  )      Dayflow               (on  )                          │
│  ░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░scroll for Appearance░  │
│  ░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░  │
│                                                                                          │
│  ( Home ) ( Music ) ( Agents ) ( System ) (( More ))                     (bell) (pin)    │
│                                                                                          │
│                                                                                          │
╰──────────────────────────────────────────────────────────────────────────────────────────╯
```

Viewport shown at scroll top. The shaded band is the bottom fade cue; the remaining sections (Pages rows, Appearance with open and close delay, camera width, edge light, background blur) are reached by wheel or drag.

Appearance holds the new `edgeLight` and `glass` rows. The background blur row carries helper text: it needs the layer rule documented in the README.

### Empty state

Settings has no data to be empty of: every toggle has a default, so the page always shows the groups. This subsection exists so the contract has no gaps.

```text
 ╭────────────────────────────────────────────────────────────────────────────────────╮
 │                                        [g]                                         │
 │                                                                                    │
 │                                  Nothing to show                                   │
 │                Not reachable: settings always render their defaults                │
 ╰────────────────────────────────────────────────────────────────────────────────────╯
```

### Source unavailable

The source is the plugin's own `shell.json` entry. When it does not exist yet, the controls are disabled and a one line note replaces the Save path:

```text
 ╭────────────────────────────────────────────────────────────────────────────────────╮
 │                                        [g]                                         │
 │                                                                                    │
 │                           Enable the Island plugin first                           │
 │                     There is no settings entry to save to yet                      │
 ╰────────────────────────────────────────────────────────────────────────────────────╯
```

## Edge light

A 2 px line along the bottom edge of the compact body, drawn inside the 1 px rim, showing the top activity's state (R20, `Edge.js`). Shown in compact only; it follows the body's bottom edge between the corner curves and never touches the rim. The `edgeLight` setting (default on) turns it off. With nothing live it is off and nothing repaints.

| Mode | When | Colour token | Behaviour | Reduce-motion |
|---|---|---|---|---|
| off | nothing live, or `edgeLight` off | - | not drawn | - |
| breathe | agents are working | `Color.accent` | opacity 0.35 to 1.0 and back over 2.4 s, ease in-out (proposed) | static at 0.7 opacity |
| fill | the top activity has progress (download, timer, recording) | `Color.accent` | width = progress x line length, left to right; value changes with the snap preset | set instantly |
| sweep | a new alert arrives (once per alert id) | `Color.urgent` | a 12 column highlight crosses left to right in 600 ms with the resize preset (proposed) | 120 ms fade in and out in place |

Compact body (37 columns). Text row, then the edge light row inside the rim:

```text
──────╯                                   ╰──────
      │12:41      [camera cutout]    [g]2:41│
      │━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━│  breathe: opacity 0.35 <-> 1.0, 2.4 s (accent)
      ╰───────────────────────────────────╯
```

```text
──────╯                                   ╰──────
      │12:41      [camera cutout]    [g]2:41│
      │━━━━━━━━━━━━━━━━━━━━━              │  fill: 60% (accent)
      ╰───────────────────────────────────╯
```

```text
──────╯                                   ╰──────
      │12:41      [camera cutout]    [g]2:41│
      │        ━━━━━━━━━━━━               │  sweep: frame at 40% of 600 ms (urgent)
      ╰───────────────────────────────────╯
```


## Card frame

Every card page shares one frame: the 28 px band (the compact pill row) on top, the page content, then a 28 px chip row at the bottom with the page chips (at most six, `Pages.MAX_CHIPS`, More always last), the Do Not Disturb bell and the pin. The inset is 18 px on all sides and the chip row is separated from the content by one 8 px gap. Chips are capsules; the current chip uses `Style.selectedFill`.

---

# Island 0.8 in the bar (proposed)

Approval: pending owner review. No QML changes until it is given.

Everything above stays the 0.7.0 contract. This part changes where the closed Island lives and how the card is arranged. Spacing, type, motion, state fills and theme colours carry over unchanged.

## 0.8 Closed: the pill is part of the bar

The pill is a bar widget inside Omarchy's bar. It no longer floats above it. It is 28 px high, or as high as the bar when the bar is lower: Omarchy's own default is 26 px. Bar rows below are 100 columns wide, shortened from the real screen.

No notch, or an external screen. The pill is centered on the screen:

```text
[1] 2 3 4                        (12:41   [art] Song title    ||| )               [wifi] [vol] [bat]
```

Notched MacBook. The pill wraps the camera, and nothing is drawn under it:

```text
[1] 2 3 4                      (12:41   #### camera ####   [g] 2:41)              [wifi] [vol] [bat]
```

If the live trial on issue #101 fails, the notched screen uses Omarchy's own placement, beside the right-hand widgets:

```text
[1] 2 3 4                                 #### camera ####     (12:41  [g] 2:41)  [wifi] [vol] [bat]
```

The pill shows the time on the left, as it does now. The stock clock is hidden the same way as in 0.7.0: the owner of the desktop runs `omarchy plugin disable omarchy.clock`. Island still never edits the bar.

## 0.8 Closed: when room runs out

Each screen is measured on its own. The pill steps down at once and steps back up only with 12 px to spare, so it never flickers.

| Step | Shows | Drawn as |
|---|---|---|
| full | time, icon, title | `(12:41   [art] Song title    ||| )` |
| short | time, icon | `(12:41  [art])` |
| icon | the icon alone, or the time when nothing is live | `([art])` |
| hidden | nothing, only when an icon does not fit either | |

On a notched screen each step keeps clear of the camera:

| Step | Drawn as |
|---|---|
| full | `(12:41   #### camera ####   [g] 2:41)` |
| short | `(12:41   #### camera ####   [g])` |
| icon | `(#### camera ####   [g])` |
| hidden | nothing |

When neighbouring widgets cannot be measured, the pill stays at the icon step.

## 0.8 Closed: second activity

A second live activity gets its own round bubble, 6 px from the pill as shipped today, inside the bar. It goes first when room runs out.

```text
[1] 2 3 4                   (12:41   [art] Song title    ||| ) ([timer])          [wifi] [vol] [bat]
```

## 0.8 Closed: alerts

An alert is the one thing that may drop below the bar while the card is closed. It opens from the pill, keeps its 0.7.0 size of 360 x 76 px, and leaves by itself.

## 0.8 Card frame

- Opens directly under the pill, on the screen that was clicked. A key binding opens it on the focused screen; Escape closes it.
- One row of icon tabs at the bottom. The current tab is filled. There are seven tabs, one more than the 0.7.0 limit of six, because icons are narrower than words. The other pages (Inbox, Shots, Messages, Dayflow, Settings) are under `[more]`.
- The 0.7.0 type scale stays. A page uses at most three of its sizes, and labels differ by colour rather than by smaller text.
- Groups are separated by space. A box is used only for something that can be pressed.
- The card is as tall as its content, up to 380 px.

## 0.8 Page: Home

One main thing, then what is next. Nothing is repeated between rows.

```text
╭──────────────────────────────────────────────────────────────────────────────────────────╮
│                                                                                          │
│  12:41  Sun 27 Dec                                                            14C Clear  │
│                                                                                          │
│                                                                                          │
│  [art]   Song title                                                                      │
│          Artist                                               [prev]   [pause]   [next]  │
│          ━━━━━━━━━━━━━━━━━━━━━━━━━━━──────────────────────────────   1:52 / 3:40         │
│                                                                                          │
│                                                                                          │
│  next                                                                                    │
│  Design review                                                         14:00   ( Join )  │
│  Call mum                                                                         18:00  │
│                                                                                          │
│  ( DND )   ( Mute mic )   ( Timer 5:00 )                                                 │
│                                                                                          │
│  ((home))   [music]    [agents]    [todo]    [shelf]    [system]  [bell]  [pin]  [more]  │
│                                                                                          │
╰──────────────────────────────────────────────────────────────────────────────────────────╯
```

Nothing playing and nothing planned:

```text
╭──────────────────────────────────────────────────────────────────────────────────────────╮
│                                                                                          │
│  12:41  Sun 27 Dec                                                            14C Clear  │
│                                                                                          │
│                                                                                          │
│  Nothing planned                                                                         │
│                                                                                          │
│  ( DND )   ( Mute mic )   ( Timer 5:00 )                                                 │
│                                                                                          │
│  ((home))   [music]    [agents]    [todo]    [shelf]    [system]  [bell]  [pin]  [more]  │
│                                                                                          │
╰──────────────────────────────────────────────────────────────────────────────────────────╯
```

## 0.8 Page: Music

```text
╭──────────────────────────────────────────────────────────────────────────────────────────╮
│                                                                                          │
│  12:41  Sun 27 Dec                                                            14C Clear  │
│                                                                                          │
│                                                                                          │
│  ╭────────────╮   Song title                                                             │
│  │            │   Artist, Album                                                          │
│  │    art     │                                                                          │
│  │            │   ━━━━━━━━━━━━━━━━━━━━━━━━━━───────────────────   1:52 / 3:40            │
│  │            │                                                                          │
│  ╰────────────╯   [shuffle]   [prev]   [pause]   [next]   [repeat]                       │
│                                                                                          │
│  player                                                                                  │
│  (( Spotify ))   ( Firefox )                                                             │
│                                                                                          │
│  playing on                                                                              │
│  (( Speakers ))   ( Headphones )   ( HDMI )               volume  ━━━━━━━━━━──────  62%  │
│                                                                                          │
│   [home]   ((music))   [agents]    [todo]    [shelf]    [system]  [bell]  [pin]  [more]  │
│                                                                                          │
╰──────────────────────────────────────────────────────────────────────────────────────────╯
```

Per-app volume opens in place of the player and output rows, from the volume label:

```text
╭──────────────────────────────────────────────────────────────────────────────────────────╮
│  volume by app                                                                           │
│  Spotify                                                      ━━━━━━━━━━━━━━──────  70%  │
│  Firefox                                                      ━━━━━━━━────────────  40%  │
│  Discord                                                      ━━━━━━━━━━━━━━━━━━━━ 100%  │
│                                                                                          │
│  ( Back )                                                                                │
╰──────────────────────────────────────────────────────────────────────────────────────────╯
```

Lyrics, when turned on, use the same place. The current line is in the main text colour:

```text
╭──────────────────────────────────────────────────────────────────────────────────────────╮
│  The line before this one                                                                │
│  The line being sung now                                                                 │
│  The line after this one                                                                 │
╰──────────────────────────────────────────────────────────────────────────────────────────╯
```

## 0.8 Page: Agents

Whoever is waiting for an answer comes first.

```text
╭──────────────────────────────────────────────────────────────────────────────────────────╮
│                                                                                          │
│  12:41  Sun 27 Dec                                                            14C Clear  │
│                                                                                          │
│                                                                                          │
│  needs you                                                                               │
│  [!]  claude   island-ui                            wants to run a command   ( Review )  │
│                                                                                          │
│  working                                                                                 │
│  [.]  codex   pace-api                                                            4 min  │
│  [.]  opencode   site                                                            12 min  │
│                                                                                          │
│  done                                                                                    │
│  [ok] claude   docs                                                           3 min ago  │
│                                                                                          │
│   [home]    [music]   ((agents))   [todo]    [shelf]    [system]  [bell]  [pin]  [more]  │
│                                                                                          │
╰──────────────────────────────────────────────────────────────────────────────────────────╯
```

Review opens the 0.7.0 permission card, which shows the whole request.

## 0.8 Page: Reminders and Todo

One box for both: words with a time become a reminder, anything else becomes a task.

```text
╭──────────────────────────────────────────────────────────────────────────────────────────╮
│                                                                                          │
│  12:41  Sun 27 Dec                                                            14C Clear  │
│                                                                                          │
│                                                                                          │
│  ╭────────────────────────────────────────────────────────────────────────────────────╮  │
│  │ call mum 6pm                                                                       │  │
│  ╰────────────────────────────────────────────────────────────────────────────────────╯  │
│  Reminder, today 18:00                                                          ( Add )  │
│                                                                                          │
│  reminders                                                                               │
│  Water plants                                                        every Friday 09:00  │
│                                                                                          │
│  todo                                                                                    │
│  [ ]  Send the roof quote                                                  due tomorrow  │
│  [ ]  Order filament                                                                     │
│  [x]  Book the van                                                                       │
│                                                                                          │
│   [home]    [music]    [agents]   ((todo))   [shelf]    [system]  [bell]  [pin]  [more]  │
│                                                                                          │
╰──────────────────────────────────────────────────────────────────────────────────────────╯
```

The line under the box says what was understood before anything is saved.

A timer or stopwatch is started from Home and shows there while it runs:

```text
╭──────────────────────────────────────────────────────────────────────────────────────────╮
│  [stopwatch]   04:12.6                                  ( Lap )   ( Pause )   ( Reset )  │
╰──────────────────────────────────────────────────────────────────────────────────────────╯
```

## 0.8 Page: Shelf

```text
╭──────────────────────────────────────────────────────────────────────────────────────────╮
│                                                                                          │
│  12:41  Sun 27 Dec                                                            14C Clear  │
│                                                                                          │
│                                                                                          │
│  [pdf]   [png]   [zip]   [dir]                                                           │
│  quote   roof    logs    photos                                                          │
│                                                                                          │
│                                                                                          │
│  1 selected                                                                              │
│  ( Copy to... )   ( Move to... )   ( Remove )                                            │
│                                                                                          │
│   [home]    [music]    [agents]    [todo]   ((shelf))   [system]  [bell]  [pin]  [more]  │
│                                                                                          │
╰──────────────────────────────────────────────────────────────────────────────────────────╯
```

Empty: "Drop files here". Copy is the default. An item leaves the shelf only after a move has finished.

## 0.8 Page: System

```text
╭──────────────────────────────────────────────────────────────────────────────────────────╮
│                                                                                          │
│  12:41  Sun 27 Dec                                                            14C Clear  │
│                                                                                          │
│                                                                                          │
│  Battery                                                          82%   3 h 10 min left  │
│  Processor                                                                          12%  │
│  Memory                                                                             41%  │
│  Disk                                                                       212 GB free  │
│                                                                                          │
│  ( Wi-Fi )   ( Bluetooth )   ( Night light )   ( Keep awake )                            │
│                                                                                          │
│   [home]    [music]    [agents]    [todo]    [shelf]   ((system)) [bell]  [pin]  [more]  │
│                                                                                          │
╰──────────────────────────────────────────────────────────────────────────────────────────╯
```

## 0.8 Page: More

```text
╭──────────────────────────────────────────────────────────────────────────────────────────╮
│                                                                                          │
│  12:41  Sun 27 Dec                                                            14C Clear  │
│                                                                                          │
│                                                                                          │
│  ( [inbox] Inbox )       ( [shots] Shots )       ( [msg] Messages )                      │
│                                                                                          │
│  ( [cal] Dayflow )       ( [gear] Settings )                                             │
│                                                                                          │
│   [home]    [music]    [agents]    [todo]    [shelf]    [system]  [bell]  [pin]  [more]  │
│                                                                                          │
╰──────────────────────────────────────────────────────────────────────────────────────────╯
```

## 0.8 Unchanged

The alert, the permission card, Inbox, Shots, Messages, Dayflow and Settings keep their 0.7.0 layouts and get only the new frame and tab row.
