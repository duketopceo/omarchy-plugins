---
title: Island in the Bar - Plan
type: feat
date: 2026-12-28
artifact_contract: ce-unified-plan/v1
product_contract_source: ce-plan-bootstrap
execution: code
---

# Island in the Bar - Plan

**Target repo:** duketopceo/omarchy-plugins (plugin `plugins/io.github.duketopceo.island/`)

## Goal Capsule

- **Objective:** The owner's top bar has Island as its center: the live pill reads as part of the bar, the card drops from it, and every 0.7.0 feature still works there, with clipboard, album art on Home, a liquid two-activity split, glass on every screen and opt-in AI digests added in a SwiftUI-like style.
- **Means:** Island ships a native Omarchy `bar-widget` placed in `bar.layout.center`, paired with a `service` entry point that owns all logic (KTD1, KTD2).
- **Authority:** settled decisions in Product Contract Key Decisions, then R-IDs, then KTDs, then unit text.
- **Stop conditions:** stop at U1 and report if the bar widget cannot read Island's service through `bar.shell.serviceFor` (KTD2), naming the upstream Omarchy change needed, and do not start U2; stop if bar integration would require editing `/usr/share/omarchy`; stop if any rival source text would be copied.
- **Execution profile:** U1 then U2 sequentially. Then U3 in parallel with the serial chain U4 → U5 → U6 → U7. U8 runs after U3-U7 (it restyles every surface they add). U9 last. Units sharing files never run concurrently.
- **Finish and ship:** `ce-work` implements and verifies locally; the calling pipeline reviews, opens the PR and installs the branch build locally; the owner merges.

---

## Product Contract

### Summary

Island 0.8.0 moves from its own overlay window into the Omarchy bar's center slot as a bar widget backed by a plugin service. The card keeps opening from the pill. It adds a clipboard section backed by the owner's CopyQ plugin, extends the album-art wash to Home, replaces the second-activity bubble with a liquid split pill, makes the existing glass option visible on every screen, adds opt-in AI digests via OpenRouter, and restyles every surface in a SwiftUI-like way.

### Problem Frame

Island today is a separate layer-shell window (`IslandWindow.qml`, namespace `omarchy-island`) drawn over the empty center of the bar. The owner wants it to be the bar's center, not something hovering above it. The 0.7.0 redesign changed little visibly. Some rival-inspired pieces exist but are half-done: a glass toggle (opaque on the notched screen, never verified live), an art-tinted gradient only on the open player card, and a detached bubble for a second activity. Clipboard and AI digests do not exist.

### Key Decisions

- **Island lives in the top bar, replacing the bar's center section, not as a separate overlay window.** (session-settled: user-directed — chosen over keeping the IslandWindow overlay: owner said "its a actual part of the top bar, replacing top center, not an overlay".) Governs R1, R2, R3.
- **Clipboard comes from the owner's CopyQ plugin, not a history inside Island.** (session-settled: user-directed — chosen over an Island clipboard history: owner said "copyq my own plugin".) Governs R8, R9.
- **Phone mirroring is excluded.** (session-settled: user-directed — chosen over adding it: owner said "phone mirror ignore dont add that".)
- **Build the rest of the not-yet-built list: album-art wash, split pill with liquid-glass merge, real blur, AI digests.** (session-settled: user-directed — chosen over leaving them unbuilt: owner said "the rest lfg".) Governs R10-R16.
- **Agent features stay off by default.** (session-settled: user-directed — chosen over agents on by default: owner never checks agent prompts.) Governs R4.
- **Rival repos are idea references only.** (session-settled: user-directed — chosen over vendoring MIT rival code: owner asked for our own implementation.)
- **Island never writes Hyprland config or edits `/usr/share/omarchy` or other plugins' files.** (session-settled: user-directed — chosen over runtime Hyprland edits or shell patches: package files are wiped on update.) Governs R13, R14.

### Requirements

**Bar integration**

- R1. Island's pill renders inside the bar's `center` section as a bar widget on every bar surface (per monitor), with no separate overlay window for the pill.
- R2. Clicking or hovering the pill opens Island's card attached under the pill, and opening it closes any other open bar panel (one popup at a time).
- R3. On a top bar over a camera cutout, the pill sits where the shell draws the center section (beside the right section) as a plain capsule with no camera ears (see Assumptions A1).
- R4. Every 0.7.0 feature (pages, alerts, HUD, timer, media, calendar, inbox, shelf, file drops on the pill, IPC `qs ipc call island ...`, settings) keeps working from the bar-hosted pill and card, with agents still off by default.
- R5. When Island is not placed in the bar layout, no pill or alerts appear; IPC `open settings` shows the card centered under the bar on the focused screen with the placement command, and the README says the same.

**SwiftUI-style interface**

- R6. Every surface uses grouped inset sections, a clear large-title / headline / body / caption hierarchy and material layers (translucent card fill when the Glass setting is on).
- R7. All remaining Nerd Font glyphs in pills, chips, page tabs and system rows draw as Island stroke icons, including chip icons beside their labels.

**Clipboard (CopyQ)**

- R8. Home shows a Clipboard section with the three most recent text clips from CopyQ when CopyQ is running; clips the owner's CopyQ plugin treats as secret, hidden or non-text never show.
- R9. Clicking the section header opens the owner's `lukedaduke.copyq` overlay; clicking a clip copies exactly that clip back through CopyQ, or nothing if it has since changed.

**Album art**

- R10. When media is playing, the Home media hero and the player page sit on one colour wash taken from the album art, with text contrast held at 4.5:1 or the wash dimmed until it is.

**Split pill**

- R11. With two live activities (for example a timer and media), the pill splits into two capsules, one per activity, replacing the 0.7.0 second-activity bubble; each half opens its activity's card page.
- R12. The split and the re-merge animate as one liquid body pulling apart and rejoining (no pointer-reactive jelly); reduce-motion replaces it with a crossfade.

**Blur**

- R13. With the owner-added Hyprland Lua layer rule documented in the README and the existing Glass setting on, the card shows real background blur on every screen, the notched laptop screen included.
- R14. Island never writes Hyprland config and works unchanged without the rule.

**AI digests**

- R15. With digests turned on (off by default), Island can summarise the notification inbox and today's calendar into a short digest shown on a Digest card page, on demand or on an owner-chosen schedule.
- R16. Digest calls go through OpenRouter with an owner-set daily spend cap that no single call can exceed; once the cap is reached no call is made until the next day, and the key is read from omaseal at call time and never logged, put in argv or stored.

### Success Criteria

- Looking at an external monitor's top bar, the owner sees one bar with Island in its center, not a second shape over it.
- The card visibly reads differently from 0.7.0: art wash on Home, glass card, split pill and the icon set are all visible in a normal day.

### Scope Boundaries

- Phone mirroring: excluded by the owner.
- Agent features: unchanged, stay off by default.
- Not built (considered): a fallback overlay mode when the widget is not placed. It would keep the overlay path alive against the owner's decision; R5 covers the unplaced case. Revisit if the owner asks for it.
- Not built (considered): Island writing `bar.layout` itself. Placement is an owner action through `omarchy bar move`; the install step for this branch does it once on the owner's machine.
- Not built (considered): camera ears on the notched laptop screen. The shell places the center section beside the right section there (`BarModel.centerBesideRight`); true notch centering needs an upstream Omarchy hook (see Deferred).

#### Deferred to Follow-Up Work

- An upstream omacom/omarchy request for a bar option to keep the center section at the camera notch, which would restore R3's ears.

### Sources

- `/usr/share/omarchy/shell/plugins/bar/README.md`: `center` box semantics, third-party `kinds: ["bar-widget"]` + `barWidget` entry point, `bar.requestPopout/releasePopout`.
- `/usr/share/omarchy/shell/shell.qml` (`serviceFor`, `pluginShellFor`, the note that relative-path imports do not share singleton state) and `plugins/io.github.duketopceo.numbat/manifest.json` (`kinds: ["service","bar-widget"]`): the supported service + widget pairing.
- `/usr/share/omarchy/shell/plugins/bar/BarModel.js` (`centerBesideRight`) and `Bar.qml`: center placement on cutout screens.
- `/usr/share/omarchy/shell/Ui/PopupCard.qml`: focus grab covering both the card and its bar window.
- `plugins/lukedaduke.copyq/bin/copyq-list.py` (rows with secrets moved out by `classify_secret`, each with a fingerprint) and `bin/copyq-activate.sh --copy-only --index N --fp FP` (fingerprint-checked copy).
- Existing Island pieces reused: `Edge.surfaceAlpha` and the `glass` setting, `ArtTint.qml` + `Tint.pick`, `Bubble.qml` and `Presentation.bubbleVisible` (replaced), `Activity.js` priority.

---

## Planning Contract

### Key Technical Decisions

- KTD1. Island's manifest declares `kinds: ["service", "bar-widget"]` (dropping `panel`): `IslandService.qml` (new, non-visual) takes over sources, settings, IPC and card creation from `Island.qml`; `IslandBar.qml` (new) is the `barWidget` entry point. Instantiates the bar Key Decision (R1, R4).
- KTD2. Shared state goes through the shell's own-service lookup: each `IslandBar.qml` instance binds to `bar.shell.serviceFor("io.github.duketopceo.island")` and calls actions on it. A qmldir singleton was rejected because the shell documents that relative-path imports do not share singleton state; `numbat` proves the service pairing in this repo.
- KTD3. The card stays Island's own surface (`CardWindow.qml`, the old `IslandWindow.qml` reduced to card, alerts and HUD), anchored under the widget's on-screen box. Opening the card calls `bar.requestPopout(widget)`; transient alerts and the HUD never call it and never take focus. `PopupCard` was rejected because it imposes the shell's card chrome and size model on Island's morphing shape.
- KTD4. Hover and dismissal span both surfaces: the hover input to `Hover.js` is (pill hovered OR card hovered), from a `HoverHandler` in `IslandBar.qml` and one in `CardWindow.qml`, with the existing close delay covering the gap; the outside-click focus grab lists both the card window and the widget's bar window, as `PopupCard.qml` does.
- KTD5. Split pill: `SplitPill.qml` replaces `Bubble.qml`, the `split` presentation mode, `Presentation.bubbleVisible` and the bubble geometry. The two activities come from the existing `Activity.js` priority order. The main capsule keeps the clock and privacy dots plus the higher-priority activity; the second capsule pulls out beside it. The two capsules render as one `ShaderEffect` (signed-distance union of two rounded rects, blend radius animated by `Motion.js` springs); reduce-motion swaps to a crossfade.
- KTD6. Album-art wash: `ArtWash.qml` wraps the existing `ArtTint.qml` + `Tint.pick` gradient and replaces the inline gradient in the old window, so the player page and the Home media hero share one wash. `Tint.js` gains a pure `washDim(artRgb, textRgb)` returning the overlay alpha that holds 4.5:1.
- KTD7. Clipboard: `bin/island-clipboard` runs the installed `lukedaduke.copyq` plugin's `bin/copyq-list.py 10` (read-only use of its file) and keeps the first three text rows, so the overlay and Island share one secret policy. It also drops `application/x-copyq-hidden` rows and passes each row's fingerprint through. Copy-back calls that plugin's `bin/copyq-activate.sh --copy-only --index <n> --fp <fp>`. The header opens the overlay with `omarchy-shell shell toggle lukedaduke.copyq`. A pure `Clipboard.js` shapes rows (R8, R9).
- KTD8. Glass reuses the existing `glass` setting and `Edge.surfaceAlpha`; the card body below the bar turns translucent on every screen including cutout screens, and only a surface fused to the camera cutout stays opaque. The README rule is rechecked against `CardWindow.qml`'s namespace (R13, R14).
- KTD9. Digests: `bin/island-digest` (Python, stdlib only) is the sole owner of the spend gate.
  1. Input: the newest 30 inbox items and today's agenda; items from apps in a `digestExcludeApps` setting are left out.
  2. Redaction: sender plus the first 80 characters of a body, then URLs become `[link]`, runs of 4 to 10 digits become `[code]`, and key-shaped strings (the CopyQ plugin's `classify_secret` patterns) become `[secret]`.
  3. Key: `omaseal get openrouter <account>` read into memory, sent in a request header through `urllib`; never argv, logs or files.
  4. Cap: each request sends a fixed `max_tokens` of 300 and is refused when today's spend plus its worst-case cost (listed model price × input estimate + 300 output tokens) would pass the cap. Spend comes from `usage.cost` (requested with `usage: {include: true}`); if absent, the call is recorded at the full daily cap.
  5. Defaults: off, cap $0.05/day, a cheap default model, account `island`, schedule `manual` (option `every_hours`, integer, minimum 1).
  `Digest.js` (pure) renders states and enforces the schedule floor; it does not decide spend (R15, R16).
- KTD10. SwiftUI pass reuses 0.7.0 `Tokens.js` roles: adds `largeTitle` and `headline` roles, an inset-grouped `Section.qml` atom (rounded group, hairline separators, 16 px insets), and draws the remaining glyphs in `Icons.js`; chips render `Icon` + label separately (R6, R7).

### High-Level Technical Design

Component shape after the change:

```mermaid
flowchart LR
  subgraph Shell[omarchy-shell process]
    Bar[omarchy.bar surface per monitor] -->|loads in layout.center| IB[IslandBar.qml widget]
    Svc[IslandService.qml<br/>sources, settings, IPC] -->|serviceFor| IB
    IB -->|requestPopout| Bar
    Svc -->|creates| Card[CardWindow.qml<br/>card, alerts, HUD]
    IB -->|anchor rect| Card
    Card --> Pages[Home / Music / Digest / Settings ...]
  end
  Pages -->|copyq-list.py, copyq-activate.sh| CQ[(lukedaduke.copyq helpers + CopyQ)]
  Pages -->|shell toggle| CQO[lukedaduke.copyq overlay]
  Svc -->|island-digest| OR[(OpenRouter)]
  Svc -.key from omaseal, sent as request header.-> OR
```

Pill states (directional):

```mermaid
stateDiagram-v2
  [*] --> Idle
  Idle --> Single: one live activity
  Single --> Split: second live activity
  Split --> Single: one ends
  Single --> Idle: none live
  Idle --> CardOpen: click/hover
  Single --> CardOpen: click/hover
  Split --> CardOpen: click a half (opens its page)
  CardOpen --> Idle: outside click / other bar panel opens
```

### Assumptions

- A1. On the notched laptop screen the pill takes the shell's center placement beside the right section, as a plain capsule (owner may later prefer an upstream notch-center hook; see Deferred).
- A2. While the bar is hidden, alerts and the HUD still appear transiently on `CardWindow.qml`; the pill is not shown.
- A3. The owner places Island with `omarchy bar move io.github.duketopceo.island center` (or the shell.json `center` entry); the branch install does this once.
- A4. The `lukedaduke.copyq` plugin is installed at `~/.config/omarchy/plugins/lukedaduke.copyq/`; when it is absent the Clipboard section is hidden.

### Risks & Dependencies

| Risk | Mitigation |
|---|---|
| Card anchoring drifts when the bar moves edge or the center box grows | anchor from the widget's mapped screen rect on every geometry change; side bars put the card beside the bar |
| The shader ships without the variant the renderer needs | build `merge.frag.qsb` with GLSL and SPIR-V targets and test the compiled file exists and is newer than its source (U3) |
| Shader merge costs GPU on Asahi (Honeykrisp) | render only during split/merge transitions and while split; reduce-motion off-ramp |
| Digest sends private text to a third party | opt-in, off by default, redaction and scrubbing (KTD9), excluded apps, README states what is sent |
| Digest prompt injection from incoming messages | digest text renders as plain text only and carries no actions |

---

## Implementation Units

### U1. Bar widget and Island service

**Goal:** Island appears in the bar's center as a widget backed by a plugin service.
**Requirements:** R1, R3, R4, R5; KTD1, KTD2.
**Dependencies:** none.
**Files:**
- `plugins/io.github.duketopceo.island/manifest.json`
- `plugins/io.github.duketopceo.island/IslandService.qml` (new), `plugins/io.github.duketopceo.island/IslandBar.qml` (new)
- `plugins/io.github.duketopceo.island/Island.qml` (logic moved into the service, file removed), `plugins/io.github.duketopceo.island/Pill.qml`, `plugins/io.github.duketopceo.island/IslandWindow.qml` (pill drawing moved out)
- `tests/test_island_bar_widget.py` (new)
**Approach:**
1. Prove KTD2 first with a minimal widget showing the clock from the service; stop per the Goal Capsule if `serviceFor` returns nothing.
2. Move the pill into `IslandBar.qml`, sized to `bar.barSize`, centered (`fixedEdge: center`), accepting file drops as the 0.7.0 pill did.
3. Remove pill window creation; keep fullscreen and per-monitor logic keyed by the widget's screen.
4. Unplaced case per R5.
**Patterns to follow:** `plugins/io.github.duketopceo.numbat/` (service + bar-widget pairing), `/usr/share/omarchy/shell/plugins/agents/manifest.json` (`barWidget` manifest block).
**Test scenarios:**
- Manifest declares kinds `service` and `bar-widget` with both entry points existing on disk, and no `panel` kind.
- `IslandBar.qml` reads only through `serviceFor` (no direct source polling), checked statically.
- No file creates a pill window; `Pill.qml` is only instantiated from `IslandBar.qml`.
- On a cutout screen the widget draws a plain capsule (no ear geometry), per R3.
- Repo readiness, contract and lifecycle scripts accept the new manifest.
**Verification:** with the widget placed in `center`, the shell log shows no Island errors and `hyprctl layers` shows no pill surface (pending owner visual check).

### U2. Card, alerts and HUD drop from the bar

**Goal:** the card, alerts and HUD open attached under the bar pill and behave as one bar panel.
**Requirements:** R2, R4, R5; KTD3, KTD4.
**Dependencies:** U1.
**Files:**
- `plugins/io.github.duketopceo.island/IslandWindow.qml` renamed to `plugins/io.github.duketopceo.island/CardWindow.qml`
- `plugins/io.github.duketopceo.island/IslandBar.qml`, `plugins/io.github.duketopceo.island/IslandService.qml`, `plugins/io.github.duketopceo.island/Hover.js`
- `plugins/io.github.duketopceo.island/Geometry.js`
- `tests/test_island_card_anchor.py` (new), `tests/test_island_window_logic.py`, `tests/test_island_hover.py`
**Approach:**
1. `Geometry.js` gains a pure anchor function: widget screen rect + bar position + card size → card rect, flush with the bar edge, clamped to the screen.
2. Card open calls `bar.requestPopout(widget)` and releases on close; another bar panel opening closes Island.
3. Alerts, HUD and the permission card render in `CardWindow.qml` under the widget without `requestPopout` or focus; fullscreen keeps 0.7.0 visibility rules; bar hidden per A2.
4. Hover and outside-click per KTD4.
**Test scenarios:**
- Top bar: card x centers on the widget, y equals bar thickness (notch floor included).
- Bottom bar: card sits above the bar; left/right bars: beside it.
- Card wider than the space left of the widget: card clamps to the screen edge.
- Opening Island while the audio panel is open closes the audio panel (popout coordinator called).
- A charging alert arriving while the audio panel is open shows under the pill and leaves the audio panel open.
- Pointer moving from the pill to the card keeps the card open; a click on the pill while open does not count as an outside click.
- IPC `open home` opens the card on the focused screen's widget; with no widget registered, `open settings` opens centered under the bar (R5).
**Verification:** `qs ipc call island open home` shows the card under the pill; opening another bar panel closes it (pending owner check).

### U3. Split pill with liquid merge

**Goal:** two live activities show as two capsules that pull apart and rejoin as one body, replacing the bubble.
**Requirements:** R11, R12; KTD5.
**Dependencies:** U2.
**Files:**
- `plugins/io.github.duketopceo.island/Presentation.js`, `plugins/io.github.duketopceo.island/Motion.js`, `plugins/io.github.duketopceo.island/Zone.js`
- `plugins/io.github.duketopceo.island/SplitPill.qml` (new), `plugins/io.github.duketopceo.island/shaders/merge.frag` (new), `plugins/io.github.duketopceo.island/shaders/merge.frag.qsb` (new, compiled)
- `plugins/io.github.duketopceo.island/Bubble.qml` (removed)
- `tests/test_island_split.py` (new), tests referencing the bubble (updated or removed with it)
**Approach:**
1. Replace the bubble path per KTD5; remove `bubbleVisible` and the bubble geometry with their tests.
2. Build the shader with `qsb --qt6 --glsl "100es,120,150" -o shaders/merge.frag.qsb shaders/merge.frag` (Qt 6.12 qsb has no --spirv flag; SPIR-V is always included), record both hashes with `sha256sum merge.frag merge.frag.qsb > merge.frag.sha256` in `shaders/`, and commit the output.
3. Tap targets: media opens Music, a notification opens Inbox, agents opens Agents, any activity without a page opens Home where it is the hero; hover on either half behaves as pill hover.
**Test scenarios:**
- One activity → one capsule; two → two ordered by `Activity.js` priority; three → top two.
- Media plus timer: higher-priority activity in the main capsule with the clock; the other in the second capsule.
- Reduce-motion on: split uses the crossfade preset, no shader animation.
- Tapping the timer half opens Home with the timer as hero; tapping the media half opens Music.
- `merge.frag.qsb` exists and is newer than `merge.frag`.
- No remaining reference to `Bubble.qml` or `bubbleVisible`.
**Verification:** start a timer while music plays; the pill splits; stopping the timer merges it back (pending owner visual check).

### U4. One album-art wash on Home and the player

**Goal:** the Home media hero and player page share one art wash with readable text.
**Requirements:** R10; KTD6.
**Dependencies:** U2.
**Files:**
- `plugins/io.github.duketopceo.island/ArtWash.qml` (new), `plugins/io.github.duketopceo.island/CardWindow.qml`, `plugins/io.github.duketopceo.island/HomePage.qml`, `plugins/io.github.duketopceo.island/MediaBlock.qml`
- `plugins/io.github.duketopceo.island/Tint.js`
- `tests/test_island_tint.py`
**Test scenarios:**
- `washDim` with white text over a bright yellow art colour returns an alpha that brings contrast to ≥ 4.5:1.
- Dark art with white text returns 0.
- No art → no wash, theme surface unchanged.
- Only one wash element exists in the card (the inline gradient is gone), checked statically.
**Verification:** play a track with art; Home and the player show the wash with legible text (pending owner check).

### U5. Clipboard via CopyQ

**Goal:** Home shows recent clips from CopyQ and opens the owner's overlay.
**Requirements:** R8, R9; KTD7.
**Dependencies:** U4 (both edit `HomePage.qml`).
**Files:**
- `plugins/io.github.duketopceo.island/bin/island-clipboard` (new), `plugins/io.github.duketopceo.island/Clipboard.js` (new)
- `plugins/io.github.duketopceo.island/HomePage.qml`, `plugins/io.github.duketopceo.island/Home.js`, `plugins/io.github.duketopceo.island/Settings.js`, `plugins/io.github.duketopceo.island/SettingsGroups.js`
- `tests/test_island_clipboard.py` (new)
**Approach:** the Clipboard section is full-width below Home's tiles (not one of the three), present in busy and idle Home, three 28 px rows under a header that opens the overlay; hidden with no text clips; a copied row shows a brief "Copied"; opening the overlay closes the card.
**Test scenarios:**
- Three newest text rows from the helper become three one-line rows.
- A clip shaped like an `sk-or-` key never reaches the section (the helper moved it out).
- A row with `application/x-copyq-hidden` is dropped and the next text row fills its place.
- An image-only row is skipped and the next text row fills its slot.
- The CopyQ plugin or `copyq` missing → section hidden, helper returns `{"ok": false}` without errors.
- Clicking a row calls the activate helper with that row's index and fingerprint; a fingerprint mismatch copies nothing and the section refreshes.
**Verification:** copy two strings; the section lists them; the header opens the CopyQ overlay (pending owner check).

### U6. Glass on every screen

**Goal:** the existing Glass option makes the card translucent on every screen and blurs with the documented rule.
**Requirements:** R13, R14, R6; KTD8.
**Dependencies:** U5 (both edit settings files).
**Files:**
- `plugins/io.github.duketopceo.island/Edge.js`, `plugins/io.github.duketopceo.island/CardWindow.qml`
- `plugins/io.github.duketopceo.island/README.md` (blur rule rechecked against the card surface)
- `tests/test_island_edge.py`
**Test scenarios:**
- `surfaceAlpha(glass=true)` for the card body on a cutout screen is below 1; a surface fused to the cutout stays 1.
- `glass=false` unchanged from 0.7.0.
- No file under the plugin writes to `~/.config/hypr` (static scan).
**Verification:** with the README rule in the owner's Hyprland Lua config and Glass on, the card blurs on the laptop and external screens (pending owner check).

### U7. AI digests

**Goal:** an opt-in digest of inbox and calendar, capped in spend.
**Requirements:** R15, R16; KTD9.
**Dependencies:** U6 (both edit settings files).
**Files:**
- `plugins/io.github.duketopceo.island/bin/island-digest` (new), `plugins/io.github.duketopceo.island/Digest.js` (new)
- `plugins/io.github.duketopceo.island/DigestPage.qml` (new), `plugins/io.github.duketopceo.island/Pages.js`, `plugins/io.github.duketopceo.island/Settings.js`, `plugins/io.github.duketopceo.island/SettingsGroups.js`
- `plugins/io.github.duketopceo.island/DESIGN.md` (Page: digest section)
- `tests/test_island_digest.py` (new)
**Approach:** Digest is listed on More and promoted to a chip while an unread digest exists. States: never made (Make digest button), generating (button disabled), ready (with time made), nothing to summarise (no call), key unavailable, cap reached, failed (previous digest kept).
**Execution note:** test-first for the cap gate, scrubbing and schedule floor; never run a live paid call in tests (mock the HTTP layer).
**Test scenarios:**
- Digests off (default): no chip, helper never invoked.
- Spend today $0.02, cap $0.05, worst-case estimate $0.04: call refused; estimate $0.02: call allowed.
- Response without `usage.cost`: spend recorded at the full cap; the next call is refused.
- Date rolls over: spend resets.
- A body holding a 6-digit code and a reset URL reaches the request with `[code]` and `[link]`; a key-shaped string becomes `[secret]`.
- A notification from an excluded app is left out; 50 inbox items send only the newest 30.
- Key handling: argv and logs never contain the key (fake omaseal returning a sentinel string).
- Schedule `every_hours` below 1 is rejected.
- OpenRouter error or timeout: page shows failed, previous digest kept, no spend recorded.
**Verification:** with digests on and a key in omaseal, Make digest returns a summary and the spend file updates (pending owner check; costs real money, owner runs it).

### U8. SwiftUI pass and remaining icons

**Goal:** every surface uses grouped inset sections, the large-title hierarchy and Island stroke icons.
**Requirements:** R6, R7; KTD10.
**Dependencies:** U3, U4, U5, U6, U7.
**Files:**
- `plugins/io.github.duketopceo.island/Tokens.js`, `plugins/io.github.duketopceo.island/Txt.qml`, `plugins/io.github.duketopceo.island/Section.qml` (new)
- `plugins/io.github.duketopceo.island/Icons.js`, `plugins/io.github.duketopceo.island/Icon.qml`
- page files: `HomePage.qml`, `SettingsPage.qml`, `InboxPage.qml`, `ShelfPage.qml`, `DayflowPage.qml`, `MessagesPage.qml`, `ShotsPage.qml`, `DigestPage.qml`, `HeaderRow.qml`, quick-toggle chips
- `tests/test_island_icons.py`, `tests/test_island_atoms_static.py`
**Test scenarios:**
- Every glyph in `Glyphs.js` and every module's GLYPHS table resolves to a drawn icon (none fall back).
- Chips render icon and label as separate items (no glyph characters in chip label strings).
- `largeTitle` and `headline` roles exist and pages use `Section` for grouped rows (static).
**Verification:** screenshots of Home, Settings and Digest show grouped insets and stroke icons throughout (captured by the implementer; owner judges taste).

### U9. Version, docs and placement

**Goal:** ship 0.8.0 with docs that let the owner place and configure it.
**Requirements:** R5, R13, R16.
**Dependencies:** U1-U8.
**Files:**
- `plugins/io.github.duketopceo.island/manifest.json` (0.8.0), `plugins/io.github.duketopceo.island/README.md`, `plugins/io.github.duketopceo.island/DESIGN.md`
**Test expectation:** none -- docs and version; repo readiness gate covers the manifest.
**Verification:** README covers placement, the notched-screen behaviour (A1), the glass rule, digest privacy, excluded apps and the cap; readiness gate passes.

---

## Verification Contract

- Full gates: `bash /home/lukekimball/.claude/jobs/97bd8517/tmp/gates.sh <repo-dir>` — pytest, manifests, contract, lifecycle, shared, qml (`REQUIRE_QMLLINT=1`), readiness, ruff, each exit code checked separately.
- New pure logic (anchor, split, `washDim`, `Clipboard.js`, `Digest.js`, `surfaceAlpha`) covered by node-backed pytest like existing `test_island_*`; Python helpers tested with fakes for `copyq`, the CopyQ plugin helpers, omaseal and HTTP.
- Live checks on the owner's desktop are recorded as pending owner verification, never claimed: placement in center, card drop, alerts with another panel open, split, wash, CopyQ open and copy-back, blur rule, a real digest.

## Definition of Done

- All R-IDs traced to a unit; all units' test scenarios implemented and passing; gates green.
- No pill window remains; `CardWindow.qml` is Island's only layer surface; `Bubble.qml` and the inline art gradient are gone.
- No rival source text in the diff; no writes to Hyprland config; no secret in argv, logs or files.
- Dead-end experiment code (failed channel attempts, unused shader variants) removed from the diff.
