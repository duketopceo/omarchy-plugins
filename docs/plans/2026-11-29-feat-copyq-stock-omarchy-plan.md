---
title: CopyQ Plugin to Stock Omarchy - Plan
type: feat
date: 2026-11-29
artifact_contract: ce-unified-plan/v1
artifact_readiness: implementation-ready
product_contract_source: ce-plan-bootstrap
execution: code
---

# CopyQ Plugin to Stock Omarchy - Plan

## Goal Capsule

- **Objective:** Raise `lukedaduke.copyq` to the bar where `omacom/omarchy` takes it into stock — accurate (no wrong-row actions, full-text search), fast (sub-300ms reloads, zero perceived open latency), expandable (new row types and actions without touching `main()`), and clean (empty states, honest key hints) — then ship it: publish the standalone `duketopceo/omarchy-copyq` repo (currently empty), list on the official plugin marketplace, and open the upstream path to `omacom/omarchy` per its contribute contract (Discussion first, PR from a fork).
- **Authority:** This plan. `docs/UPSTREAM.md` (publish/submit mechanics), `docs/PLUGIN_CONTRACT.md`, upstream `omacom/omarchy` `default/agents/skills/omarchy-contribute/SKILL.md` (bugs to issues, suggestions to Discussions, PRs from forks, agent-authorship signature required). Session-settled decisions stay as written.
- **Execution profile:** Feature branches off `main` in this worktree; helper tests first (`tests/test_copyq.py`); upstream PR opens only after the Discussion gate. Prior plan `2026-11-11-0258-feat-copyq-omarchy-overlay-plan.md` is superseded for roadmap purposes, not for its shipped work.
- **Stop conditions:** No changes to the packaged Omarchy tree (`/usr/share/omarchy/`). No CopyQ fork or patch. No PR to `omacom/omarchy` without user approval of title and body (upstream contribute rule 2, and our own). No secrets, history dumps, or machine paths in any upstream artifact.

---

## Product Contract

### Summary

`lukedaduke.copyq` today is a good local picker (v0.3.0 on `fix/copyq-one-window`): centered overlay, pins, image thumbnails, hot-key vault, silent `copyq next`. To be stock-Omarchy material it must survive strangers' machines, theme variants, and maintainer review. Three things gate that: (1) correctness and polish defects found in code review of the live plugin; (2) the standalone publish path has never actually run — `duketopceo/omarchy-copyq` is an empty repo, so the plugin cannot be installed or listed today; (3) upstream has its own intake contract and a competing built-in (`omarchy.clipboard`) that already handles i18n, password-manager hints, and JSON history without external deps.

### Problem Frame

An upstream maintainer will not merge a third-party clipboard plugin that (a) requires a new package dependency, (b) duplicates `omarchy.clipboard`, or (c) carries correctness bugs a reviewer can find in one read. Stock inclusion is therefore earned in stages: publish → marketplace → adoption/evidence → upstream proposal with a mergeable shape. Two upstream shapes exist (KTD1); the Discussion gate decides between them, and neither requires upstream to drop its existing clipboard.

### Key Decisions

- KD1. One history owner stays CopyQ; the overlay stays the surface. (session-settled, carried from the 2026-11-11 plan — chosen over porting features into `omarchy.clipboard`'s JSON store as the *primary* product; porting becomes a possible upstream *PR shape* in KTD1, not a change to this plugin's backend.) Governs R1, R9.
- KD2. Activation and deletion identify rows by content fingerprint, not index. (new — index races let a concurrent clipboard event retarget Enter/Delete at the wrong row; that is unshippable for stock.) Governs R2.
- KD3. Search matches full item text; the 160-char preview is display-only. (new — Paste.app and Maccy both search full content; truncated-preview search silently fails the user.) Governs R3.
- KD4. Upstream goes through Discussion → PR in the shape the maintainer prefers: (a) an optional built-in `omarchy.*` plugin gated on copyq presence, or (b) feature ports into `omarchy.clipboard`. Direct core PR without maintainer alignment is a wasted write. (new.) Governs R10–R13.
- KD5. Every mergeable claim carries evidence: benchmark numbers for reload latency, test output, screen captures of the overlay under two themes. (new — mirrors upstream's own review culture.) Governs R11.

### Requirements

**Accuracy**

- R1. CopyQ remains the only history owner; `omarchy.clipboard` stays disabled where this plugin is active.
- R2. Enter, Shift+Enter, Delete, and pin/unpin act on the exact row the user saw — verified by a content fingerprint carried from list → activate/remove, with re-locate-by-content fallback when the stored index has shifted.
- R3. The overlay filter matches against full clip text (bounded per item), not only the 160-char preview.
- R4. Paste attempts verify the clipboard changed; when `copyq paste` is ignored by the surface, fall back to `wtype` before giving up, and surface the failure visibly rather than silently selecting.
- R5. Row deletion requires an explicit combination (e.g. Ctrl+Del or Shift+Backspace); typing in the search field can never delete a row.

**Speed**

- R6. A full 80-row reload completes in under 300ms on omarchy-max (aarch64), including image thumbnail writes; image reads run with bounded parallelism or inside one eval payload.
- R7. Opening the overlay renders the last-known list immediately and refreshes asynchronously (`keepLoaded` is already true); perceived open latency is zero.

**Expandable**

- R8. `copyq-list.py` is refactored behind a row-provider contract (`emit() -> list[dict]`) so pins, clips, hot-vault, and future providers (files, URLs) are registered, not inline in `main()`; new providers need no overlay changes.

**Clean / polish**

- R9. Empty history, no-match filter, missing daemon, and vault-unavailable each render a distinct empty state — never a blank list.
- R10. Key hints in the footer match actual bindings, including delete-with-modifier and right-click pin/unpin; image thumbnails clip to row bounds; `cursorActive` and other dead-mode residue are renamed to what they are.

**Upstream**

- R11. `duketopceo/omarchy-copyq` contains a self-contained installable plugin (`manifest.json` at root) published via `scripts/publish.sh`, passes `omarchy plugin validate`, and is submitted to `omacom/omarchy-plugin-marketplace`.
- R12. An upstream Discussion on `omacom/omarchy` proposes stock inclusion with evidence (metrics, captures, tests) and asks the maintainer to pick the mergeable shape (KD4).
- R13. One upstream PR lands the approved shape: either `shell/plugins/copyq` as an opt-in `omarchy.*` plugin gated on a `copyq` binary check, or feature ports into `shell/plugins/clipboard` chosen from this work (pins, full-text search, empty states, vault-style secret handling).

### Actors

- A1. The person at the keyboard on an Omarchy machine.
- A2. The CopyQ daemon (history store, MCP).
- A3. The Omarchy shell (summon/hide contract).
- A4. The `omacom/omarchy` maintainer and reviewers.
- A5. `omarchy plugin add` consumers installing from the standalone repo.

### Key Flows

- F1. Activate under clipboard churn
  - **Trigger:** A1 opens the overlay, a background copy lands, A1 presses Enter on the third row.
  - **Steps:** The stored fingerprint re-locates the intended clip by content; if it moved, activate follows it; if it vanished, the row reports gone instead of pasting a different clip. **Outcome:** The clip A1 saw is what pastes or is reported missing.

- F2. Cold-open with images
  - **Trigger:** A1 presses SUPER+CTRL+V after taking three screenshots.
  - **Steps:** Last-known rows render instantly; the reload fetch runs image reads bounded-parallel; the model swaps when the payload lands. **Outcome:** Under 300ms to fresh rows, zero perceived open latency.

- F3. Upstream intake
  - **Trigger:** Plugin is published, validated, and marketplace-listed.
  - **Steps:** Discussion opened on `omacom/omarchy` per its contribute contract; maintainer picks a shape; PR opens from a fork of `omacom/omarchy` (or `omacom/omarchy-mac` for the aarch64 port) implementing it. **Outcome:** An upstream artifact exists for review, in the maintainer's preferred shape.

### Acceptance Examples

- AE1. Type a 200-char clip, copy something else, open overlay, filter on text past char 160 → row found (R3).
- AE2. Open overlay, trigger a background copy, press Enter on a middle row → the intended clip pastes, not the shifted one (R2, F1).
- AE3. Filter a nonsense string → "No matches" state renders, not a blank list (R9).
- AE4. `scripts/check-release-readiness.py` and `omarchy plugin validate` pass on the standalone repo checkout (R11).

### Explicit Non-Goals

- Replacing or restyling CopyQ's Qt main window or tray.
- Clipboard-sync across machines (no CopyQ sync layer exists).
- Paste Actions submenu (Ctrl+.), color tools, annotate — still deferred from the prior plan's non-goals; revisit only after upstream feedback.
- Making `omarchy.clipboard` disappear for users who don't install CopyQ.

---

## Planning Contract

### Key Technical Decisions

- KTD1. **Upstream shape is decided by the maintainer, not pre-committed.** Option (a): `shell/plugins/copyq` added to `omacom/omarchy` as an optional `omarchy.*` plugin whose manifest/code no-ops cleanly when `copyq` is absent — no new package dependency. Option (b): port features into `omarchy.clipboard` (pins, full-text search, empty states, secret-vault analog on its JSON store). Option (b) is the likeliest merge; option (a) preserves the most of this plugin. Prepare both shapes' materials; build whichever the maintainer picks.
- KTD2. **Content fingerprint = sha256 of the exact payload the helper read** (full text for text rows; mime+bytes-hash for image rows), computed in the eval dump or the provider, carried as `fp` on each entry. `copyq-activate.sh`/`copyq-remove.sh` gain `--fp`; when `read` at the stored index disagrees, a bounded eval scans the tab for the fingerprint before acting. Scan is capped (e.g. 500 rows) — a miss is a reported error, not a wrong action.
- KTD3. **Full text travels in the dump, capped ~4KB per item.** The eval already truncates display previews; stop truncating the payload `text` field at 160. Dump byte cap rises accordingly; oversized items degrade to preview-only search without failing the load.
- KTD4. **Row-provider registry in `copyq-list.py`:** providers = `[hot, pins, clips]`, each emitting the same entry dict shape (`index`, `tab`, `type`, `preview`, `text`, `fp`, `previewPath`, provider-specific extras). `main()` becomes merge → harvest → emit. New row types add a file and a registry line.
- KTD5. **Warm-start contract:** `open()` renders cached entries synchronously then calls `reloadList()`; `applyListPayload` swaps the model without clearing first so selection and scroll survive the refresh.
- KTD6. **Paste verification:** after `copyq paste`, helper reads the target window's clipboard state back (or verifies CopyQ's top row changed); on failure retry via `wtype` once, then report `paste_ignored` so the overlay can show it on next open. The fixed `sleep 0.08` becomes a bounded wait loop where a better signal exists; keep the sleep where none does.

### Assumptions

- A-S1. Omarchy main (`omacom/omarchy`, branch `quattro`) keeps the same plugin manifest schema (`schemaVersion: 1`) — verified against its `shell/plugins/clipboard/manifest.json` today.
- A-S2. Upstream takes PRs from forks and requires suggestions to route through Discussions first — from its shipped `omarchy-contribute` skill.
- A-S3. `copyq` is not in Omarchy's default package set; any core inclusion must be opt-in or the maintainer absorbs the dep.
- A-S4. aarch64 (`omarchy-max`) is dev/verification hardware; upstream PRs get x86_64 evidence via CI or a second machine — marketplace CI matrix already supplies both.

### Sequencing and Dependencies

U1 (hygiene/publish) precedes everything — the standalone repo is empty and no downstream audience exists until it lands. U2–U5 are independent of each other and can run in parallel lanes or sequentially; each is a separate PR to keep diffs reviewable. U6 gates on U1–U5 done (marketplace submission of a broken plugin is worse than none). U7 gates on U6 plus maintainer answer.

---

## Implementation Units

### U1. Publish foundation: repo hygiene, version sync, first subtree push

**Files:** `plugins/lukedaduke.copyq/` (all), `catalog.json`, `scripts/publish.sh` (no changes expected — use it), `.gitignore`

- Bump `catalog.json` `lukedaduke.copyq` version 0.2.0 → match manifest (0.3.0); add a release-readiness rule if catalog/manifest drift isn't already caught.
- Purge `__pycache__`/pyc from the live install dir (`~/.config/omarchy/plugins/lukedaduke.copyq/bin/__pycache__` carries mixed cpython-313/314 bytecode); confirm `.gitignore` coverage and that `--copy` installs exclude them (UPSTREAM.md says they do — verify).
- Untrack/ignore `.cursor/` in this worktree.
- Land `fix/copyq-one-window` (open PR #85, plus the unrelated `wip(notch)` backup commit extracted or dropped — do not let a notch WIP ride a copyq release).
- Run `python3 scripts/check-release-readiness.py`, then `scripts/publish.sh lukedaduke.copyq` — first real publish to `duketopceo/omarchy-copyq` (empty today; dry-run deletion guard passes trivially since remote has nothing).
- Validate the standalone checkout: `omarchy plugin validate <dir>`.

**Tests:** release-readiness gate output clean; validate output clean; `uv run --with pytest pytest -q tests/test_copyq.py` stays green.

**Scenarios:**
1. Standalone repo after publish has `manifest.json` at root, README, LICENSE, Overlay.qml, bin/ helpers, no `__pycache__`.
2. `omarchy plugin add https://github.com/duketopceo/omarchy-copyq` on a clean profile installs and summons.

### U2. Accuracy: content-addressed activation, full-text search, paste verification, safe delete

**Files:** `plugins/lukedaduke.copyq/bin/copyq-list.py`, `plugins/lukedaduke.copyq/bin/copyq-activate.sh`, `plugins/lukedaduke.copyq/bin/copyq-remove.sh`, `plugins/lukedaduke.copyq/bin/copyq-pin.sh`, `plugins/lukedaduke.copyq/Overlay.qml`, `tests/test_copyq.py`

- Emit `fp` (KTD2) and uncapped-ish `text` (KTD3) from the eval dump for every entry.
- `copyq-activate.sh` / `copyq-remove.sh`: accept `--fp`; read-back verify at stored index, bounded re-locate by content, act or report `not_found`.
- `copyq-pin.sh`: same fingerprint path for pin/unpin source rows.
- Overlay: pass `fp` on all mutations; filter on full `text` (display stays `preview`); move row-delete behind explicit modifier and update the footer hint; show `not_found` as a transient status row.
- Paste verify + `wtype` fallback + failure surfacing (KTD6).

**Tests:** extend `tests/test_copyq.py` with a fake `COPYQ_BIN` — assert: shifted-index activate follows content, vanished-item returns not_found, delete requires modifier path, full-text beyond char 160 matches, paste fallback invoked on copyq-paste failure.

**Scenarios:**
1. Insert a row at index 0 after list; Enter on row 5 still pastes the same clip the user saw.
2. Delete between list and remove → `not_found`, nothing else touched.
3. Filter matches text past the 160-char preview.
4. Simulated `copyq paste` no-op → wtype path attempted, failure surfaced.

### U3. Speed: parallel image previews, warm-start, preview cache

**Files:** `plugins/lukedaduke.copyq/bin/copyq-list.py`, `plugins/lukedaduke.copyq/Overlay.qml`

- Bounded ThreadPoolExecutor (4 workers) over `_write_image_preview` calls, or single eval returning images — pick after a quick bench on omarchy-max; keep per-image byte caps either way.
- Key preview files by content hash (`preview-<fp>.<ext>`); skip rewrite when file exists; drop `cache: false` on the Image delegate once names are content-addressed.
- KTD5 warm-start: keep `entries` across opens, render-then-refresh.
- Add a `--bench` flag or script timing the full list path; record numbers for the upstream evidence pack (KD5).

**Tests:** timing assertion in tests is flaky-prone — use the bench script manually and assert only correctness (each image row gets exactly one preview path, dedup stable across runs).

**Scenarios:**
1. 3 image rows: reload <300ms on omarchy-max, measured.
2. Second summon shows prior rows instantly, then refreshes.
3. Re-summon after no changes writes zero preview files.

### U4. Expandable: provider registry, settings surface

**Files:** `plugins/lukedaduke.copyq/bin/copyq-list.py` (split providers into `bin/providers/` or one module section), `plugins/lukedaduke.copyq/manifest.json`, `plugins/lukedaduke.copyq/README.md`

- KTD4 registry; `hot`, `pins`, `clips` become registered providers; entry schema documented in AGENTS.md/README.
- Config surface: row limit, hot-vault on/off, TTL, pins tab name read from a small config file or manifest defaults — stop hardcoding `"80"` in `Overlay.qml` and `Pins` in three helpers.
- This is what makes the future actions submenu / file-row providers cheap; do not build those yet.

**Tests:** provider-contract unit tests (each provider emits the schema); config override tests.

**Scenarios:**
1. Adding a stub provider in tests yields a row in the merged payload with no `main()` changes.
2. Config-set row limit propagates to the eval LIMIT.

### U5. Clean/polish: states, hints, residue

**Files:** `plugins/lukedaduke.copyq/Overlay.qml`, `plugins/lukedaduke.copyq/README.md`

- Distinct empty states (R9): empty history, no match, daemon missing, vault unavailable.
- Footer truthfulness (R10): real bindings only; document right-click pin/unpin and the new delete combo.
- `clip: true` on thumbnail Image; `PreserveAspectCrop` overflow contained to rounded bounds.
- Rename `cursorActive` → what it now means (selection active); drop retired `mode:"cursor"` payload parsing only after confirming the old binding string still routes to `open` (README says back-compat is intentional — keep the comment, keep ignoring payload).
- Row index/total in status line already exists — keep.

**Tests:** QML can't be type-checked locally; visual verification on omarchy-max under two themes (per repo's visual-verification skill).

**Scenarios:**
1. Fresh profile, empty history → empty state, not blank.
2. Nonsense filter → no-match state.
3. CopyQ killed → daemon-missing state, no crash.

### U6. Marketplace + upstream proposal

**Files:** standalone `duketopceo/omarchy-copyq` repo; issue on `omacom/omarchy-plugin-marketplace`; Discussion on `omacom/omarchy`

- Submit marketplace listing per `docs/UPSTREAM.md` (issue body format in `.devin/skills/omarchy-marketplace-submission/`).
- Draft upstream Discussion: what it is, evidence pack (bench numbers, tests, captures under two themes, vault design), the two mergeable shapes (KTD1), explicit ask for maintainer preference. Show user exact title/body before filing; sign as machine-authored per upstream convention.

**Tests:** none — comms artifact. User approval gate.

### U7. Upstream PR (shape decided at U6 gate)

**Files:** fork of `omacom/omarchy` — either `shell/plugins/copyq/` (option a: copy KTD-validated plugin in, `omarchy.*` id, graceful no-op when `copyq` absent, no package dep) or `shell/plugins/clipboard/` + `capture.sh`/`persist.sh`/`sweep.sh` (option b: ports of pins, full-text search, empty states, secret-vault analog on the JSON store)

- Option (a): vendor the plugin as `omarchy.copyq`, add `copyq` presence gating, i18n strings via `Commons.I18n` (upstream i18n required — stock clipboard has `Translations`; ours has none — this is new work), upstream theming tokens already compatible via `qs.Commons`.
- Option (b): port R2/R3/R5/R9 features onto upstream's `entryKey`-based model — upstream already content-keys entries (`entryKey(entry)` exists), so the port is mostly pins + search depth + states.
- Either way: PR body with evidence pack, agent-authorship signature, link the Discussion.
- aarch64 note: Luke's daily machine is the omarchy-mac port; upstream x86_64 verification must come from CI/another machine — call it out in the PR.

**Tests:** whatever the target shape's test surface is; upstream `test/` harness for shell plugins if applicable.

---

## Verification Contract

- `uv run --with pytest pytest -q tests/test_copyq.py` — every helper change keeps/grows coverage (repo convention: helper tests first).
- `python3 scripts/check-release-readiness.py` — before every publish.
- `python3 scripts/validate-manifests.py` and `omarchy plugin validate` on the standalone checkout.
- `./scripts/install.sh --link` + live summon on omarchy-max for every overlay-visible change; two themes for polish work.
- Bench script output recorded for R6/R7 claims.
- Upstream-side: whatever `omacom/omarchy` test/validate commands apply to the landed shape.

## Definition of Done

- All R1–R13 requirements verified by their scenarios or a maintainer-visible artifact.
- `duketopceo/omarchy-copyq` installable via `omarchy plugin add`, validate-clean, marketplace issue open.
- Upstream Discussion answered and PR opened in the approved shape — merge itself is outside this plan's control; DoD is a reviewable upstream artifact, not a merge.
- No commits to packaged Omarchy tree, no CopyQ fork, no secrets in any artifact.

## Appendix

### Source materials (this session's code review of live v0.3.0)

- `plugins/lukedaduke.copyq/Overlay.qml` (553 LOC): index-based `activateSelected`/`removeSelected`, filter on truncated preview only, `listProc` single spawn with 9s watchdog, scrim+card layout, `cursorActive` residue.
- `bin/copyq-list.py` (376): single eval dump for Pins+&clipboard (good), serial per-image `read` spawns (slow), in-list harvest of secrets into vault (side-effectful but working), 160-char `text` truncation.
- `bin/copyq-activate.sh`, `copyq-pin.sh`, `copyq-remove.sh`: `timeout`-bounded `copyq` calls, index-only addressing.
- `bin/copyq_hotkeys.py` (437): Fernet vault under `$XDG_RUNTIME_DIR/lukedaduke.copyq/`, per-kind regexes, suppressed-fingerprint tombstones, `copy -` stdin for secret paste (never in argv — good), `purge_plaintext` on drop.

### Comparison baselines

- **Paste.app** (closed, $15, macOS): hotkey paste-at-cursor, iCloud sync, actions/transforms, full-content search, favorites. We lack sync + actions; we have vault + MCP.
- **Maccy** (MIT, macOS): content-addressed rows, plain-text paste, "type" paste for apps that block Cmd+V, ignore lists. Our index-race and blocked-paste gaps are where it beats us.
- **Stock `omarchy.clipboard`** (omacom/omarchy `quattro`): `entryKey` content addressing (already solves our R2 class), `x-kde-passwordManagerHint` → sensitive markers (analog to our vault), i18n, clear-history confirm, wl-paste capture. No pins, no secret vault, search prefix-bound like ours.
