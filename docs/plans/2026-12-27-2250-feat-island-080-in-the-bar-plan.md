---
title: Island 0.8 in the Bar - Plan
type: feat
date: 2026-12-27
artifact_contract: ce-unified-plan/v1
product_contract_source: ce-plan-bootstrap
execution: code
---

# Island 0.8 in the Bar - Plan

---

## Goal Capsule

- **Objective:** Island reads as part of the Omarchy top bar on every connected screen. It never covers another widget, it is calmer to read, and it does the everyday jobs people like in similar projects.
- **Means:** A bar widget for the closed island, a Rust engine that runs sealed Blood modules for its calculations, and approved mockups before any QML (KTD1, KTD2, KTD6).
- **Authority:** Requirements win on behaviour. KTDs win on mechanism. After approval, the 0.8 section of `plugins/io.github.duketopceo.island/DESIGN.md` governs layout. The active Omarchy theme governs colour.
- **Execution profile:** Four PRs, stacked in the order below. PR1 changes nothing a user sees.
- **Stop conditions:** stop and ask the owner if:
  - the mockups are not approved
  - a change needs edits under `/usr/share/omarchy/` or to another plugin
  - a Blood module cannot match today's results (it becomes Rust instead, and the owner is told)
  - the notch trial fails and the owner dislikes Omarchy's own placement
- **Who finishes:** the executor builds and opens each PR. The owner runs live desktop checks, merges and publishes.

---

## Product Contract

### Summary

Island 0.8 moves the closed island into the top center of the Omarchy bar and fits it to each screen by itself. It rebuilds selected features from six reviewed projects in Island's own code. Calculations move to Blood, system work moves to Rust, and QML only draws.

### Problem Frame

Island 0.7.0 is a separate window on top of the bar. It can cover bar widgets and compete with them for the pointer. Its open card shows many boxes, chips and text sizes at once. The owner compared it with PixelPerch and three Omarchy islands and found them cleaner.

Its helpers are ten Python scripts, several of them polled. The camera watcher alone used about 1.8% of one core in a 10-second sample with the camera off (issue #104).

### Key Decisions

- **Rebuild, do not copy.** (session-settled: user-directed — chosen over pulling their code in: the owner wants the features native to Island.) Governs R12, R13.
- **Part of the bar, not an overlay.** (session-settled: user-directed — chosen over the separate top window: it covers the bar and causes issues.) Governs R1, R2, R3.
- **Detect screen and space automatically, external screens included.** (session-settled: user-directed — chosen over manual width settings.) Governs R4, R5, R6.
- **MacBook first, then other Omarchy PCs.** (session-settled: user-directed — chosen over building for both at once.) Governs R14.
- **Mockups before QML.** (session-settled: user-approved — chosen over designing in QML: cheaper to redirect on paper.) Governs R7.
- **0.7.0 ships first.** (session-settled: user-approved — chosen over starting 0.8 on known bugs.) Governs R15.

### Requirements

**In the bar**
- R1. While the card is closed, no Island surface sits outside the bar, except an alert, which drops from the pill and leaves by itself.
- R2. On a screen with no notch, the pill sits at the true center of the top bar.
- R3. On a notched screen, the pill surrounds the camera if the notch trial passes, and otherwise uses the bar's own center placement.

**Fit**
- R4. Each screen is laid out on its own from its size, scale, rotation, notch and bar position.
- R5. The pill shrinks from full to short to icon as room runs out, hides only when an icon does not fit, grows back without flicker, and never covers another widget.
- R6. Plugging in, unplugging, closing the lid and changing scale take effect without a restart.

**Look**
- R7. Every surface matches a mockup the owner approved.
- R8. The open card has one row of icon tabs, at most three text sizes per page, and groups by spacing before boxes.

**Features**
- R9. Typed reminders accept phrases such as "call mum 6pm" and repeats such as "every friday".
- R10. A todo list keeps tasks with optional due dates.
- R11. The remaining features work as listed in the feature table.
- R12. Every rebuilt feature names the project that inspired it in the README, and any code derived from one keeps its MIT notice and source commit.
- R13. RustShell, its namesakes and WinRust contribute ideas only. None of their code is read into Island.

**Platform and safety**
- R14. Every feature works on the notched MacBook before other PCs are called supported.
- R15. No 0.8 change reaches users before 0.7.0 is released.
- R16. A fault in any Blood module never crashes Island, corrupts its data or blocks its clock.
- R17. Permission approvals never pass through Blood.
- R18. Users need neither Blood nor Rust installed.

| Feature | Inspired by | PR |
|---|---|---|
| Bar widget on every monitor, keyboard entry | rblalock/omarchy-dynamic-island | PR2 |
| Icon tab row, second activity in its own bubble | ofa14-prog/omarchy-dynamic-island | PR2 |
| Typed reminders, todo list, player switching, shelf copy and move | Rover1218/PixelPerch | PR3 |
| Stopwatch, audio output picker | Arjun010011/omarchy-dynamic-island | PR3 |
| Per-app volume | Idea only, from Alttrest/RustShell | PR3 |
| Codex and OpenCode sessions | ofa14-prog/omarchy-dynamic-island | PR4 |
| Synced lyrics, off by default | Rover1218/PixelPerch | PR4 |

### Success Criteria

- With the card closed, clicking any bar widget near the pill reaches that widget.
- A notched panel, an external monitor, both together, a fractional scale and a crowded bar each show a pill that fits.
- Idle CPU with the engine running is lower than 0.7.0 on the same machine over 60 seconds.
- The owner approves the mockups before PR2 QML starts.

### Scope Boundaries

- No dock, app search, Alt+Tab, file manager, wallpaper or file conversion.
- No glass shader and no pointer-following highlight.
- **Considered, not built: a separate top window on notched screens.** It is the easier route technically, but it is the overlay the owner ruled out. Failure of both R3 placements would reopen it.
- **Considered, not built: Blood drawing the UI.** Omarchy loads plugins as QML.
- **Considered, not built: Blood linked directly into the Rust program.** KTD2 explains why.

#### Deferred to Follow-Up Work

- Proposing notch-aware center placement to Omarchy itself.

---

## Planning Contract

### Key Technical Decisions

- KTD1. **Three layers.** QML draws, Rust owns files, sockets, processes and permissions, and Blood calculates. (session-settled: user-directed — chosen over all-Rust: the owner wants Blood wherever it works, safely.) Instantiates R16, R17.
- KTD2. **Blood runs as sealed WebAssembly inside the Rust engine.** Blood's security policy says its ownership checker still accepts some unsafe programs. In a sandbox such a bug stops one call. Linked natively, it could corrupt the engine. One module also serves both processor types. Animation frames do not need it to be faster (KTD5).
- KTD3. **The sandbox is strict.**
  - The engine refuses a module that imports anything.
  - Each call has a fuel limit and the module has a memory limit.
  - After any trap the instance is thrown away and rebuilt.
  - Every returned number is checked for being finite and in range.
- KTD4. **Numbers only cross into Blood.** Its text handling caused ten mismatches in an earlier project. Rust parses text and turns ids into indexes.
- KTD5. **Per-frame springs stay in QML.** A round trip per frame would add delay. Blood returns a whole sampled curve at the start of a move, and `Motion.js` stays until PR2 shows the curve is as smooth.
- KTD6. **Today's JavaScript is the reference.** A Blood module replaces a JS one only after matching it on generated and hand-picked inputs. Repeat rules have no JS reference, so they are checked against Python's `dateutil`. Room, fit and todo order are new, so their rules are written out in the tests. The curve is compared with `Motion.js` frame by frame.
- KTD7. **The Blood compiler is pinned and its output is committed.** Blood is pre-alpha and breaks between releases. The workspace pins 0.0.25. `core.wasm` is committed with its checksum, and CI rebuilds from source and runs the same checks on the rebuilt module.
- KTD8. **The logic package has no powers.** It declares `caps: []` and no `ffi`, so the compiler refuses unsafe memory use in it. A thin second package holds the exports.
- KTD9. **The engine speaks one JSON object per line over stdin and stdout.** Quickshell's `Process` already supports this, and there is no socket to guard. The permission socket stays in QML, because its hook trusts only the system's own Quickshell process.
- KTD10. **On a notched bar, the widget keeps a small slot and draws its pill at the bar's middle.** Reading `plugins/bar/Bar.qml` found no clip at rest and full-surface input. Limits: 32 px of height, clipping during drag, and no supported way to read neighbour positions. A live trial decides (U5).

### High-Level Technical Design

```mermaid
flowchart TB
  QML["QML: bar pill and card"] -->|"JSON line request"| RUST["Rust engine"]
  RUST -->|"JSON line reply"| QML
  RUST -->|"numbers"| BLOOD["Blood module, sandboxed: layout, ranking, timers, repeats, curves"]
  BLOOD -->|"numbers"| RUST
  RUST --> SYS["Files, processes, agent sockets, permissions"]
```

```mermaid
stateDiagram-v2
  [*] --> Ready: module loaded, no imports
  Ready --> Ready: call succeeds and output is valid
  Ready --> Rebuild: trap, out of fuel, or invalid output
  Rebuild --> Ready: fresh instance, caller gets an error
  Rebuild --> Off: instance cannot be built
```

### Risks

| Risk | Mitigation |
|---|---|
| Blood changes and the source stops compiling | Pinned toolchain and committed module (KTD7) |
| A wrong answer rather than a crash | Parity checks (KTD6) and range checks (KTD3) |
| Notch drawing fails live | Omarchy's own placement (R3) |
| Neighbour positions need unsupported parent-walking | Fall back to a fixed conservative width when they cannot be read |

---

## Implementation Units

### PR1: Engine core and mockups
Waits on: nothing. Its base is the 0.7.0 branch.

### U1. Blood logic package
- **Goal:** Pure calculations in Blood: pill layout, screen fit, ranking, timer states, springs, repeats and todo order.
- **Requirements:** R4, R5, R9, R10, R16; KTD4, KTD8.
- **Dependencies:** none.
- **Files:** `engine/blood/workspace.blood`, `engine/blood/logic/`, `engine/blood/abi/`, `engine/blood/README.md`.
- **Approach:** Port `Geom.js`, `Presentation.js` `compact`, `Activity.js` `layout`, `Timer.js` and `Motion.js` as number functions. Add fit steps with a margin for growing back. Add repeats as days since 1970, following RFC 5545 (a monthly repeat on the 31st skips short months).
- **Test scenarios:**
  - Fit: room falling by 1 px at a time steps full, short, icon, hidden, once each.
  - Fit: room moving 1 px either side of a boundary does not change the step twice.
  - Fit: the chosen width never exceeds the room.
  - Ranking: a held activity keeps its slot while live.
  - Repeats: 31 January monthly gives 31 March next, and 29 February yearly gives the next leap year.
  - Wrong input lengths return an error code.
- **Verification:** `blood check`, `blood test` and `blood lint` pass.

### U2. Rust engine host
- **Goal:** A program that loads the Blood module safely and answers requests.
- **Requirements:** R16, R17, R18; KTD2, KTD3, KTD9.
- **Dependencies:** U1.
- **Files:** `engine/host/Cargo.toml`, `engine/host/src/`, `engine/host/core.wasm`, `engine/host/core.wasm.sha256`, `engine/build-core.sh`.
- **Test scenarios:**
  - A module with an import is refused.
  - An endless loop, an out-of-bounds read and a memory grab each return an error, and the next call works.
  - A module that returns NaN or an index out of range gives an error.
  - Bad JSON, an unknown method and an oversized line each give one error line and the engine keeps running.
  - End of input exits cleanly.
- **Verification:** `cargo test`, `cargo clippy` with warnings denied, `cargo fmt --check`.

### U3. Parity suite and CI
- **Goal:** Proof that the Blood core gives today's answers.
- **Requirements:** R16; KTD6, KTD7.
- **Dependencies:** U1, U2.
- **Files:** `tests/test_island_engine.py`, `.github/workflows/ci.yml`.
- **Approach:** A separate CI job on both processor types installs a pinned, checksummed Blood, checks the Rust host, and fails instead of skipping when a tool is missing.
- **Test scenarios:**
  - Thousands of generated and hand-picked cases per function match the JS modules exactly, or within 1e-9 for springs.
  - Repeats match `dateutil` across intervals, weekday sets, counts and end dates.
  - A deliberately wrong module fails the suite.
- **Verification:** The suite runs in CI on both processor types against the committed module, and once more against a module rebuilt from source.

### U4. Mockups for approval
- **Goal:** A 0.8 section in the design document covering every changed surface.
- **Requirements:** R1, R3, R5, R7, R8.
- **Dependencies:** none.
- **Files:** `plugins/io.github.duketopceo.island/DESIGN.md`.
- **Approach:** Pill in the bar with and without a notch, its shrink steps, the second bubble, and the card pages Home, Music, Agents, Reminders and Todo, Shelf, System. The 0.7.0 contract above it stays as it is. The alert, permission card, Inbox, Shots, Messages, Dayflow and Settings keep their 0.7.0 layouts in the new frame.
- **Test scenarios:** `tests/test_island_design_contract.py` still passes.
- **Verification:** The owner approves or redirects.

### PR2: Island in the bar
Waits on: PR1 (needed before start, because its layout comes from the engine), the owner's approval of U4, and the 0.7.0 release. It is separate because the owner must approve the mockups in PR1 before it can start.

### U5. Notch trial
- **Goal:** A clear yes or no on issue #101.
- **Requirements:** R3; KTD10.
- **Dependencies:** none.
- **Files:** `experiments/notch-trial/`, `docs/plans/` (result).
- **Test scenarios:** Hover, click and file drop on both sides of the camera, an open panel, hide, fullscreen, theme change, reload and widget drag. The owner runs it on the live bar.
- **Verification:** The result is written on issue #101.

### U6. Bar widget and per-screen fit
- **Goal:** The pill lives in the bar and the card opens from it.
- **Requirements:** R1 to R6, R14.
- **Dependencies:** U2, U5, U12.
- **Files:** `plugins/io.github.duketopceo.island/BarPill.qml`, `Island.qml`, `IslandWindow.qml`, `manifest.json`, `tests/test_island_qml_runtime.py`.
- **Approach:** No reviewed project measures free room or handles a notch, so both are new work. Long titles are capped by the fit result.
- **Approach notes:**
  - The clock is handled as in 0.7.0: the pill shows the time, and the desktop's owner hides the stock clock.
  - When neighbours cannot be measured, the pill stays at the icon step.
  - Settings stay in the plugin's own entry. If the widget is not placed in the bar, the 0.7.0 window pill stays, so an upgrade never loses Island.
  - The second activity's bubble and the key binding that opens the card are part of this unit.
- **Test scenarios:** An upgrade from a 0.7.0 `shell.json` keeps every setting and still shows a pill. Unplugging a screen, closing the lid and changing scale each re-lay the pill. The key binding opens the card on the focused screen and Escape closes it. Existing settings and IPC keep working. The engine missing or crashing still shows the time. Two screens get different layouts. The card asks the bar to close other popups.
- **Verification:** The Success Criteria screen list.

### U12. Ship the engine
- **Goal:** Users get a ready-built engine with the plugin.
- **Requirements:** R18.
- **Dependencies:** U2.
- **Files:** `.github/workflows/`, `plugins/io.github.duketopceo.island/bin/`, `scripts/check-release-readiness.py`.
- **Approach:** CI builds one static program per processor type, with the Blood module inside it. Both go in the plugin's folder with checksums, because installing a plugin only copies that folder. QML picks one by processor type.
- **Test scenarios:** The release check fails when a program is missing or does not match its source commit. The plugin starts on a machine with no Rust or Blood.
- **Verification:** A clean install on each processor type.

### U7. Restyled card
- **Goal:** The card matches the approved mockups.
- **Requirements:** R7, R8.
- **Dependencies:** U4, U6.
- **Files:** `plugins/io.github.duketopceo.island/Card.qml` and its pages.
- **Test scenarios:** Each page is checked for text sizes, contrast and reduced motion.
- **Verification:** Owner check on a notched and a plain screen.

### PR3: Everyday features
Waits on: PR2 (needed before start, because its pages use the new card). It is separate because PR2 must run on the owner's desktop first (R14).

### U8. Reminders and todo
- **Goal:** Typed reminders with repeats, and a todo list.
- **Requirements:** R9, R10, R12.
- **Dependencies:** U1, U7.
- **Files:** `engine/host/src/`, `plugins/io.github.duketopceo.island/RemindersPage.qml`, `tests/`.
- **Approach:** Rust reads the phrase, and Blood finds the dates. Entries are stored by Island, because `omarchy-reminder` has no repeats.
- **Approach notes:** PixelPerch's reminders never repeat, so repeat phrases are Island's own design. Three of its phrase rules are not kept: "in 24 hours" meaning tomorrow at 09:00, "friday 6pm" typed on a Friday morning meaning next week, and an impossible date stopping the whole search.
- **Test scenarios:**
  - Phrases with times, days, repeats and none of these.
  - "in 24 hours" is exactly 24 hours later, and "friday 6pm" typed on Friday morning is today.
  - "I may 5 times" is not read as 5 May.
  - A time already past is refused with a reason.
  - A reminder due while the machine slept fires once.
- **Verification:** Both survive a shell restart.

### U9. Sound, players, stopwatch and shelf
- **Goal:** Output picker, per-app volume, player switching, stopwatch, and shelf copy or move.
- **Requirements:** R11.
- **Dependencies:** U7.
- **Files:** `plugins/io.github.duketopceo.island/`, `tests/`.
- **Approach:** A picked player stays picked until another one starts playing, and otherwise the latest to start wins. The shelf copies by default. The output list scrolls.
- **Test scenarios:**
  - An output unplugged while listed, and more than six outputs.
  - Two players at once, with and without a pick.
  - A stopwatch across a restart and across a clock change.
  - A shelf item leaves the shelf only after a confirmed move, never after a copy.
  - A move onto an existing file never overwrites it.
- **Verification:** Owner check with real devices.

### PR4: Agents, lyrics and helper migration
Waits on: PR3 (merge order). It is separate because the permission path must run on the new engine only after that engine has been in daily use.

### U10. Python helpers to Rust
- **Goal:** No Python runs in normal use.
- **Requirements:** R16, R17, R18.
- **Dependencies:** U6.
- **Files:** `engine/host/src/`, `plugins/io.github.duketopceo.island/bin/`.
- **Approach:** The camera watcher goes first and permission prompts go last. Each helper's existing tests run against its replacement.
- **Test scenarios:** The cases in the existing helper tests run against each replacement's command line. The permission server stays in QML with its peer check, and only the hook's client side is ported.
- **Verification:** Idle CPU is measured before and after.

### U11. Codex and OpenCode sessions, lyrics
- **Goal:** More agents in the Agents page, and opt-in lyrics.
- **Requirements:** R11, R17.
- **Dependencies:** U10.
- **Files:** `engine/host/src/`, `plugins/io.github.duketopceo.island/`.
- **Approach:** Lyrics come from LRCLIB, which receives the artist, title, album and length. Browser players are left out, because their titles are often private. The permission card always shows the whole request, unlike ofa14-prog's, which cuts long commands. Check current Codex documentation for approval hooks before offering approvals there.
- **Test scenarios:**
  - An untrusted process cannot raise or answer a permission card.
  - A command longer than the card can be read in full before approving.
  - With lyrics off, nothing is sent. With lyrics on, a browser title is not sent.
- **Verification:** Owner check with real sessions.

---

## Verification Contract

| Gate | Command | Applies to |
|---|---|---|
| Blood | `blood check`, `blood test` and `blood lint` in `engine/blood` | U1 |
| Rust | `cargo test`, `cargo clippy --all-targets -- -D warnings`, `cargo fmt --check` in `engine/host` | U2, U8 to U11 |
| Parity | `python -m pytest tests/test_island_engine.py` | U1 to U3 |
| Repo | the full `.github/workflows/ci.yml` list | every PR |
| Live desktop | owner check, recorded as pending until done | U5 to U11 |

## Definition of Done

- Each PR's gates pass and its review findings are fixed or listed in the PR.
- No abandoned experiment code is left in the diff.
- Nothing is merged, installed on a desktop or published without the owner.
- PR1: the engine is not referenced by the plugin, so the installed Island is unchanged.

---

## Appendix

### Sources

- Issues #101 to #106 in this repository.
- `/usr/share/omarchy/shell/plugins/bar/Bar.qml` and `BarModel.js` (Omarchy 4.6.3): `centerBesideRight`, `CenterSections`, `requestPopout`.
- PixelPerch `8051a7f`: `src/calendar/repeat.rs`, `src/calendar/remind.rs`, `src/todo/mod.rs` (MIT, Copyright 2026 Rover1218).
- rblalock `051ef68`, ofa14-prog `aaad069`, Arjun010011 `86f06f9` (all MIT). rblalock's island clips to its own slot and has no notch handling.
- Blood 0.0.25: `docs/targets.md`, `.github/SECURITY.md`, `blood guide ffi`.
