---
title: Island Feature Pull - Plan
type: feat
date: 2026-12-17
artifact_contract: ce-unified-plan/v1
product_contract_source: ce-plan-bootstrap
execution: code
---

# Island Feature Pull - Plan

## Goal Capsule

- **Objective:** From the Island alone, the owner can answer a Claude Code permission prompt, see what each Claude session is doing right now, watch a reminder count down, park files for later, read notifications in an inbox when they choose to, and let their own scripts post live activity. The hover contract and the two-slot compact pill stay exactly as they are today.
- **Means:** Clean-room features modeled on three rival notches. Every feature follows Island's existing three-layer pattern: pure ES5 module, thin QML source, wiring in `Island.qml` (KTD2). One shared Claude hook helper serves both prompts and steps (KTD3).
- **Authority:** The Product Contract's Requirements and Key Decisions win on behavior. KTDs win on mechanism. Units override neither. Earlier Island plans' settled decisions (`docs/plans/2026-11-14-feat-island-plan.md`, `docs/plans/2026-11-16-0053-feat-island-mac-parity-plan.md`) still hold.
- **Stop conditions:**
  - Stop if any unit would need Island to write `disabledPlugins`, the bar layout, another plugin's `shell.json` entry, or the owner's `~/.claude/settings.json`.
  - Stop if a permission path could ever produce an `allow` that the owner did not click.
  - Stop if a feature needs a new daemon or system service.
  - Stop if any rival source text would be copied rather than re-derived: read for ideas, write our own.
- **Execution profile:** Quickshell 0.3.x QML plus ES5 logic modules tested with node through pytest, and Python 3 stdlib helpers in `bin/`. Live checks on omarchy-max (Omarchy 4.5, Hyprland 0.57.2, Claude Code CLI).
- **Who finishes:** An implementer working through U1–U11 in dependency order on branches stacked on `feat/island-attention`. Each child PR is retargeted to `main` before its parent merges.

---

## Product Contract

### Summary

Island 0.6.0 adds six things:
- an approve/deny card for Claude Code permission prompts
- a step-by-step line for each Claude session
- reminder countdowns from `omarchy-reminder`
- a file shelf
- an opt-in notification inbox
- a documented way for other tools to post live activity

It also gets the unmerged 0.5.0 work onto `main`, publishes Island through the repo's normal mirror path, and settles the two stray service plugins (homeindex, screenshots). The visual redesign is a separate later plan. This plan only keeps new UI in small, restylable files.

### Problem Frame

A read-only comparison on 2026-12-17 ranked Island third of four Omarchy notches (7/10). Island has the widest coverage of the owner's day: calendar, WordInk dictation, privacy, Dayflow, every monitor. Rivals do things it cannot.

- ofa14-prog/omarchy-dynamic-island answers agent permission prompts from the island.
- hugorolimf/omarchy-island-notch has its own notification inbox with focus and digest gating, a step-level Claude feed, reminder countdowns, a file shelf, and a written contract for third-party live entries.
- Arjun010011/omarchy-dynamic-island has a notification inbox and a scripting CLI.

Two gaps were Island's own. The 0.5.0 code that is installed and published lives only on a local, never-pushed branch (`feat/island-attention`, 11 commits ahead of `main`, which still has 0.4.5). And the published mirror (duketopceo/omarchy-island) is a manual flat copy. Its README claims tests the mirror does not contain, although the umbrella repo has 37 `tests/test_island_*.py` files and CI.

### Key Decisions

- **Island never edits the bar layout or other plugins' entries, including `disabledPlugins`.** (session-settled: user-approved, origin `docs/plans/2026-11-14-feat-island-plan.md` — chosen over a bar-slimming script: uninstalling the notch left widgets missing.) Governs R12.
- **Hard clutter budget: at most two activities in the compact pill.** (session-settled: user-approved, origin — chosen over a tab dashboard: the 15-tab strip was the clutter.) Governs R17.
- **Notifications and the OSD stay with Omarchy unless the owner opts in.** (session-settled: user-approved, origin — chosen over always claiming them: only one notification owner can exist.) Governs R12.
- **A permission prompt that Island cannot answer falls back to the normal terminal prompt, and Island never approves on its own.** (session-settled: user-approved, this session — chosen over island-only approval or auto-approve on timeout: a hung or absent Island must never block or approve work.) Governs R1, R2.
- **Rival code is a reference only.** (session-settled: user-directed — chosen over vendoring MIT code: the owner asked for our own implementation.) Governs every R.
- **Keep homeindex as a menu script, drop screenshots.** (session-settled: user-approved — chosen over keeping both as shell services: neither loads as a Python "service", and screenshots duplicates Omarchy's capture.) Governs R21, R22.

### Requirements

**Agent permissions**
- R1. When a Claude Code session raises a permission prompt and the owner has enabled the feature, Island shows the tool, what it will do (the full shell command or file path, plain text, length-capped), the session's project folder, and Allow and Deny controls. One deliberate click answers the terminal's prompt.
- R2. If Island is not running, has the feature off, is hidden (fullscreen), or gets no answer before its deadline, the prompt appears in the terminal as if Island did not exist. Malformed input, a closed socket, a socket peer that is not Island, or an internal error never produces `allow`.
- R3. A prompt answered in the terminal first disappears from Island within a few seconds. Several pending prompts queue, oldest first, with a count.
- R4. `AskUserQuestion` and plan-approval prompts are not gated. They always go to the terminal.

**Claude activity**
- R5. Each live Claude session in the Agents page shows its latest steps ("Edits Island.qml", "Runs pytest"), newest first, at most four.
- R6. Steps never include prompt text, tool output, file contents, or transcript content. Shell commands show only the program name.

**Reminders**
- R7. While an `omarchy-reminder` timer is pending, Island can show its countdown as an activity, and its card shows the label and the time it fires.
- R8. When a reminder fires or is cleared, its activity ends without a manual refresh.

**Shelf**
- R9. Dropping files onto the Island pill adds them to a shelf (references only, nothing copied) and confirms with a short alert. The shelf lists them with open, show-in-folder, copy-path and remove actions.
- R10. Shelf items expire after one hour or on shell restart, and the shelf holds at most 30 items.

**Notification inbox**
- R11. When the owner has disabled `omarchy.notifications` through Omarchy and enabled the Island inbox, Island receives desktop notifications. It shows a banner activity for each and keeps them in an inbox page with dismiss, clear-all and default-action controls.
- R12. Island never disables or enables `omarchy.notifications` itself. With either condition unmet, Island runs no notification server. The Settings page states the exact Omarchy command the owner would run.
- R13. Focus mode (manual toggle, auto-on during screen recording and fullscreen) holds non-urgent notifications and releases them as one digest when focus ends. Urgent notifications always pass.
- R14. Digests are built locally from counts, app names and titles. No notification content leaves the machine.

**Live-activity contract**
- R15. Any of the owner's scripts can post, update and drop a display-only live activity with an `island-live` command. A documented contract describes every field.
- R16. External activities cannot outrank Island's own attention activities, cannot run commands, cannot pick arbitrary glyphs, and expire on their own (default 5 minutes, maximum 1 hour).

**Shared**
- R17. All new activities compete inside the existing compact budget under one priority order (KTD10). None adds a pill slot.
- R18. Every new feature has a Settings toggle. Permissions and the inbox default off. Steps, reminders, shelf and live activities default on.
- R19. Each new module and helper has tests in the umbrella `tests/` tree. CI passes with the new data-lifecycle entries.

**Release and housekeeping**
- R20. Island 0.5.0 is on `main` before any 0.6 feature merges, and Island publishes to its mirror through `scripts/publish.sh`. The mirror README's test claim points at the umbrella tests.
- R21. `lukedaduke.screenshots` is not merged anywhere, and its branch notes the decision.
- R22. homeindex survives as a menu script with guarded subprocess calls, outside the shell-plugin tree.

### Acceptance Examples

- AE1. Covers R1, R2. **Given** the permissions toggle is on and Island is running, **when** Claude asks to run `rm -rf build/`, **then** the card shows "Bash", the command `rm -rf build/`, the session's project folder, and Allow/Deny. **When** the owner clicks Deny, Claude receives a deny and continues the turn.
- AE2. Covers R2. **Given** Island has crashed, **when** Claude asks to edit a file, **then** the terminal prompt appears with no added delay beyond the failed connection.
- AE3. Covers R2, R3. **Given** a prompt is shown in Island, **when** nobody answers for the helper's deadline, **then** the terminal prompt appears and the Island card disappears.
- AE4. Covers R12. **Given** the inbox toggle is on but `omarchy.notifications` is still enabled, **then** Island runs no server, Omarchy keeps delivering, and Settings shows the disable command.
- AE5. Covers R16. **Given** a script posts `island-live set build --priority critical --text "Deploy"`, **then** the activity ranks below dictation and agent attention, and it is gone 5 minutes later if never refreshed.

### Success Criteria

- The owner approves or denies a real Claude Code permission prompt from Island on omarchy-max, and the terminal session continues correctly in both cases.
- A rerun of the 2026-12-17 rival comparison finds no rival feature row where Island is "absent" except the deliberately excluded ones (clipboard clips, phone, AI digests).
- CI on `main` is green after each child PR, and the published mirror README makes no claim the mirror cannot back.

### Scope Boundaries

- No visual redesign, new animation language or palette work. New views reuse existing components (`Card.qml`, `Txt.qml`, `Plate.qml`, `HoverButton.qml`, `Palette.js`) and stay in their own files.
- No "always allow" button. It writes persistent permission rules through `updatedPermissions`, which is a policy change rather than a one-off answer.
- No Codex, Antigravity, herdr or other agent CLIs in the permission or step features. Claude Code only.
- Island does not serve Omarchy's `notifications` IPC target. Omarchy keybinds that call `omarchy-shell notifications …` stop working while the owner has Omarchy's service disabled. That is documented, not shimmed.
- Considered and not built:
  - **Phone mirroring.** No rival ships it, and it needs a device bridge outside this plan. Revisit if the owner adopts a phone link.
  - **Opening the card during a file drag.** Dropping on the closed pill already works and the hover contract stays untouched. Revisit if drops on a closed pill prove unclear.
  - **Clickable URLs on live activities.** An `xdg-open` channel for script-supplied targets is an action path R16 rules out. Revisit with a concrete use case.
  - **Always-on grouping of notification bursts.** R13 asks only for the focus-end digest. Revisit if bursts prove noisy.
  - **A reminder clear button.** R7 and R8 are display-only. Clearing stays in Omarchy.
  - **Clipboard capture on the shelf.** It needs a persistent `wl-paste --watch` and overlaps `lukedaduke.copyq`. Revisit if the owner asks for clips.
  - **AI-written digests.** That is new egress of notification content (R14).
  - **A reply channel for live activities.** Permission replies (R1) cover the one interactive case. Revisit when a script needs answers.

#### Deferred to Follow-Up Work

- The UI/UX redesign plan (ASCII-mockup-driven, Apple-grade look) that restyles every Island view, including the ones this plan adds.
- Teaching `island-status` to read the screenshots `INDEX.md` format. Moot once screenshots is dropped. The Shots page stays Snapdex-only.

### Dependencies

- Claude Code's PermissionRequest hook contract (https://code.claude.com/docs/en/hooks.md). The decision object shape is documented. The behavior on hook timeout, in bypass/auto modes and inside subagents is not, so U3 verifies it live.
- Quickshell 0.3.x `SocketServer`, `NotificationServer` and `DropArea`. Island uses none of these today, so U2, U8 and U9 each start with a live check.

### Sources

- Rival references (read-only clones, never executed): ofa14-prog/omarchy-dynamic-island `bin/dynamic-island-hook`, `services/AgentBridge.qml`, `pages/PermissionPage.qml`, `services/ShelfService.qml`; hugorolimf/omarchy-island-notch `NotificationService.qml`, `notifications/FocusGate.qml`, `notifications/DigestGate.qml`, `claude-hook.py`, `notch/IslandWatch.qml`, `notch/IslandShelf.qml`, `LIVE.md`; Arjun010011/omarchy-dynamic-island `Notifications.qml` and its README "Scripting" section.
- Omarchy (read-only): `/usr/share/omarchy/shell/plugins/notifications/Service.qml`, `Store.js`, `Delivery.js`; `/usr/share/omarchy/bin/omarchy-reminder` (`show --json`).

---

## Planning Contract

### Key Technical Decisions

- KTD1. **Land 0.5.0 first, then stack.** Push `feat/island-attention`, open its PR against `main`, and branch every 0.6 unit from it, retargeting children to `main` before the parent merges. Building on an unpushed branch is how the mirror and `main` diverged in the first place. (R20)
- KTD2. **Every feature uses the three-layer pattern.** Pure ES5 module (`var`, `module.exports` tail, no Qt types), thin `*Source.qml`, wiring in `Island.qml`, as in `docs/plans/2026-11-15-1645-feat-island-live-activities-plan.md` KTD2. Logic stays testable with node, and the redesign can replace views without touching logic.
- KTD3. **One hook helper, `bin/island-claude-hook`, with two modes.** `permission` is blocking and registered on PermissionRequest. `event` is async with a 5 s registration timeout, registered on SessionStart, UserPromptSubmit, PreToolUse, Stop, SubagentStop and SessionEnd. Steps come from PreToolUse, so no PostToolUse hook runs. One helper means one install step and one place for redaction rules. (R1, R5)
- KTD4. **Hooks ship as a Claude Code plugin inside Island, not as settings.json edits.** A `claude/` directory in the Island plugin holds `.claude-plugin/plugin.json` and `hooks/hooks.json`, with paths through `${CLAUDE_PLUGIN_ROOT}`. The owner adds it once as a local directory marketplace and installs it through the Claude Code CLI, so the only settings write is the CLI's own record of an enabled plugin, made by the owner. Claude config here is regenerated by `agents sync` from `~/.agents/agents.json`, so hand-edited settings hooks can be overwritten, and the stop conditions forbid Island writing `~/.claude/settings.json`. (R1, R5)
- KTD5. **Permission transport is a Unix socket served by Island, and nothing else.** Island serves `$XDG_RUNTIME_DIR/island/permission.sock` in a 0700 directory.
  - The helper first checks the socket peer with `SO_PEERCRED`: the peer's `/proc/<pid>/exe` must be the quickshell binary. On mismatch it prints nothing and exits 0. A Claude Bash command runs as the owner's uid and could otherwise serve a fake socket while Island is down and approve its own prompts.
  - It sends a hello. Island answers `hidden` while its window is hidden (fullscreen), and the helper falls through at once.
  - Otherwise it sends one JSON line with a random request id and waits for `allow` or `deny` on the same connection. It waits at most 90 s; the hook is registered with a 120 s timeout. On its deadline, or on any failure, it prints nothing and exits 0, so Claude Code shows its normal prompt.
  - There is no file-based fallback. Reply files are visible to every same-uid process, so they could forge an Allow. If U2 finds `SocketServer` unusable, the permission feature does not ship and prompts stay in the terminal.
  - Claude Code's own timeout behavior is unconfirmed, so the helper never relies on it. (R2, R3)
- KTD6. **Only Allow-once and Deny.** The helper emits the PermissionRequest decision object with `behavior` `allow` or `deny`. Deny carries a short message. It never emits `updatedInput` or `updatedPermissions`. `AskUserQuestion` and `ExitPlanMode` are passed through untouched. (R1, R4)
- KTD7. **Steps live in tmpfs and flow through the existing agents helper.** `event` mode writes one file per session (mode 0600) under `$XDG_RUNTIME_DIR/island/claude/`, holding state and the last four steps. `bin/island-agents` merges them into its Claude rows and drops files whose pid is gone. A pure `Steps.js` owns verb mapping and redaction: basename for files, host only for web fetches, and for Bash the program name taken by skipping leading `NAME=value` assignments and the wrappers `sudo`, `env`, `time` and `nohup`, then the basename of the next word, shown only if it matches `^[A-Za-z0-9._+-]{1,32}$` and otherwise "a command". `island-agents` joins step files to Claude rows on the `sessionId` already present in `~/.claude/sessions/<pid>.json` (read for the join only, never output), and liveness comes from that row's pid. No transcript reads. This redaction is for the step feed only; the permission card follows R1. (R5, R6)
- KTD8. **Reminders are polled, never signaled.** A `PollSource` runs `omarchy-reminder show --json` every 60 s, on card open, and once just after the next `at`. The countdown is computed locally from `at`. Island does not register the `omarchy.indicators` IPC target: Omarchy's bar widget owns it, and the plugin contract requires plugin-id targets. (R7, R8)
- KTD9. **The inbox server exists only inside a gated Loader.** A `NotificationServer` loads only when `settings.notifications` is on and `Dnd.available` reports `omarchy.notifications` disabled. It unloads as soon as either flips. Island keeps its own state under `~/.local/state/omarchy/island/` (directory 0700; inbox capped at 100 and written tmp-and-rename with mode 0600; quiet flag) and keeps its IPC on the `island` target (`inbox`, `focus` methods). Notification text is untrusted, so it is plain-text only and never put into argv. (R11–R14)
- KTD10. **One priority order for the compact budget.** Permission 95 > dictation 90 > notification banner 85 > agent attention 70 = timer 70 > reminder 60 > update 55 > downloads 50 > external ≤ 45. The shelf is `cardOnly`. External entries map `critical/live/timed/info` onto 45/40/30/20. Ranking is decided by `Activity.layout`, unchanged. (R17, R16)
- KTD11. **The live contract is files in tmpfs read by a poll, one-way.** `bin/island-live set|drop|list` writes validated JSON (mode 0600, no symlinks) to `$XDG_RUNTIME_DIR/island/live/` with a required TTL. A pure `External.js` clamps text, maps priority and glyph names (from `Glyphs.js` only) and expires entries. Island polls every 2 s while entries exist and every 10 s otherwise. Entries are display-only: no `open`, argv or URL field is accepted. (R15, R16)
- KTD12. **Shelf is in-memory references dropped on the pill.** A `DropArea` on the pill window accepts `file://` URIs without opening the card, so `Hover.js` is unchanged. A successful drop pushes a short "Added to shelf" alert through `Alert.js`; a drop with no file URIs pushes "Files only". The actions open, show in folder (`xdg-open` on the parent directory) and copy path (`wl-copy`) are the baseline. Drag-out from the card ships only if U8's live check shows it works. (R9, R10)
- KTD13. **Publish Island like every other plugin.** Add `io.github.duketopceo.island` to `scripts/publish.sh`'s `REPO` map, so the mirror is a subtree split and release-readiness checks apply. Reword the README test line to point at `omarchy-plugins/tests/test_island_*.py`. Do not vendor tests into the plugin directory. (R20)

### High-Level Technical Design

Permission round trip:

```mermaid
sequenceDiagram
    participant CC as Claude Code
    participant H as island-claude-hook (permission)
    participant S as Island PermissionSource
    participant O as Owner
    CC->>H: PermissionRequest JSON on stdin
    alt socket missing, peer not quickshell, Island hidden, feature off, or tool is AskUserQuestion/ExitPlanMode
        H-->>CC: no output, exit 0 (terminal prompt)
    else socket up, peer verified, hello answered ready
        H->>S: {id, tool, command or path, session folder} line
        S->>O: card: tool + summary + Allow/Deny (priority 95)
        alt owner clicks
            O->>S: Allow or Deny
            S->>H: {id, behavior}
            H-->>CC: decision object, exit 0
        else 90 s deadline, EOF, malformed reply
            H-->>CC: no output, exit 0 (terminal prompt)
            S->>S: drop card when connection closes
        end
    end
```

Notification ownership (R11, R12; KTD9):

```mermaid
stateDiagram-v2
    [*] --> OmarchyOwns
    OmarchyOwns --> Waiting: owner turns Island inbox on
    Waiting --> OmarchyOwns: owner turns Island inbox off
    Waiting --> IslandOwns: owner runs omarchy plugin disable omarchy.notifications
    IslandOwns --> Waiting: owner re-enables omarchy.notifications
    IslandOwns --> NobodyOwns: owner turns Island inbox off
    NobodyOwns --> OmarchyOwns: owner re-enables omarchy.notifications
    NobodyOwns --> IslandOwns: owner turns Island inbox on
    OmarchyOwns --> NobodyOwns: owner disables omarchy.notifications with the inbox off
    note right of Waiting: no server loaded; Settings shows the disable command
    note right of NobodyOwns: no server anywhere; Settings shows a warning and the enable command
```

Data paths:

| Path | Writer | Reader | Lifetime | Lifecycle id |
|---|---|---|---|---|
| `$XDG_RUNTIME_DIR/island/permission.sock` | Island | hook helper | shell session | `island_permission` |
| `$XDG_RUNTIME_DIR/island/claude/<sid>.json` | hook helper | `island-agents` | until pid gone or logout | `island_claude_steps` |
| `$XDG_RUNTIME_DIR/island/live/<id>.json` | `island-live` | Island | TTL ≤ 1 h or logout | `island_external` |
| `~/.local/state/omarchy/island/inbox.json` | Island | Island | 100 entries, clear-all | `island_notifications` |
| none (in memory) | Island | Island | 1 h or shell restart | `island_shelf`, `island_reminder` |

### Assumptions

- A PermissionRequest hook exiting 0 with no output leaves the prompt to the terminal. The docs state the generic no-decision rule but not this event specifically.
- R3 assumes the terminal dialog is visible while the hook waits and that Claude Code ends the hook when the owner answers in the terminal. If the dialog only appears after the hook returns, the deadline shortens (KTD5 owns the value) and R3's cleanup becomes "the card clears at the helper deadline". U3's live check settles both before U4 builds on them.

### Sequencing

```mermaid
flowchart LR
    U1 --> U2 --> U3 --> U4
    U3 --> U5
    U1 --> U6
    U1 --> U7
    U1 --> U8
    U1 --> U9
    U4 & U5 & U6 & U7 & U8 & U9 --> U10
    U11
```

U11 is independent of Island and can land at any time.

---

## Implementation Units

| U-ID | Title | Key files | Depends on |
|---|---|---|---|
| U1 | Land 0.5.0 and publish wiring | `scripts/publish.sh`, `plugins/io.github.duketopceo.island/README.md` | — |
| U2 | Socket live check and PermissionSource | `PermissionSource.qml`, `Permission.js` | U1 |
| U3 | Claude hook helper and Claude Code plugin | `bin/island-claude-hook`, `claude/` | U2 |
| U4 | Permission card and wiring | `PermissionView.qml`, `Island.qml`, `Settings.js` | U3 |
| U5 | Claude step feed | `Steps.js`, `bin/island-agents`, `AgentsPage.qml` | U3 |
| U6 | Reminder countdown | `Reminder.js`, `ReminderSource.qml`, `bin/island-probe` | U1 |
| U7 | Live-activity contract and CLI | `bin/island-live`, `External.js`, `LIVE.md` | U1 |
| U8 | File shelf | `Shelf.js`, `ShelfPage.qml`, `IslandWindow.qml` | U1 |
| U9 | Opt-in notification inbox | `Notifs.js`, `NotifServer.qml`, `InboxPage.qml`, `Dnd.js` | U1 |
| U10 | Priority table, docs and 0.6.0 release | `Activity.js` tests, `manifest.json`, `docs/reviews/…island.md` | U4–U9 |
| U11 | Screenshots and homeindex housekeeping | `machine/` script, `feat/home-index-plugins` branch | — |

All Island paths below are relative to `plugins/io.github.duketopceo.island/` unless they start with `tests/`, `docs/` or `scripts/`.

### U1. Land 0.5.0 and publish wiring

- **Goal:** `main` carries Island 0.5.0, and Island publishes through the standard subtree path.
- **Requirements:** R20; KTD1, KTD13.
- **Dependencies:** none.
- **Files:** `scripts/publish.sh`, `README.md`, `tests/test_release_readiness.py` (only if it enumerates the publish map).
- **Approach:**
  1. Push `feat/island-attention` and open its PR against `main`. Resolve the one commit `main` has gained since.
  2. Add the Island id to the `REPO` map in `scripts/publish.sh`.
  3. Reword the README's "tested without Qt" line to name the umbrella test files.
- **Patterns to follow:** existing `REPO` entries (fan, ticker, agents).
- **Test scenarios:**
  - Release-readiness check passes with Island in the publish map.
  - Existing `tests/test_island_*.py` pass unchanged on the merged branch.
- **Verification:** the PR is green in CI. A dry-run publish of Island produces a tree containing only the plugin directory.

### U2. Socket live check and PermissionSource

- **Goal:** Island can receive a permission request and answer it over a local socket, or over the file fallback.
- **Requirements:** R1, R2, R3; KTD5.
- **Dependencies:** U1.
- **Files:** `PermissionSource.qml`, `Permission.js`, `tests/test_island_permission.py`, `docs/data-lifecycle.json`.
- **Approach:**
  1. Live-check Quickshell 0.3.x `SocketServer`: path, `active`, one connection per client, line reads, write-back, and detecting a closed peer. Record the result in the PR. If it fails, stop U2–U4 and leave permissions unshipped (KTD5).
  2. Write `Permission.js`. It normalizes requests and makes plain-text summaries per R1 (full command or path with control characters stripped, capped near 300 characters, plus the session's cwd basename). It validates replies, keeps the FIFO queue with expiry, and rejects a response whose id is not the current head.
  3. Write `PermissionSource.qml`, which creates the 0700 runtime directory through a one-shot `Process`, serves the socket, answers the hello with `ready` or `hidden` from the window's visibility, and exposes `pending`, `respond(id, behavior)` and `count`.
- **Execution note:** Do the live check before writing the module.
- **Patterns to follow:** `Agents.js` for queue-shaped pure logic, `DndSource.qml` for thin sources.
- **Test scenarios:**
  - A valid request becomes a queue entry with tool, summary and id.
  - A Bash request summary shows the full command (`rm -rf build/`) and the session's folder name.
  - An oversize or control-character command is capped with an ellipsis and cleaned.
  - Replies other than `allow`/`deny`, or with an unknown id, are rejected.
  - A response carrying an id that is no longer the queue head is rejected.
  - The hello gets `hidden` while the window is hidden and `ready` otherwise.
  - Three requests queue oldest first. Answering one removes only it.
  - A request whose connection closed is removed from the queue.
- **Verification:** a manual socket client on omarchy-max gets back the clicked answer, and closing the client removes the card.

### U3. Claude hook helper and Claude Code plugin

- **Goal:** Claude Code sends permission prompts and session events to Island through one helper, installed without editing settings.json.
- **Requirements:** R1, R2, R4, R5; KTD3, KTD4, KTD5, KTD6.
- **Dependencies:** U2.
- **Files:** `bin/island-claude-hook`, `claude/.claude-plugin/plugin.json`, `claude/hooks/hooks.json`, `tests/test_island_claude_hook.py`, `README.md`.
- **Approach:**
  1. `permission` mode does the following:
     - reads stdin
     - passes through `AskUserQuestion`/`ExitPlanMode` and anything malformed
     - connects to the socket and verifies the peer is quickshell (KTD5)
     - sends the hello and falls through on `hidden`
     - sends the request
     - waits up to 90 s
     - prints the decision object only for a valid `allow`/`deny`
     - exits 0 on every path
  2. `event` mode writes the per-session step file atomically (tmp + rename, 0600) and prints nothing (KTD7 owns the content rules).
  3. `hooks.json` registers PermissionRequest (timeout 120) and the async events (timeout 5) with `${CLAUDE_PLUGIN_ROOT}` paths.
  4. The README documents the one-time local marketplace add and install, and the removal steps.
  5. Live-check on omarchy-max:
     - no output leaves the terminal prompt untouched
     - whether the terminal dialog is visible while the hook waits
     - what happens to the hook when the owner answers in the terminal first
     - a subagent's prompt reaches Island
     - behavior in auto mode
     - the plugin stays enabled after an `agents sync`
     Record the results in the PR, and set the deadline and R3 cleanup from them (Assumptions).
- **Execution note:** Write the failure-path tests first. Every one of them must end in empty stdout and exit 0.
- **Patterns to follow:** `bin/island-agents` (exit 0, `signal.alarm` backstop, `--root`), `tests/test_island_agents.py` (fake tools, fixture HOME).
- **Test scenarios:**
  - Covers AE2. No socket gives empty stdout, exit 0, and returns in under 1 s.
  - A server whose peer process is not quickshell replies `allow`: empty stdout, exit 0, and no request sent.
  - A hello answered `hidden` gives empty stdout and exit 0 at once.
  - Server replies `allow` gives a PermissionRequest decision with `behavior: allow` and no `updatedInput`/`updatedPermissions`.
  - Server replies `deny` gives `behavior: deny` with a message.
  - Covers AE3. The server never replies gives empty stdout and exit 0 at the deadline. The test shortens the deadline through an env override.
  - The server closes mid-wait or replies garbage gives empty stdout and exit 0.
  - `AskUserQuestion` input never connects to the socket.
  - Malformed stdin JSON gives empty stdout and exit 0.
  - `event` mode writes a 0600 file holding at most four steps and never the Bash arguments.
  - `hooks.json` parses, and every command path uses `${CLAUDE_PLUGIN_ROOT}`.
- **Verification:** after installing the plugin, a real Claude Code session on omarchy-max produces a request in Island, and the live-check results are written in the PR.

### U4. Permission card and wiring

- **Goal:** The owner sees pending prompts in the pill and answers them from the card.
- **Requirements:** R1, R3, R17, R18; KTD10.
- **Dependencies:** U3.
- **Files:** `PermissionView.qml`, `Island.qml`, `Settings.js`, `SettingsPage.qml`, `Agents.js`, `README.md`, `tests/test_island_permission.py`, `tests/test_island_settings.py`, `tests/test_island_activity.py`.
- **Approach:**
  1. `Island.qml` declares `PermissionSource` gated on `settings.permissions` (default off) and pushes a `permission` activity (priority 95, "Allow?" ear text, count when more than one).
  2. A pending prompt changes the pill but never force-opens the card; the owner opens it with the normal hover. The card then shows `PermissionView` above the current page: tool, command or path, session folder, Deny, Allow (visually apart), and "1 of N".
  3. Each click sends the displayed request id, `act("permission", id, behavior)`, routed to `respond`. Clicks are ignored for about 400 ms after the displayed request first renders or changes.
  4. Remove the "Approve/deny is not here" notes from `Agents.js` and the README.
- **Patterns to follow:** `AlertView.qml` for a takeover view, `act()` dispatch in `Island.qml`.
- **Test scenarios:**
  - Covers AE1. A pending request yields an activity with priority 95 that outranks dictation in `Activity.layout`.
  - Two pending requests yield one activity whose text carries the count.
  - The permissions setting defaults to false, and with it false no source is active and no activity appears.
  - Answering the last request removes the activity.
  - A click within the guard window after the displayed request changes does not call `respond`.
  - A pending request does not open the card by itself.
- **Verification:** on omarchy-max, Deny and Allow from the card each resolve a real prompt correctly, and the hover contract still opens and closes the card as before.

### U5. Claude step feed

- **Goal:** The Agents page shows each live Claude session's recent steps.
- **Requirements:** R5, R6, R18; KTD7.
- **Dependencies:** U3.
- **Files:** `Steps.js`, `bin/island-agents`, `Agents.js`, `AgentsPage.qml`, `Settings.js`, `SettingsPage.qml`, `docs/data-lifecycle.json`, `tests/test_island_steps.py`, `tests/test_island_agents.py`, `tests/test_island_settings.py`.
- **Approach:**
  1. `Steps.js` maps tool events to verbs and targets: Edit/Write become "Edits <basename>", Bash becomes "Runs <program>" (KTD7 extraction rule), WebFetch becomes "Reads <host>", Grep/Glob become "Searches". It also keeps a ring buffer of four.
  2. `island-agents` joins step files to live Claude rows (KTD7) and adds a `steps` field.
  3. `AgentsPage.qml` shows the newest step on each tile and up to four in the expanded row.
  4. A `steps` setting (default on) hides step lines when off.
- **Patterns to follow:** `island-agents` privacy line (it reads only pid/name/cwd/kind/status), the `test_island_agents.py` fixture style.
- **Test scenarios:**
  - An Edit event on `/a/b/Island.qml` yields "Edits Island.qml".
  - A Bash event `cd x && curl -H "Authorization: Bearer abc" …` yields "Runs curl" with no header text anywhere in the output.
  - The fifth step evicts the oldest.
  - `API_KEY=sk-secret python x.py`, `sudo -u u curl …` and `env A=b cmd` yield "Runs python", "Runs curl" and "Runs cmd", with no other token in the output.
  - A first word failing the name pattern yields "Runs a command".
  - A step file whose `sessionId` matches no live Claude row is ignored and does not appear in rows.
  - The `sessionId` used for the join never appears in helper output.
  - With the steps setting off, rows carry no step lines.
  - A step file with unexpected fields passes through only the known fields.
- **Verification:** a live Claude session's Agents tile updates within one poll as it edits and runs commands.

### U6. Reminder countdown

- **Goal:** Pending `omarchy-reminder` timers count down in Island.
- **Requirements:** R7, R8, R17, R18; KTD8, KTD10.
- **Dependencies:** U1.
- **Files:** `Reminder.js`, `ReminderSource.qml`, `bin/island-probe`, `Island.qml`, `Settings.js`, `docs/data-lifecycle.json`, `tests/test_island_reminder.py`, `tests/test_island_probe.py`, `tests/test_island_settings.py`.
- **Approach:**
  1. Add `omarchy-reminder` to the probe's `TOOLS` list.
  2. `Reminder.js` parses `show --json` and picks the earliest `at`. It formats ear text (`4:59`, `12m`) and card text, and builds a priority-60 activity with `until` just past `at`.
  3. `ReminderSource.qml` wraps `PollSource` with the KTD8 schedule.
- **Patterns to follow:** `Timer.js` end-time model, `PollSource.qml`.
- **Test scenarios:**
  - Sample JSON with two reminders picks the earlier one.
  - `remainingSeconds` 299 yields `4:59`, and 720 yields `12m`.
  - An empty `reminders` array or malformed JSON yields no activity.
  - A reminder whose `at` is past yields an ended activity.
  - An empty label falls back to the default text.
- **Verification:** `omarchy-reminder 2` on omarchy-max shows a countdown that ends on its own when the timer fires.

### U7. Live-activity contract and CLI

- **Goal:** The owner's scripts can post bounded live activities.
- **Requirements:** R15, R16, R17, R18; KTD10, KTD11.
- **Dependencies:** U1.
- **Files:** `bin/island-live`, `External.js`, `ExternalSource.qml`, `LIVE.md`, `README.md`, `Island.qml`, `Settings.js`, `docs/data-lifecycle.json`, `tests/test_island_external.py`, `tests/test_island_live_cli.py`, `tests/test_island_activity.py`.
- **Approach:**
  1. `island-live set <id> --text … [--card …] [--glyph <name>] [--priority critical|live|timed|info] [--progress 0..1] [--ttl secs]`, `drop <id>`, `list`. The id must match `^[a-z0-9._-]{1,40}$`, and there are at most 8 entries.
  2. `External.js` validates entries, clamps text and maps them to activity objects (KTD10, KTD11).
  3. `ExternalSource.qml` polls a small reader (the `list` subcommand) and concatenates results into `activities`.
  4. `LIVE.md` is the contract table. The README gets a short Scripting section.
- **Patterns to follow:** `More.transferActivities` concatenation, the `island-transfers` scandir style with `follow_symlinks=False`.
- **Test scenarios:**
  - Covers AE5. Priority `critical` maps to 45 and ranks below agent attention and dictation.
  - An entry past its TTL is excluded, and a TTL over 3600 is clamped to 3600.
  - An unknown glyph name falls back to the default glyph.
  - An entry carrying an `open`, argv or URL field has that field ignored.
  - A bad id is rejected with a non-zero CLI exit and no file written.
  - A ninth entry is rejected.
  - A written file has mode 0600 and the directory 0700. A symlinked entry is ignored.
- **Verification:** a shell loop posting progress shows in the pill, then disappears after `drop` or TTL.

### U8. File shelf

- **Goal:** Files dropped on Island are kept briefly and acted on from a page.
- **Requirements:** R9, R10, R17, R18; KTD12.
- **Dependencies:** U1.
- **Files:** `Shelf.js`, `ShelfSource.qml`, `ShelfPage.qml`, `IslandWindow.qml`, `Pages.js`, `Island.qml`, `Settings.js`, `docs/data-lifecycle.json`, `tests/test_island_shelf.py`, `tests/test_island_hover.py`, `tests/test_island_pages.py`.
- **Approach:**
  1. Live-check `DropArea` on the layer-shell window and drag-out from the card. Record the results.
  2. `Shelf.js` handles URI parsing (percent-decoding, `file://host/` form, non-file rejection), dedupe, the cap of 30 and the 1 h expiry.
  3. Drops push the KTD12 alerts.
  4. `ShelfPage.qml` is registered in `Pages.js`: available while the shelf setting is on, live (eligible for a chip) only while items exist, otherwise in the More list. Empty, it shows "Drop files on the island".
  5. A `cardOnly` "N on shelf" activity is added.
- **Patterns to follow:** `ShotsPage.qml` (list plus `xdg-open`), `Hover.js` event model and its tests.
- **Test scenarios:**
  - `file:///home/u/My%20File.pdf` parses to `/home/u/My File.pdf`.
  - An `https:` URI or relative path is rejected.
  - Dropping the same file twice keeps one item.
  - A 31st item evicts the oldest.
  - An item older than one hour is pruned on the next tick.
  - A file drag over the closed pill leaves the hover state unchanged (existing hover tests still pass).
  - The Shelf page is live only while items exist, and the six-chip cap holds with Shelf and Inbox both live.
  - The shelf activity is `cardOnly` and never occupies a pill slot.
- **Verification:** dragging a file from the file manager onto the pill adds it, and each action works on omarchy-max.

### U9. Opt-in notification inbox

- **Goal:** With the owner's opt-in, Island owns notifications with an inbox, focus mode and digests.
- **Requirements:** R11, R12, R13, R14, R17, R18; KTD9, KTD10.
- **Dependencies:** U1.
- **Files:** `Notifs.js`, `NotifServer.qml`, `InboxPage.qml`, `Dnd.js`, `DndSource.qml`, `More.js`, `Pages.js`, `Island.qml`, `Settings.js`, `SettingsPage.qml`, `docs/data-lifecycle.json`, `tests/test_island_notifs.py`, `tests/test_island_dnd.py`, `tests/test_island_pages.py`, `tests/test_island_settings.py`.
- **Approach:**
  1. Live-check `NotificationServer` registration and release when its Loader toggles, while Omarchy's service is disabled through `omarchy plugin disable omarchy.notifications`. Re-enable it afterwards exactly as found.
  2. `Notifs.js` normalizes payloads, dedupes by id and `replaces_id`, trims to 100, runs the focus gate (urgent passes), and builds the focus-end digest: one entry per app with its count and up to three titles.
  3. `NotifServer.qml` is the gated Loader (KTD9). It persists the inbox and the quiet flag.
  4. `Dnd.js` and `DndSource.qml` read Island's quiet flag when Island owns notifications. `More.notificationCenterAvailable` hides the Omarchy centre in that state.
  5. `SettingsPage.qml` shows the state (Omarchy owns / waiting / Island owns / nobody owns, the last with a warning) and the exact disable or enable command as text.
  6. Banners use the existing `Alert.js` duration; clicking one opens the Inbox page. A default-action control appears only when the notification declares one.
  7. The Inbox page is available while the gate is open and live while unread items exist. It carries the focus toggle and an "N held" count while focus holds notifications. Empty, it shows "No notifications".
- **Execution note:** Start from the ownership table in the High-Level Technical Design. Test the gate conditions before any server wiring.
- **Patterns to follow:** `Dnd.available`, `Alert.js` banner timing, `Fullscreen.js` for focus auto-on.
- **Test scenarios:**
  - Covers AE4. Inbox on with `omarchy.notifications` enabled means the gate is closed and no server loads.
  - Inbox on with Omarchy disabled means the gate is open.
  - Inbox off with Omarchy disabled means the gate is closed and the state reads "nobody owns".
  - A notification with `replaces_id` updates in place.
  - The 101st notification evicts the oldest.
  - In focus mode a normal notification is held and an urgent one passes.
  - Ending focus with four held notifications from one app yields one digest entry listing them.
  - HTML markup in a body is stripped to plain text.
  - The inbox file is written with mode 0600.
  - While focus holds three notifications, the inbox reports "3 held".
  - The banner activity has priority 85 and ranks below permission and dictation.
- **Verification:** on omarchy-max, after the owner disables Omarchy's service, `notify-send` lands in the Island inbox. Re-enabling Omarchy returns delivery to it with no duplicates.

### U10. Priority table, docs and 0.6.0 release

- **Goal:** All new activities rank per KTD10, docs match behavior, and 0.6.0 ships through the publish path.
- **Requirements:** R17, R19, R20.
- **Dependencies:** U4–U9.
- **Files:** `tests/test_island_activity.py`, `manifest.json`, `README.md`, `docs/reviews/io.github.duketopceo.island.md`, `catalog.json`.
- **Approach:**
  1. Add a table-driven test over the full KTD10 order through `Activity.layout`.
  2. Bump the manifest and catalog to 0.6.0.
  3. Update the README feature list and the scorecard review block.
  4. Publish the mirror with `scripts/publish.sh`.
- **Patterns to follow:** existing `test_island_activity.py` stdin-fed cases, the `check-scorecard.py` block format.
- **Test scenarios:**
  - Each pair in the KTD10 order resolves with the higher priority first.
  - With permission, dictation and a reminder all live, the compact pill shows permission plus one second item.
  - `cardOnly` shelf activity never appears in pill slots.
- **Verification:** CI is green on `main`. The mirror shows 0.6.0 with a README whose test claim names the umbrella tests.

### U11. Screenshots and homeindex housekeeping

- **Goal:** screenshots is dropped and homeindex survives as a guarded menu script.
- **Requirements:** R21, R22.
- **Dependencies:** none.
- **Files:** `machine/bin/homeindex` (moved from `plugins/lukedaduke.homeindex/bin/homeindex` on `feat/home-index-plugins`), `tests/test_homeindex.py`, `machine/README.md`.
- **Approach:**
  1. Move the homeindex script to `machine/bin/`.
  2. Wrap every subprocess call so a missing `home-index-audit`, `notify-send` or `xdg-open`, and either timeout, produces a notify or a stderr line instead of a traceback.
  3. Document the Omarchy menu entry the owner adds. The exact menu extension point is looked up during implementation.
  4. Close `feat/home-index-plugins` without merging, with a comment recording both decisions: screenshots dropped (Omarchy's capture covers it), homeindex moved to `machine/bin/`. The copies on `feat/nordvpn-widget` go away when that branch rebases.
- **Patterns to follow:** `bin/island-agents` `run()`/`which()` guarded calls.
- **Test scenarios:**
  - A missing `home-index-audit` on PATH exits 0 with a message and no traceback.
  - The audit subprocess timing out exits 0 with a timeout message.
  - `open` with a missing lane folder reports it instead of failing.
- **Verification:** the script runs from the Omarchy menu on omarchy-max, and no `lukedaduke.screenshots` or `lukedaduke.homeindex` plugin directory exists on `main`.

---

## System-Wide Impact

- **Claude Code sessions:** the PermissionRequest hook sits on every prompt. Its failure mode must be "as if absent" (R2), and the async event hooks add at most a few milliseconds per tool call.
- **Omarchy notification stack:** with the inbox opted in, Omarchy's `notifications` IPC target and its keybinds are dark, and Omarchy's history stops growing. The Settings page says so.
- **Data lifecycle:** six new `docs/data-lifecycle.json` entries (table above). CI rejects the change without them.
- **Mirror readers:** after U1, the mirror tracks `main` through subtree splits instead of manual copies.

---

## Risks & Dependencies

| Risk | Mitigation |
|---|---|
| `SocketServer` or `NotificationServer` behaves differently on Quickshell 0.3.x than assumed | Live checks open U2 and U9. Without a working socket, permissions do not ship (KTD5); the inbox ships only after release and re-registration are proven. |
| Claude Code treats a silent hook exit differently from the docs' generic rule | U3 live check before U4. If silence does not fall through, stop U4 and return the decision to the owner; the helper's bounded deadline (KTD5) does not change. |
| Two notification servers race when the owner flips Omarchy back on | The Loader unloads on the `disabledPlugins` change before Omarchy's service starts. U9 verifies there are no duplicates. |
| Hook plugin install drifts from `agents sync` | U3 checks the plugin survives a sync. If not, the README records the `agents.json` entry that keeps it. A dropped hook fails open to the terminal. |
| Stacked PRs strand when a parent merges first | Retarget each child to `main` before merging its parent (KTD1). |

---

## Verification Contract

| Gate | Command | Applies to |
|---|---|---|
| Unit and helper tests | `pytest tests/ -q` | every unit |
| Manifests | `python scripts/validate-manifests.py` | U1, U10 |
| Plugin contract | `python scripts/check-plugin-contract.py` | every unit adding QML or `bin/` helpers |
| Data lifecycle | `python scripts/check-data-lifecycle.py` | U2, U5, U6, U7, U8, U9 |
| QML syntax | `REQUIRE_QMLLINT=1 python scripts/check-qml-syntax.py` | every unit adding QML |
| Release readiness | `python scripts/check-release-readiness.py` | U1, U10 |
| Scorecard | `python scripts/check-scorecard.py` | U10 |
| Shared sync | `python scripts/sync-shared.py --check` | every unit |
| Lint | `ruff check --select E9,F63,F7,F82 scripts shared tests plugins` plus extensionless helpers | every unit adding Python |
| Live check | owner-visible behavior on omarchy-max as listed in each unit's Verification | U2–U9, U11 |

Check each command's exit code on its own. Never judge from piped output.

---

## Definition of Done

- Every unit's Verification holds, and its tests run in CI.
- Every live check named in U2, U3, U8 and U9 is recorded in its PR with the observed behavior.
- No rival source text appears in the diff.
- `main` carries 0.6.0, and the mirror is published from it.
- Settings toggles exist for all six features, with permissions and inbox off by default.
- Dead-end code from abandoned approaches is removed, not left behind a flag.
