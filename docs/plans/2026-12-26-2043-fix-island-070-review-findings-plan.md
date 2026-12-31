---
title: Island 0.7.0 review findings - Plan
type: fix
date: 2026-12-26
artifact_contract: ce-unified-plan/v1
artifact_readiness: implementation-ready
product_contract_source: ce-plan-bootstrap
execution: code
---

# Island 0.7.0 review findings - Plan

## Goal Capsule

- **Objective:** An owner can trust what an Allow click approves, never loses notification history, and can reach every file and step the Island says it holds.
- **Means:** Close the 22 open findings in issues #97, #98 and #99 on the existing 0.7.0 branch (#96).
- **Authority:** The three issues define behaviour. `plugins/io.github.duketopceo.island/DESIGN.md` governs layout.
- **Stop conditions:** a fix needs edits under `/usr/share/omarchy/`; or an existing test other than the control-character one in `tests/test_island_permission.py` has to change its expected output.
- **Tail ownership:** The change goes to #96 for review. It is not merged by this work.

## Product Contract

### Summary

Review of #93 and #95 left 22 findings open, and all of them still apply to #96. This plan fixes them before 0.7.0 is landed.

### Problem Frame

Two findings affect what a permission click approves. Nine can lose, retain or mislabel notifications. Eleven cover agents, live entries, the shelf and reminders.

### Requirements

**Permission card (#97)**
- R1. A request whose text holds a control, bidirectional, line-separator or zero-width character is never shown; the terminal asks instead.
- R2. An answer counts only when the press and the release are on the same displayed request.

**Inbox (#98)**
- R3. Clear all removes held notifications too, and is enabled when only held ones exist.
- R4. Held notifications restored after a restart are released when focus is off.
- R5. Restored ids stay unique across any number of restarts.
- R6. Sender-supplied names and entity names never reach an object prototype.
- R7. A digest contains titles only, never a body.
- R8. A failed read never leads to overwriting the stored inbox; a missing file starts an empty one.
- R9. Pending changes are saved when the gate closes, and a failed save is retried a limited number of times with the latest snapshot kept.
- R10. A notification that arrives while the empty Inbox is open is visible.

**Agents, live entries, shelf, reminders (#99)**
- R11. Turning agents off clears the "needs you" count.
- R12. Steps that arrive while the Agents page is open fit in the card.
- R13. A wrapper option's argument is never recorded as the program; "a command" is displayed whole.
- R14. A live entry with non-finite numbers is ignored without breaking `list` or `set`.
- R15. Concurrent `set` calls cannot exceed the entry limit, and every accepted entry is readable.
- R16. Every shelf file is reachable, including files dropped on the open empty page.
- R17. The shelf expiry timer always rearms, and reminders are not polled once turned off.

### Scope Boundaries

- Out: all 0.8 work (#101 to #106), merging, publishing, the decision on #73 and the README `agents` default (#100).

## Planning Contract

### Key Technical Decisions

- KTD1. `session-settled: user-approved` 0.7.0 fixes land before 0.8 work. Rejected: starting 0.8 first, which would build on known bugs.
- KTD2. `session-settled: user-approved` Work on the #96 branch without merging. Rejected: a new PR, since #96 already contains #93 and #95.
- KTD3. Reject unsafe permission text rather than escape it. The terminal already shows such commands correctly, and rejection reuses the existing "drop means the terminal asks" path.
- KTD4. After a failed read the inbox runs in memory only until the gate reopens. Refusing to start would leave nobody showing notifications.
- KTD5. The wrapper options that `program_of` and `programOf` understand are an allowlist per wrapper. An unknown option yields "a command", so a new option can never leak its argument.
- KTD6. List pages reserve one row when empty instead of resizing while open. The card's size is fixed while open by design.
- KTD7. The shelf scrolls inside its fixed height, so the four-row card contract is unchanged.

### Assumptions

- Reserved but unused step-strip space is acceptable while a Claude session is listed and Steps is on.

## Implementation Units

### U1. Permission card
- **Goal:** Show only what is approved, and approve only what was pressed.
- **Requirements:** R1, R2
- **Dependencies:** none
- **Files:** `plugins/io.github.duketopceo.island/Permission.js`, `PermissionView.qml`, `HoverButton.qml`, `tests/test_island_permission.py`
- **Approach:** KTD3. The shared button reports press and cancel; the view arms the displayed id on press.
- **Test scenarios:**
  - A command with a newline, tab, bell, bidi override, U+2028 or zero-width space is not queued and its connection closes.
  - An ordinary command and a non-ASCII path queue unchanged.
  - Press on A, swap to B, release: refused, even after the guard window.
  - Press inside the guard window, release after it: refused.
  - Cancel, then release: refused.
- **Verification:** The scenarios pass in the logic module and in the real view.

### U2. Inbox logic
- **Goal:** Correct clearing, release, ids, names and digests.
- **Requirements:** R3 to R7
- **Dependencies:** none
- **Files:** `plugins/io.github.duketopceo.island/Notifs.js`, `tests/test_island_notifs.py`
- **Test scenarios:**
  - Clear all with only held entries empties them.
  - A stored held entry with focus off is released as a digest on load.
  - Ids stay unique after three restarts that each reuse live id 5.
  - Senders named `constructor` and `__proto__` produce digests; the text `&constructor;` stays literal.
  - A held entry with an empty title and a body yields a digest without the body.
- **Verification:** Each scenario fails before the change.

### U3. Inbox storage and page
- **Goal:** Never overwrite or drop history; show the first arrival.
- **Requirements:** R3, R8 to R10
- **Dependencies:** U2
- **Files:** `plugins/io.github.duketopceo.island/NotifServer.qml`, `InboxPage.qml`, `Presentation.js`, `tests/test_island_qml_runtime.py`, `tests/test_island_presentation.py`
- **Approach:** KTD4, KTD6. One latest-snapshot slot feeds the saver; a reopened gate prefers an unsaved snapshot over the file.
- **Test scenarios:**
  - Missing file: starts empty and saves.
  - Unreadable file: starts empty and never writes.
  - Gate closes inside the save delay: the change is on disk.
  - Saver fails once: the snapshot is written by a retry. Saver always fails: attempts stop at the limit.
  - Empty page reserves one row and still fits its empty note.
- **Verification:** Scenarios run against the real component in an isolated session bus and home.

### U4. Agents and steps
- **Goal:** No stale attention, clipped steps or leaked option arguments.
- **Requirements:** R11 to R13
- **Dependencies:** none
- **Files:** `plugins/io.github.duketopceo.island/Island.qml`, `AgentsPage.qml`, `Agents.js`, `Steps.js`, `bin/island-claude-hook`, `tests/test_island_steps.py`, `tests/test_island_agents.py`
- **Approach:** KTD5. Both redaction copies change together.
- **Test scenarios:**
  - `env -u NAME curl`, `env --unset NAME curl`, `time -o FILE make`, `sudo --user root id` name the real program.
  - `env -S "x y"`, `env -iu NAME curl` and an unknown option give "a command".
  - The helper and the display agree on every case.
  - A stored "a command" shows as "Runs a command".
- **Verification:** The cross-check table passes for both copies.

### U5. Live entries
- **Goal:** One bad file or a race cannot break live entries.
- **Requirements:** R14, R15
- **Dependencies:** none
- **Files:** `plugins/io.github.duketopceo.island/bin/island-live`, `tests/test_island_live_cli.py`
- **Test scenarios:**
  - `NaN`, `Infinity` and an oversized integer in `ttl` or `updated` are skipped; `list` and `set` succeed.
  - `set` waits for a held lock and then sees the entries written meanwhile.
  - 200 emoji in both text fields round-trip.
- **Verification:** Each scenario fails before the change.

### U6. Shelf and reminders
- **Goal:** Every file reachable; timers correct.
- **Requirements:** R16, R17
- **Dependencies:** U3 for the shared row reservation
- **Files:** `plugins/io.github.duketopceo.island/ShelfPage.qml`, `ShelfSource.qml`, `ReminderSource.qml`, `DESIGN.md`, `tests/test_island_qml_runtime.py`
- **Approach:** KTD6, KTD7.
- **Test scenarios:**
  - Six files: all six rows exist and the last can be scrolled into view.
  - A file dropped on the open empty page has a visible row.
  - The expiry timer is running again after a trigger that expired nothing.
  - Turning reminders off stops the extra poll.
- **Verification:** Scenarios run against the real components.

## Verification Contract

- The full `tests/` suite passes, run in parallel shards.
- The repository's CI checks pass: manifests, plugin contract, data lifecycle, release readiness, shared sync, scorecard, QML syntax, Ruff.
- QML-only behaviour is exercised in the real components where Quickshell is installed; those tests skip elsewhere.

## Definition of Done

- All 22 findings are fixed, each with a test that fails before the fix or a recorded live check.
- The branch is pushed to #96 and reviewed. Nothing is merged or published.
