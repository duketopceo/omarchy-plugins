---
title: Island UI/UX Redesign - Plan
type: feat
date: 2026-12-18
artifact_contract: ce-unified-plan/v1
product_contract_source: ce-plan-bootstrap
execution: code
---

# Island UI/UX Redesign - Plan

---

## Goal Capsule

- **Objective:** When the owner glances at or opens Island, the thing that most needs them is shown first. The island also reads as one object that grows, settles and shrinks smoothly. This holds in any Omarchy theme, with no empty tiles and no content that is clipped or snaps mid-motion.
- **Means:**
  - An ASCII mockup contract approved before any QML changes (KTD1).
  - A pure-JS token and motion layer (KTD2, KTD3).
  - One morphing body shape (KTD4, KTD5).
  - A live-first Home built by a pure ranking module (KTD6).
  - A restyle of every page onto one grid.
- **Authority:** Product Contract requirements win on behavior. KTDs win on mechanism. Once approved, `plugins/io.github.duketopceo.island/DESIGN.md` governs layout and sizing. The active Omarchy theme governs all colour. Units override none of these.
- **Stop conditions:** stop and ask the owner if any of these happens:
  - The mockups in U1 are not approved.
  - A change would need edits under `/usr/share/omarchy/`, to another plugin, or to the bar.
  - An existing logic test's expected output would have to change. New tests are fine, and so is adding the two new keys to the defaults dict in `tests/test_island_settings.py` (R21).
  - The shape renderer fails on the real shell on a cutout screen (the KTD4 fallback covers capsule screens only).
- **Execution profile:**
  - U1 runs first and is a gate.
  - Then U2, then U3 and U4.
  - After U4, U5, U6 and U7 run in parallel, at most 4 agents at once.
  - U8 runs last.
- **Who finishes:** `ce-work` implements and verifies locally. The owner runs the live desktop checks and merges. Live checks are recorded as pending owner verification, never claimed done.

---

## Product Contract

### Summary

Redesign how Island looks and moves, without changing what it does.
- **Contract:** one ASCII mockup document covers every surface. The owner approves it first.
- **Body:** a single body morphs between pill, alert and card using real springs. On cutout screens it fuses with the top edge; elsewhere it floats as a capsule.
- **Home:** leads with what needs you right now instead of fixed tiles that are often empty.
- **Pages:** every page moves onto one type scale, one tile grid, one icon table and Omarchy's state tokens.
- **Settings:** becomes grouped sections that can grow.
- **Opt-ins:** a thin edge light and optional background blur round it out.

### Problem Frame

Island 0.6.0 works but does not look like one designed object.
- **Body:** the pill and the card are a small-radius rectangle that crossfades between two separate layers, on mismatched timers, so card content is clipped while the body grows.
- **Pages:** they switch with no transition, and each one invents its own tile heights.
- **Text:** secondary text is 11px at 65% opacity, which is hard to read on dark themes.
- **Settings:** 22 toggles crammed into a 6-column grid that cannot grow.
- **Icons:** they come from three sources.

The owner's live screenshot (2026-12-18) showed the clearest failure. On Home, two of the three large tiles read "Nothing playing" and "Nothing in the next 24 h". Meanwhile "3 agents need you" sat in a small row and "8 unread" was only a header label. The owner called it out directly: nothing is happening in the Home tab.

### Key Decisions

- **Mockups before code.** The ASCII mockup set is the design contract. The owner approves it before any QML changes. (session-settled: user-approved — chosen over designing directly in QML: cheaper to redirect on paper.) Governs R1.
- **Shape follows the screen.** Ears fused to the top edge on screens with a matched camera cutout. A detached capsule on every other screen. (session-settled: user-approved — chosen over one shape everywhere: the notch look only makes sense where there is a notch.) Governs R3.
- **Home is live-first.** Home ranks what is live instead of showing fixed tiles, and empty sources collapse. (session-settled: user-directed — chosen over keeping three fixed tiles: the owner reported that Home shows nothing useful.) Governs R9, R10, R11.
- **Keep Nerd Font glyphs, unify them.** (session-settled: user-approved — chosen over Material Symbols Rounded, a new font install, and a hand-drawn stroke SVG set, the most work.) Governs R14.
- **Settings scroll in grouped sections.** (session-settled: user-approved — chosen over sub-pages: one place to look, no extra navigation.) Governs R17.
- **Blur is opt-in through a rule the owner adds.** (session-settled: user-approved — chosen over Island changing Hyprland settings at runtime: global side effects.) Governs R19.
- **Edge light included, can be turned off.** (session-settled: user-approved — chosen over leaving it out: it shows state without adding UI.) Governs R20.

### Requirements

**Design contract**
- R1. Every surface has an ASCII mockup in one design document, and the owner approves it before any QML changes. Surfaces include compact, two-slot, media pill, alert, every card page, the permission card, Settings, and every page's empty state. The shipped UI matches the approved mockups.

**Shape and motion**
- R2. Compact, alert and card are one body that changes size and shape. The pill and the card never visibly crossfade as two separate objects.
- R3. On a screen with a matched camera cutout, the body fuses with the top edge: concave ears, and no rim along the top. On every other screen it is a detached capsule with four rounded corners.
- R4. The outer corner radius grows with the body's height. Inner surfaces (plates, chips, buttons) are concentric with even margins.
- R5. Motion follows four rules:
  - opening has a small visible bounce
  - resizing while open, such as a page change, has none
  - closing is faster than opening
  - content leaves before the body shrinks
- R6. Content appears only once the body is near-settled, so it is never drawn clipped by a body still in motion. During a page change, the outgoing and incoming pages follow the shrink and grow sequence in KTD5, so no frame shows clipped text.
- R7. A page switch animates together with its height change; nothing snaps.
- R8. With reduce-motion on, every spring and looping animation becomes a short fade or nothing. This includes the equalizer, the agents pulse and the edge light. The equalizer and the agents pulse already stop at duration scale 0 (`Style.duration(...) > 0` gates); only the new springs and the edge light need work.

**Home**
- R9. Home leads with a hero: the single most important live item, in the same priority order the pill uses. With nothing live, Home shows a calm summary of time, next event and status instead of empty tiles.
- R10. Home never shows a tile whose only content is an empty-state message.
- R11. Unread notifications and agents that need you appear on Home as items you can act on, not only as header labels.

**Type, icons and consistency**
- R12. Text on card pages is at least Omarchy's `body` size. Secondary text uses the theme's muted colour at full opacity. Text under 12px appears only in the compact pill.
- R13. Every page shares one type scale of at least five roles (display, title, body, label, caption) and one tile-height grid.
- R14. Every icon comes from one glyph table. There are no bare Unicode arrows and no text used as an icon.
- R15. Hover feedback is instant, press scales to 0.96, and every hover, pressed and selected fill uses Omarchy's state tokens.
- R16. Buttons, chips, tags and plates share one rounded shape family. No square outlined buttons.

**Settings**
- R17. Settings groups its toggles into labelled sections. New settings add rows instead of shrinking the existing controls.

**Theme, opt-ins and safety**
- R18. All colour comes from Omarchy's `Color` tokens, and switching theme restyles Island without a restart. The two pure-black notch surfaces listed in Implementation Constraints stay the single exception.
- R19. Background blur is off by default. It works only through a Hyprland layer rule that the owner adds, documented in the README. Island never writes Hyprland config.
- R20. A 2px edge light along the body's bottom edge shows the top activity's state:
  - it breathes while agents work
  - it fills for progress
  - it sweeps once when an alert arrives
  It follows reduce-motion and has its own off switch.
- R21. Behavior is unchanged: sources, pages, IPC, the permission flow, the priority order and existing settings keys all keep working, and every existing logic test passes unmodified. The one exception: the hard-coded defaults dict in `tests/test_island_settings.py` gains the two new keys (`edgeLight`, `glass`); every other assertion stays as it is.
- R22. When nothing is live, Island runs no continuous animation or repaint.

### Success Criteria

- On the owner's machine, Home with three agents needing input and eight unread notifications leads with those items, and shows no "Nothing playing" or "Nothing in the next 24 h" tile.
- Opening, switching pages and closing are recorded on video, then checked frame by frame at 120 Hz on `eDP-1`. No frame shows clipped text, and no page swaps without motion.
- The owner switches the Omarchy theme twice while Island is open. Every surface follows each switch.
- The owner approves the mockup document before U2 starts.

### Scope Boundaries

- No new data sources or pages. The only new visible items are the opt-in edge light (R20) and background blur (R19). No change to what any page shows, apart from Home's composition (R9 to R11).
- No change to the permission protocol, the hook, the socket or the trust checks.
- No change to the logic modules' behavior. Visual QML and new pure modules carry the work.
- No edits under `/usr/share/omarchy/`, to other plugins, or to the bar.
- **Considered, not built: pointer-reactive wobble, glass jelly or a specular highlight that follows the cursor.** These distract during work and cost a full-frame shader. Owner demand for a "playful" mode would change this call.
- **Considered, not built: Island turning blur on itself by probing or editing Hyprland.** This has global side effects and is fragile, and R19 covers the need. A Hyprland API that scopes blur to a single surface without a config rule would change this call.
- **Considered, not built: a light/dark variant table of Island's own.** Omarchy themes already supply light and dark, and R18 follows them. A theme that renders Island illegibly would change this call.

#### Deferred to Follow-Up Work

- Material Symbols or a hand-drawn stroke icon set, if the unified Nerd Font table still looks inconsistent after U6.
- Album-art colour wash behind the Music page, beyond the tint Island already applies.

### Sources

- Audit of today's UI, with surfaces, motion timings, tokens and seams: research dossier `current-island.md` (session scratch). Key cites:
  - `IslandWindow.qml`: body, about lines 333-495
  - `Card.qml`: page instances, lines 155-228
  - `HomePage.qml`: three fixed tiles, lines 88-335
  - `SettingsPage.qml`: inline toggle list, lines 27-48
- WWDC23 session 10194, "Design dynamic Live Activities": compact snug to the sensor, expanded consistent with compact, concentric shapes with even margins, elastic grow and bloom.
- Apple Spring documentation and WWDC23 session 10158: a spring of (duration, bounce) maps to mass 1, stiffness (2π/duration)², and damping 4π(1-bounce)/duration. Apple's guidance is bounce 0.15 for small, 0.3 for noticeable, and above 0.4 looks exaggerated.
- Qt 6.12 is installed (`qt6-declarative 6.12.1`). `ShapePath` with `CurveRenderer` (Qt 6.7+), `FrameAnimation` (6.4+) and per-corner `Rectangle` radii (6.7+) are all available. Omarchy's own `Ui/BorderOverlay.qml` already uses `CurveRenderer` and `FrameAnimation`.
- Rival notch projects, used as idea references only (clean-room):
  - settle-then-reveal content
  - ears with a rim along the sides and bottom only
  - named spring presets plus reduce-motion
  - close faster than open
  - a 2px edge light
  - one shared motion curve
  - pointer jelly and runtime Hyprland edits, both recorded as anti-patterns

---

## Planning Contract

### Key Technical Decisions

- KTD1. **The design contract is a plugin document with a coverage test.**
  - `DESIGN.md` holds the ASCII mockups, the spacing grid, the type scale table and the motion table.
  - A pytest checks that every page id in `Pages.js` and every named surface has a section, so a page added later cannot skip the contract.
- KTD2. **Tokens live in a new pure ES5 module, `Tokens.js`; colours never do.**
  - It holds radii rules, the tile grid, type roles mapped to Omarchy `Style.font` keys, the edge-light size and layout constants.
  - This follows the repo's three-layer pattern and is testable in node.
  - A QML singleton was rejected: the plugin loader's support for singletons is unproven here, and JS keeps the numbers under test.
  - Colours stay with `Commons.Color`, which keeps R18 true by construction.
- KTD3. **Springs are integrated in JS, not tuned by eye.**
  - `Motion.js` advances a physical spring each frame, with stiffness and damping derived from the SwiftUI formula.
  - Presets:

    | Preset | Duration | Bounce |
    |---|---|---|
    | open | 0.5 s | 0.15 |
    | resize | 0.4 s | 0 |
    | close | 0.32 s | 0 |
    | snap | 0.2 s | 0 |

  - A `FrameAnimation` in QML drives it only while a target differs from its value.
  - Qt's `SpringAnimation` was rejected. It has no published physical mapping, so "settled" (R6) could not be known exactly, and the overshoot could not be tested.
  - Reduce-motion swaps each preset for a 120 ms ease, or an instant set when Omarchy's `Style.duration()` returns 0.
- KTD4. **One continuous-corner shape built by a pure path builder.**
  - `Shape.js` returns path segments for a given width, height, radius, ear size and cutout flag:
    - corners are cubic curves with about 0.6 smoothing, so they read as squircles
    - ears clamp when the body is tiny
    - the rim is drawn on the sides and bottom only
  - QML renders the segments in one `ShapePath` with `CurveRenderer`. The path rebuilds only when the geometry changes.
  - Fallback, capsule screens only: if `CurveRenderer` misrenders on the real shell, use a `Rectangle` with per-corner radii. A capsule has no ears, so R3 still holds. On a cutout screen a renderer failure is a stop condition: the owner decides, because a body without ears breaks R3.
- KTD5. **Single body with content slots and a settle gate.**
  - `IslandWindow.qml` keeps one body.
  - Pill, alert and card content are slots inside it.
  - Target geometry comes from the presentation state.
  - Content reveal: content fades in over 120 ms once the body is within 1 px of its target and slower than 20 px/s (`Motion.nearSettled`). From open intent to readable content takes at most 450 ms; the U3 frame-by-frame check measures it.
  - Interrupts: every spring retargets from its current value and velocity, never from rest. Re-hover during Leaving or Closing reverses to Opening. Close intent during Opening goes straight to Leaving. An alert that arrives while the card is open, and a click on an alert, keep today's behavior (R21). The state diagram and the `DESIGN.md` motion table show these edges.
  - Close is a two-step sequence: content fades out over 90 ms, then the body runs the close spring.
  - A page change: when the new page is shorter, the old page fades out (snap preset) before the body runs the resize spring; when it is taller, the body grows first and the new page fades in at near-settle. Both pages keep a fixed layout height (the larger of the two) during the change, so nothing reflows per frame and no frame shows clipped text.
  - The window size stays fixed at the card size plus a window margin. `Tokens.js` derives that margin as the largest ear size plus the open preset's overshoot plus the rim width. `Zone.js` `CARD_SLOP` stays unchanged as the input-mask slop.
- KTD6. **Home composition is a pure function, `Home.js`.**
  - It takes the activity layout, unread count, agent counts, agenda, media and glance rows.
  - It returns a hero, up to three tiles, compact rows and quick actions. Each item carries an action: the page it opens (agents → Agents, unread → Inbox, media → Music, agenda → Dayflow when enabled, otherwise none). Home never approves or dismisses anything inline; the permission flow is unchanged (R21).
  - The hero is the top of `Activity.layout(list, [], false, now)`: plain priority order, without the card's held slots, so a newly live higher-priority item (agent attention at 70 over media at 50) takes the hero. A hero change crossfades under the snap preset.
  - Items that need the owner (agent attention, a pending permission) that are not the hero always take the first tile.
  - Empty sources are never returned as tiles.
- KTD7. **`Glyphs.js` becomes the only glyph table.**
  - The codepoints now held in `Dnd.js`, `Shelf.js`, `Notifs.js` and `More.js` move into it.
  - Those modules read them from `Glyphs.js` with values unchanged, so their tests still pass (R21).
- KTD8. **Settings groups are data in a new `SettingsGroups.js`.**
  - Sections: Activities, Agents, Pages, Appearance.
  - A test checks that every toggle key appears exactly once.
  - `SettingsPage.qml` renders the sections in a `Flickable` inside the card height.
- KTD9. **Background blur is a translucency setting plus a documented rule.** The settings key is `glass`; the prose calls it background blur.
  - The `glass` setting, default off, lowers the capsule surface's alpha to 0.78 so a compositor blur can show through. That floor keeps body text readable over a bright wallpaper.
  - It is ignored on cutout screens: the pure-black notch body stays opaque so it still fuses with the camera cutout.
  - Its Settings row carries helper text saying it needs the layer rule from the README.
  - The README documents the Lua rule against the existing `omarchy-island` namespace.
  - Island never reads or writes Hyprland config.
- KTD10. **Edge-light state is a pure mapping, `Edge.js`.**
  - Inputs: the top activity, the working-agent count and the previously seen alert id. Output: a mode (off, breathe, fill or sweep), a progress value and the alert id to remember.
  - The `edgeLight` setting (added in U7) defaults on.
- KTD11. **Ship as Island 0.7.0, stacked on 0.6.0 (PR #95), or on main once #95 merges.** This bumps the manifest and catalog version, and updates the README and review scorecard.

### High-Level Technical Design

Module layering. The new pure modules feed visual QML. Existing logic and sources do not change.

```mermaid
flowchart TB
  subgraph Pure["Pure ES5 (node-tested)"]
    Tokens[Tokens.js]
    Motion[Motion.js]
    ShapeJS[Shape.js]
    Home[Home.js]
    Edge[Edge.js]
    Groups[SettingsGroups.js]
    Glyphs[Glyphs.js]
    Activity[Activity.js existing]
  end
  subgraph Theme["Omarchy Commons (read-only)"]
    Style[Style tokens]
    Color[Color tokens]
  end
  subgraph QML["Visual QML"]
    Win[IslandWindow body + slots]
    Atoms[Plate / HoverButton / Tag / Txt / chips]
    Pages[HomePage and other pages]
    Settings[SettingsPage]
  end
  Tokens --> Win
  Motion --> Win
  ShapeJS --> Win
  Edge --> Win
  Activity --> Home
  Home --> Pages
  Groups --> Settings
  Glyphs --> Atoms
  Tokens --> Atoms
  Style --> Atoms
  Color --> Atoms
  Atoms --> Pages
  Atoms --> Settings
```

Body states. Each transition names its spring preset. Content becomes visible only near settle; interrupts retarget from the current velocity.

```mermaid
stateDiagram-v2
  [*] --> Compact
  Compact --> Opening: hover intent / summon (open preset)
  Opening --> Card: Motion.nearSettled -> content fades in 120 ms
  Opening --> Leaving: close intent (retarget from current velocity)
  Card --> Resizing: page change (shrink: old page out first; grow: body first)
  Resizing --> Card: settled
  Card --> Leaving: close intent
  Leaving --> Closing: content out 90 ms
  Closing --> Compact: close preset settled
  Leaving --> Opening: re-hover (reverse)
  Closing --> Opening: re-hover (reverse from current velocity)
  Compact --> Alert: alert arrives (open preset)
  Alert --> Compact: alert timeout (close preset)
```

Close sequence. Content leaves before the body shrinks (R5).

```mermaid
sequenceDiagram
  participant Hover as Hover/Intent
  participant Body as Body (Motion)
  participant Content as Card content
  Hover->>Content: close
  Content->>Content: fade out 90 ms
  Content->>Body: done
  Body->>Body: close spring to compact target
  Body->>Hover: settled (pill content fades in)
```

### Assumptions

- The Quickshell plugin loader can import new `.js` modules from the plugin directory the same way existing modules are imported. Today's 40+ modules support this.
- `FrameAnimation` runs only while it is enabled, so stopping it at rest satisfies R22.
- A Hyprland compositor blur behind a translucent layer surface works with the `omarchy-island` namespace. This is unverified on this machine, and is checked live in U8.

### Decisions taken in document review (2026-12-18)

The owner delegated these calls ("decide", then "lfg"). Each can be redirected at the U1 mockup review.

- Home hero uses plain priority order, not the card's held slots; items that need the owner take the first tile otherwise (KTD6).
- Home items open a page; nothing is approved or dismissed inline (KTD6).
- Content reveals at near-settle with a 120 ms fade, at most 450 ms from intent (KTD5).
- Interrupted springs retarget from current velocity; re-hover reverses a close (KTD5).
- Background blur applies to the capsule only, with a 0.78 alpha floor; cutout screens stay opaque (KTD9).
- A renderer failure on a cutout screen stops for the owner instead of shipping a body without ears (KTD4).
- Settings: fade-edge overflow cue, scroll resets on reopen (U7).
- A 4.5:1 contrast floor for muted text, checked against installed Omarchy themes (U1, U2).
- The alert two-line wrap was dropped as unrequested (U4).

### Risks & Dependencies

| Risk or dependency | Decision |
|---|---|
| `CurveRenderer` misrenders or flickers on the real shell | U3 proves a static frame first. KTD4 falls back to a per-corner `Rectangle` without ears. |
| A per-frame spring costs CPU at rest | `FrameAnimation` runs only while unsettled (KTD3). R22 is checked live in U8. |
| Ears or open overshoot poke outside the fixed window and get cut | `Tokens.js` derives the window margin from ear size plus overshoot plus rim. A U2 test pins it. |
| PR #95 (0.6.0) and PR #93 (0.5.0) are not merged yet | This work branches from #95's head and rebases onto main after both merge (KTD11). |
| Home's new composition surprises the owner | The U1 mockups show Home busy, playing and idle before any code. Home's hero reuses the pill's priority order (KTD6). |
| Blur behind a translucent layer is unverified here | Glass is off by default (KTD9) and checked live in U8. Without the rule, glass only lowers alpha. |

### Implementation Constraints

- Clean-room: rival projects are idea references only. No code copied.
- Hyprland config is Lua. Any documented rule uses `hl.layer_rule`.
- The two pure-black notch surfaces (`IslandWindow.qml`, `Bubble.qml`) stay the single exception to theme colour (R18).
- Every unit runs the full Verification Contract before it is called done.

---

## Implementation Units

### U1. Design contract: ASCII mockups and coverage test

- **Goal:** Produce the approved visual contract before any QML changes.
- **Requirements:** R1; informs R2 to R20.
- **Dependencies:** none.
- **Files:**
  - `plugins/io.github.duketopceo.island/DESIGN.md` (new)
  - `tests/test_island_design_contract.py` (new)
- **Approach:**
  1. Draw ASCII mockups at true proportions for:
     - compact (cutout and capsule screens), two-slot, media pill, alert
     - every page in `Pages.js` `PAGE_IDS`, the permission card, and Settings
     - Home in three states: busy (agents and unread present), media playing, and nothing live, with each item's tap action annotated
     - each page's empty state and its source-unavailable state
     - the edge light in each mode (breathe, fill, sweep), with its colour token, shown in compact only and drawn inside the rim
     - Settings with its card height, a fade-edge overflow cue, wheel and drag scrolling, and scroll reset on reopen
     - the interrupt edges of the body state machine
  2. Add the spacing grid, the type-scale table (role → Omarchy font key → px), the tile-height grid, the radius rule, the motion table (preset → duration → bounce, plus the 120 ms reveal) and a contrast floor: 4.5:1 for body and caption roles against the body surface, and a 24 px minimum hit target.
  3. Mark the screenshot's empty-tile Home as the "before" state.
  4. The owner approves the document. Record the approval as a dated line in the document.
- **Execution note:** Stop after this unit and wait for owner approval (Goal Capsule stop condition).
- **Test scenarios:**
  - Every id in `Pages.js` `PAGE_IDS` has a heading in `DESIGN.md`. A fake missing id makes the test fail.
  - The named surfaces each have a heading: compact, two-slot, media pill, alert, permission card, Home busy, Home idle, Settings.
  - The motion table names the four presets: open, resize, close and snap.
  - Every `PAGE_IDS` heading has an empty-state subsection.
- **Verification:** the coverage test passes, and the owner has approved the document.

### U2. Token and motion layer

- **Goal:** One tested source for sizes, type roles and spring physics.
- **Requirements:** R4, R5, R8, R13, R22.
- **Dependencies:** U1.
- **Files:**
  - `plugins/io.github.duketopceo.island/Tokens.js` (new)
  - `plugins/io.github.duketopceo.island/Motion.js` (new)
  - `tests/test_island_tokens.py` (new)
  - `tests/test_island_motion.py` (new)
- **Approach:**
  1. On card pages the label and caption roles map to Omarchy's `body` size and differ by weight and colour, because R12 forbids smaller text there; the pill keeps the smaller keys. `Tokens.js` holds the values from `DESIGN.md`: the radius-for-height rule, inner radius = outer − margin, the tile grid, type roles naming Omarchy `Style.font` keys, the edge-light size and layout constants. The window margin is ear size plus open overshoot plus rim (KTD5).
  2. `Motion.js` provides preset definitions per KTD3, a step function taking a state, elapsed time and preset, a settled test, and a reduce-motion variant.
- **Patterns to follow:** `Geom.js` and `Presentation.js` for ES5 module shape and `module.exports`. `tests/test_island_redesign.py` for the node `js()` helper.
- **Test scenarios:**
  - The open preset (0.5 s, bounce 0.15) overshoots a 100 px move by 0.3 to 1 px, and settles within 0.6 s at a 1/120 s step.
  - The resize preset never overshoots: every step stays at or below the target.
  - The close preset settles sooner than the open preset over the same distance.
  - Settled is reported only when both the distance and the velocity are under epsilon (0.25 px).
  - The reduce-motion variant reaches the target in at most 120 ms, or immediately when the duration scale is 0.
  - The radius for compact height 28 equals half the height. The card radius is larger than the compact radius. Inner radius is never below 0.
  - Every type role maps to a key that exists in Omarchy's `Style.font`, read from the installed `Style.qml` (skipped if absent).
  - The window margin is at least the largest ear size plus the open preset's overshoot plus the rim width.
  - For each Omarchy theme under `/usr/share/omarchy/themes/` (read only), muted text against the body surface meets the 4.5:1 floor. The test skips when no themes are installed.
- **Verification:** the new tests pass and the existing suite is unchanged.

### U3. One morphing body

- **Goal:** Compact, alert and card become one shape that springs, settles, then reveals content.
- **Requirements:** R2, R3, R4, R5, R6, R7, R8, R22.
- **Dependencies:** U2.
- **Files:**
  - `plugins/io.github.duketopceo.island/Shape.js` (new)
  - `plugins/io.github.duketopceo.island/IslandWindow.qml`
  - `plugins/io.github.duketopceo.island/Pill.qml`
  - `plugins/io.github.duketopceo.island/Card.qml` (page crossfade)
  - `plugins/io.github.duketopceo.island/Bubble.qml`
  - `tests/test_island_shape.py` (new)
  - `tests/test_island_body_static.py` (new)
- **Approach:**
  1. `Shape.js` builds path segments per KTD4: cutout flag → ears plus a sides-and-bottom rim, otherwise a four-corner capsule, with the ear clamp at tiny sizes.
  2. `IslandWindow.qml` replaces the clipped rectangle and its `Behavior` animations with one `ShapePath` body. Width, height and radius are driven by `Motion.js` through one `FrameAnimation`, which runs only while unsettled.
  3. Content slots get their opacity from the settle gate. The close sequence follows the KTD5 sequence diagram.
  4. `Card.qml` keeps every page instance. A page change crossfades the outgoing and incoming page under the resize preset, instead of toggling `visible`.
  5. Two-slot bubbles use the same shape builder at circle size.
- **Execution note:** Prove the shape on the real shell early: a static frame of the cutout and capsule shapes before wiring motion. Fall back per KTD4 if `CurveRenderer` misrenders.
- **Patterns to follow:**
  - Omarchy `Ui/BorderOverlay.qml` as precedent for `CurveRenderer` and `FrameAnimation` use, read only.
  - The existing `Zone.js` window and mask split, which stays as it is.
- **Test scenarios:**
  - With a cutout, the path has concave ears at both top corners and no top rim segment.
  - Without a cutout, the path is a closed capsule with four corners and no ears.
  - At width 0 or height 0 the ears clamp to valid sizes and the path stays well formed (no NaN coordinates).
  - The corner radius never exceeds half of the smaller side.
  - Static check: `IslandWindow.qml` has no `NumberAnimation` or `Behavior` on body width, height or radius (all go through Motion).
  - Static check: `Card.qml` contains no `visible:` bound to the current-page equality used for switching.
  - Static check: the `FrameAnimation` has `running` bound to the unsettled state.
  - Existing `test_island_window_logic.py` zone and window tests pass unchanged.
- **Verification:**
  - All tests pass, and QML parses with `qmllint`.
  - Pending owner verification: on `eDP-1`, opening shows a small bounce, page switches glide, closing lets content leave first, no text is ever clipped, and the capsule appears on the external monitor.

### U4. Atoms: shape family, state fills and type roles

- **Goal:** Every reusable control shares one rounded shape family, Omarchy state fills and the type scale.
- **Requirements:** R12, R13, R15, R16, R18.
- **Dependencies:** U2.
- **Files:**
  - `plugins/io.github.duketopceo.island/Plate.qml`
  - `plugins/io.github.duketopceo.island/HoverButton.qml`
  - `plugins/io.github.duketopceo.island/Tag.qml`
  - `plugins/io.github.duketopceo.island/Txt.qml`
  - `plugins/io.github.duketopceo.island/Face.qml`
  - `plugins/io.github.duketopceo.island/ActivityButton.qml`
  - `plugins/io.github.duketopceo.island/ActivityRow.qml`
  - `plugins/io.github.duketopceo.island/HintBubble.qml`
  - `plugins/io.github.duketopceo.island/AlertView.qml`
  - `plugins/io.github.duketopceo.island/EmptyNote.qml`
  - `plugins/io.github.duketopceo.island/HeaderRow.qml`
  - `plugins/io.github.duketopceo.island/CountBadge.qml`
  - `tests/test_island_atoms_static.py` (new)
- **Approach:**
  1. `Txt.qml` gains the five roles from `Tokens.js`. Caption is muted at full opacity, never 0.65.
  2. Fills apply Omarchy's state alphas (`Style.normalFillAlpha`, `hoverFillAlpha`, `selectedFillAlpha`) to the theme ink instead of numeric `Qt.alpha` literals. `ActivityButton` becomes a rounded filled pill matching the chip shape, replacing today's square outlined boxes.
  3. Hover stays instant and press scales to 0.96.
  4. `HintBubble` fades in with the snap preset.
- **Patterns to follow:** `HoverButton.qml`'s existing press scale. Omarchy `Style.normalFillAlpha`, `hoverFillAlpha` and `selectedFillAlpha`, which follow the theme's style overrides.
- **Test scenarios:**
  - Static check: the listed atom files contain no `Qt.alpha(` with a numeric literal alpha, and no literal `radius:` number.
  - Static check: no atom sets `opacity: 0.65` or `0.45` on text.
  - Static check: `ActivityButton.qml` uses the chip radius token, with no `border.width` outline-only style.
  - Static check: `HoverButton.qml` keeps the 0.96 press scale and has no `Behavior` on its hover fill (hover stays instant).
- **Verification:**
  - Static tests pass and QML parses.
  - Pending owner verification: buttons, chips and plates read as one family in two different Omarchy themes.

### U5. Live-first Home

- **Goal:** Home leads with what needs the owner and never shows empty tiles.
- **Requirements:** R9, R10, R11, R13.
- **Dependencies:** U4.
- **Files:**
  - `plugins/io.github.duketopceo.island/Home.js` (new)
  - `plugins/io.github.duketopceo.island/HomePage.qml`
  - `plugins/io.github.duketopceo.island/Island.qml` (pass unread count and agent counts to Home, read only)
  - `tests/test_island_home.py` (new)
- **Approach:**
  1. `Home.js` `compose` follows KTD6. Inputs are the activity layout result, unread count, agent counts by status, agenda items, media activity, glance rows and the time.
  2. Output order:
     - the hero: the top of plain priority order per KTD6, or the unread summary when nothing is live but unread exists
     - up to three tiles, from sources that have content; owner-needed items first
     - compact rows
     - quick actions
  3. When nothing is live, the hero is the idle summary: time, next event if any, and battery.
  4. `HomePage.qml` renders the hero large, then the tiles on the grid, then the rows and actions.
- **Patterns to follow:**
  - `Activity.js` for ES5 shape and priority use.
  - `Agents.js` `countsText` for agent wording.
- **Test scenarios:**
  - Busy (3 agents need input, 2 working, 8 unread, no media, no events) → the hero is agents needing input. Unread appears as a card or row. No media or agenda card is returned.
  - A higher-priority live activity than agent attention → that activity is the hero, and agents-needing-you takes the first tile.
  - Media is the hero, then agent attention becomes live → the hero becomes agent attention on the next compose (no held slot).
  - Each returned item carries the action named in KTD6; unread opens Inbox, agents open Agents.
  - Media playing and one event in 2 h, nothing else → cards are media and agenda. The hero is the media activity.
  - Nothing live, no unread, no agents, no events → the hero is the idle summary. No tiles, never "Nothing playing".
  - Every input null or undefined → compose returns the idle summary without throwing.
  - Never more than three tiles. Order is stable for equal priority across calls.
- **Verification:**
  - Tests pass.
  - Pending owner verification: with today's live state (agents waiting, unread present), Home matches the approved "Home busy" mockup.

### U6. Pages onto the grid, plus one glyph table

- **Goal:** Every other page uses the shared grid, type roles and atoms, and every icon comes from `Glyphs.js`.
- **Requirements:** R12, R13, R14, R16.
- **Dependencies:** U4.
- **Files:**
  - `plugins/io.github.duketopceo.island/MusicPage.qml`
  - `plugins/io.github.duketopceo.island/AgentsPage.qml`
  - `plugins/io.github.duketopceo.island/SystemPage.qml`
  - `plugins/io.github.duketopceo.island/MorePage.qml`
  - `plugins/io.github.duketopceo.island/ShotsPage.qml`
  - `plugins/io.github.duketopceo.island/MessagesPage.qml`
  - `plugins/io.github.duketopceo.island/ShelfPage.qml`
  - `plugins/io.github.duketopceo.island/InboxPage.qml`
  - `plugins/io.github.duketopceo.island/DayflowPage.qml`
  - `plugins/io.github.duketopceo.island/PermissionView.qml`
  - `plugins/io.github.duketopceo.island/Glyphs.js`
  - `plugins/io.github.duketopceo.island/Dnd.js`
  - `plugins/io.github.duketopceo.island/Shelf.js`
  - `plugins/io.github.duketopceo.island/Notifs.js`
  - `plugins/io.github.duketopceo.island/More.js`
  - `tests/test_island_pages_static.py` (new)
  - `tests/test_island_glyphs.py` (extend)
- **Approach:**
  1. Replace each page-local `Style.space(N)` tile height with a `Tokens.js` grid step.
  2. Move the codepoints into `Glyphs.js` per KTD7. `More.js`'s arrows become glyph-table entries.
  4. Change the permission card's look only. Its wording, buttons, wrap and behavior stay as they are.
- **Patterns to follow:** U4 atoms. The existing `test_island_glyphs.py` glyph-existence checks.
- **Test scenarios:**
  - Every glyph value used by `Dnd.js`, `Shelf.js`, `Notifs.js` and `More.js` equals its previous codepoint: existing module tests pass unmodified.
  - Static check: no page file contains the Unicode arrows `↑` or `↓`, or the text-as-icon labels moved into the glyph table.
  - Static check: no page file contains `Style.space(` with a literal tile height outside the `Tokens.js` grid values.
  - `PermissionView.qml` keeps every behavior assertion in `test_island_permission.py`, all passing unchanged.
- **Verification:**
  - Tests pass and QML parses.
  - Pending owner verification: each page matches its mockup.

### U7. Settings in grouped sections

- **Goal:** Settings reads as labelled groups and can grow.
- **Requirements:** R13, R17.
- **Dependencies:** U4.
- **Files:**
  - `plugins/io.github.duketopceo.island/SettingsGroups.js` (new)
  - `plugins/io.github.duketopceo.island/SettingsPage.qml`
  - `tests/test_island_settings_groups.py` (new)
  - `plugins/io.github.duketopceo.island/Settings.js` (two new keys with defaults)
  - `tests/test_island_settings.py` (add the two keys to the defaults dict, R21)
- **Approach:**
  1. `SettingsGroups.js` lists the four sections per KTD8, each naming the existing toggle keys now inline in `SettingsPage.qml`:
     - Activities: dictation, media, charging, hud, screenRecording, privacy, dnd, bluetooth, calendar, reminders, alerts, weather, live
     - Agents: agents, steps, permissions
     - Pages: messages, dayflow, shots, shelf, notifications
     - Appearance: sansFont, plus the new `edgeLight` (default true) and `glass` (default false), added to `Settings.js` defaults in this unit
  2. The page renders the sections in a `Flickable` with section headers, two-column rows and the existing delay fields, sized and scrolled as the Settings mockup says (fade-edge cue, reset on reopen). The `glass` row shows its helper text.
- **Patterns to follow:** existing `qs.Ui` `Toggle` and `NumberField` use in `SettingsPage.qml`.
- **Test scenarios:**
  - Every toggle key present in today's `SettingsPage.qml` list appears in exactly one group. A missing or duplicated key fails the test.
  - Every key in the groups exists in `Settings.js` defaults.
  - Group order is Activities, Agents, Pages, Appearance.
  - Settings defaults include `edgeLight` true and `glass` false; existing merge tests still pass.
  - Static check: `SettingsPage.qml` has the overflow fade cue.
  - Static check: `SettingsPage.qml` no longer holds the inline toggle array (single source).
- **Verification:**
  - Tests pass.
  - Pending owner verification: Settings scrolls inside the card, and every toggle still flips its setting.

### U8. Edge light, glass mode and the 0.7.0 release

- **Goal:** Ship the two opt-in visual extras and release Island 0.7.0.
- **Requirements:** R8, R18, R19, R20, R22.
- **Dependencies:** U3, U7 (the `edgeLight` and `glass` keys and rows).
- **Files:**
  - `plugins/io.github.duketopceo.island/Edge.js` (new)
  - `plugins/io.github.duketopceo.island/IslandWindow.qml`
  - `plugins/io.github.duketopceo.island/README.md`
  - `plugins/io.github.duketopceo.island/manifest.json`
  - `catalog.json` (Island entry)
  - the review scorecard, wherever 0.6.0 updated it
  - `tests/test_island_edge.py` (new)
- **Approach:**
  1. `Edge.js` maps the top activity per KTD10:
     - working agents → breathe, chosen from the working-agent count passed in beside the top activity (no new pill activity, R21)
     - timer, transfer or charging progress → fill
     - new alert id → one sweep. `Edge.js` is a pure transition: it takes the previously seen alert id and returns the mode plus the id to remember, so a repeated id turns the sweep off
     - otherwise off
  2. The body draws a 2px line along its bottom edge. The animation runs only in breathe or sweep mode, only while the body is visible, and becomes static under reduce-motion.
  3. Apply the `glass` alpha per KTD9 (capsule only, 0.78 floor).
  4. The README documents the Lua `hl.layer_rule` for namespace `omarchy-island`, and states that Island never changes Hyprland config.
  5. Bump the version to 0.7.0.
- **Test scenarios:**
  - Two working agents and a non-progress top activity → breathe. A timer with 40% elapsed → fill with progress 0.4. A new alert id → sweep once; the same id again → off.
  - With no activity, or with `edgeLight` false → off.
  - On a cutout screen, `glass` true leaves the notch body opaque.
  - The README contains the layer-rule snippet naming `omarchy-island`.
  - The manifest version is 0.7.0, and the release-readiness and manifest checks pass.
- **Verification:**
  - All gates pass.
  - Pending owner verification:
    - the edge light breathes while an agent works
    - glass with the owner's rule shows blur behind the card
    - with nothing live, Island uses no idle CPU in `top`; with agents working, the breathe loop stays under 1% CPU

---

## Verification Contract

| Gate | Command (repo root) | Applies |
|---|---|---|
| Tests | `uvx --with pyyaml --with cryptography --with ruff --with shellcheck-py pytest tests/ -q` | every unit |
| Manifests | `python3 scripts/validate-manifests.py` | U8; any manifest touch |
| Plugin contract | `python3 scripts/check-plugin-contract.py` | every unit |
| Data lifecycle | `python3 scripts/check-data-lifecycle.py` | U7, U8 (settings keys) |
| Shared sync | `python3 scripts/sync-shared.py --check` | every unit |
| QML syntax | `REQUIRE_QMLLINT=1 python3 scripts/check-qml-syntax.py` | U3 to U8 |
| Release readiness | `python3 scripts/check-release-readiness.py` | U8 |
| Lint | `uvx ruff check --select E9,F63,F7,F82 scripts shared tests plugins` | every unit |

- Read each gate's exit code on its own. A piped `tail` once hid a failing check.
- Each guard a unit adds is mutation-checked: remove it, watch its test fail, then restore it.
- Live desktop checks are listed per unit as pending owner verification. They are reported, never claimed.

---

## Definition of Done

- **Every unit:** its test scenarios exist and pass, every gate in the Verification Contract exits 0, and its pending-owner checks are listed in the PR.
- **U1:** the owner has approved `DESIGN.md` before U2 begins.
- **Release:** `manifest.json` and `catalog.json` read 0.7.0, the README documents the edge light, glass mode and the layer rule, and the scorecard is updated.
- **Behavior:** every pre-existing logic test passes unmodified (R21).
- **Cleanup:** no abandoned experiment code remains. There is no dead `Behavior` or `NumberAnimation` on the body and no unused tokens, and the rival projects contributed no code.
