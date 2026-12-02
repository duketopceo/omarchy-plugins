---
title: CopyQ Plugin to Stock Omarchy - Plan
type: feat
date: 2026-11-29
revised: 2026-12-02
artifact_contract: ce-unified-plan/v1
product_contract_source: ce-plan-bootstrap
execution: code
---

# CopyQ Plugin to Stock Omarchy - Plan

## Goal Capsule

- **Objective:** A person installs `lukedaduke.copyq` from its standalone repo and gets a clipboard picker that pastes what they saw, everywhere — including a multi-line block, which arrives intact as one paste instead of one message per line.
- **Means:** CopyQ stays the history owner and the overlay stays the surface; rows are content-addressed, and paste sends the focused app's real chord rather than typing text (KTD2, KTD7).
- **Authority:** This plan. `docs/UPSTREAM.md`, `docs/PLUGIN_CONTRACT.md`, upstream `omacom/omarchy`'s `omarchy-contribute` skill.
- **Execution profile:** Feature branches off `main` in this worktree; helper tests first in `tests/test_copyq.py`; upstream artifacts are drafted only, and filed by the user.
- **Stop conditions:** No changes to the packaged Omarchy tree (`/usr/share/omarchy/`). No CopyQ fork or patch. No marketplace issue or upstream PR without user approval of title and body. No secrets or machine paths in any upstream artifact.
- **Who ships it:** `ce-work` implements and publishes; the user files the U6 artifacts and merges.

---

## Product Contract

### Summary

`lukedaduke.copyq` is a centred clipboard picker over stock CopyQ: pins, image thumbnails, and a short-lived encrypted vault for API-key-shaped clips. Most of the bar is already met — content-addressed rows, full-text search, the provider registry, and a published standalone repo all exist. What remains is a paste defect that is fixed in the umbrella but **not yet published**, a measured performance gap in the always-on dump, and the outward-facing submission work.

### Problem Frame

A multi-line clipboard block pasted from the picker arrived in a chat as one message per line. The cause is in the paste path: the fallback typed the clip, and typing turns every newline into a Return keypress. The umbrella tree carries the correction, but the published repo does not — so a person installing today still gets the defect.

### Key Decisions

- **KD1.** One history owner stays CopyQ; the overlay stays the surface. Governs R1, R9.
- **KD2.** Activation and deletion identify rows by content fingerprint, not index. Governs R2.
- **KD3.** Search matches full item text; the 160-character preview is display-only. Governs R3.
- **KD4.** Upstream goes through Discussion, then a PR in the shape the maintainer prefers. Governs R11, R12, R13.
- **KD5.** Every mergeable claim carries evidence: benchmark numbers, test output, captures under two themes. Governs R12.
- **KD6.** Paste is a key chord, never typed text. Governs R4. `(session-settled: user-directed — chosen over `wtype` typing the clip: typing turns every newline into a Return and submits multi-line clips line by line)`

### Requirements

**Accuracy**

- R1. CopyQ remains the only history owner; `omarchy.clipboard` stays disabled where this plugin is active.
- R2. Enter, Shift+Enter, Delete, and pin/unpin act on the exact row the user saw, verified by a content fingerprint carried from list to activate/remove, with re-locate-by-content fallback when the stored index has shifted.
- R3. The overlay filter matches against full clip text, bounded per item, not only the 160-character preview.
- R4. Paste sends the focused app's real paste chord and never types the clip. (per KD6)
- R5. Row deletion requires an explicit combination (`Ctrl+Del` or `Shift+Backspace`); typing in the search field can never delete a row.

**Delivery**

- R14. The published standalone repo carries the same helpers as the umbrella tree, so an `omarchy plugin add` install gets the corrected paste path. Every shipped gate in this plan is re-verified against that repo, not only the worktree.

**Speed**

- R6. A full 80-row reload completes in under 300ms on omarchy-max (aarch64), including image thumbnail writes, measured rather than asserted.
- R7. Opening the overlay renders the last-known list immediately and refreshes asynchronously; perceived open latency is zero.

**Expandable**

- R8. `copyq-list.py` keeps its row-provider contract, so new providers need no `main()` change.

**Clean / polish**

- R9. Empty history, no-match filter, missing daemon, and vault-unavailable each render a distinct empty state — never a blank list.
- R10. Footer key hints and README paste description match actual behaviour.

**Upstream**

- R11. `duketopceo/omarchy-copyq` contains a self-contained installable plugin published via `scripts/publish.sh`, passes `omarchy plugin validate`, and has a submission-ready marketplace listing whose body the user can file.
- R12. An upstream Discussion draft on `omacom/omarchy` proposes stock inclusion with evidence and asks the maintainer to pick the mergeable shape (KTD1).
- R13. One upstream PR lands the approved shape, after the Discussion returns an answer.

### Actors

- A1. The person at the keyboard.
- A2. The CopyQ daemon (history store, MCP).
- A3. The Omarchy shell (summon/hide contract, Hyprland key dispatch).
- A4. The `omacom/omarchy` maintainer and reviewers.
- A5. `omarchy plugin add` consumers.

### Key Flows

- F1. Activate under clipboard churn — A1 opens the overlay, a background copy lands, A1 presses Enter on a middle row; the fingerprint re-locates the clip A1 saw, or the row reports it gone.
- F2. Paste a multi-line clip — A1 selects a block containing newlines and presses Enter; the target app receives one paste, so the block arrives intact and is not submitted line by line.

### Acceptance Examples

- AE1. Copy a 200-plus character clip, copy something else, open the overlay, filter on text past character 160 → the row is found.
- AE2. Open the overlay, trigger a background copy, press Enter on a middle row → the intended clip pastes, not the shifted one.
- AE3. Filter a nonsense string → a no-match state renders, not a blank list.
- AE4. `scripts/check-release-readiness.py` and `omarchy plugin validate` pass on the standalone checkout.
- AE5. Copy a clip containing three newlines, summon, press Enter in a GUI text field and in `foot` → the block arrives as one paste in both, and no line is submitted separately.
- AE6. Clone `duketopceo/omarchy-copyq` at its published HEAD → `bin/copyq-paste.py` exists and no helper contains a `wtype` invocation with clip content.

### Scope Boundaries

- **Deferred to follow-up work:** reload under 300ms at 200 rows; a persisted cross-reboot thumbnail cache; `pasteApps` default entries beyond the empty map.
- **Externally blocked:** R13's upstream PR waits on a maintainer answer to the U6 Discussion. No implementation work starts until that answer exists.
- **Outside this product's identity:** replacing or restyling CopyQ's Qt main window or tray; clipboard sync across machines; a Paste Actions submenu, colour tools, or annotate; making `omarchy.clipboard` disappear for users who do not install CopyQ.

### Success Criteria

- AE5 holds in both a GUI field and a terminal.
- AE6 holds against a fresh clone, not the worktree.
- The R6 bench at 80 rows is reproduced in the PR body, not restated from this plan.

### Sources

Prior art that shaped the requirements: Paste.app (hotkey paste-at-cursor, full-content search, favourites — we lack sync and actions; we have the vault and MCP), Maccy (content-addressed rows, plain-text paste, "type" paste for apps that block the paste chord), and stock `omarchy.clipboard` (`entryKey` content addressing, `x-kde-passwordManagerHint` sensitive markers, i18n).

---

## Planning Contract

- KTD1. **Upstream shape is decided by the maintainer, not pre-committed.** Option (a) adds `shell/plugins/copyq` as an optional `omarchy.*` plugin that no-ops when `copyq` is absent; option (b) ports pins, full-text search, and empty states into `omarchy.clipboard`. Prepare both; build whichever is chosen.
- KTD2. **Content fingerprint is a hash of the exact payload the helper read** — FNV-1a over text, sha256 over image bytes — computed in the eval dump, carried as `fp` on each entry. `copyq-activate.sh` and `copyq-remove.sh` accept `--fp` and re-locate by content when the stored index disagrees. Shipped in `bin/copyq_fp.py` and `bin/copyq-locate.py`; extend the pattern, do not replace it.
- KTD3. **Full text travels in the dump, capped around 4KB per item.** Search and the hot-vault harvest both read that text: the overlay filters synchronously over `entry.text`, and `classify_secret` inspects it for key-shaped clips. Trimming it is not free and is not proposed here.
- KTD4. **Row-provider registry.** `PROVIDERS` in `bin/copyq-list.py` holds `_history_provider` and `_hot_provider`; each emits the same entry shape. New row types add a provider and a registry line.
- KTD5. **Warm-start contract.** `open()` renders cached `root.entries`, then `reloadList()`. `applyListPayload` clears and refills the display model, so cached rows stay visible during the refresh — that is what makes perceived open latency zero — while scroll position resets and selection survives only as a clamped index.
- KTD6. **Paste verification.** The overlay dismisses, then the helper sends a chord and treats a non-zero `copyq paste` as the trigger for it. No clipboard read-back: the chord itself is the signal.
- KTD7. **Paste is one helper that sends a chord for the focused app.** `bin/copyq-paste.py` defers by default to Omarchy's `o.universal_paste`, which resolves to `Ctrl+V`, or `Ctrl+Shift+V` on the `terminal` tag. Per-app overrides live in `pasteApps` in `~/.config/lukedaduke.copyq/config.json`, keyed by window class or `tag:<name>`, valued `universal`, an explicit chord, or `none`. Class beats tag, tag beats the default. (session-settled: user-directed — chosen over one global chord: terminals and TUIs need different chords, and the tag heuristic is wrong for some apps)
- KTD8. **Thumbnail bytes are fetched in one round-trip, not one spawn per image.** A per-image `copyq` read costs roughly 22-28ms and dominates reload latency when screenshots are on screen. Fetch every image in a single `copyq eval`, keeping the existing per-image byte cap. The dump stdout cap does not apply to that path, so image bytes write to files directly rather than travelling over stdout.

### Assumptions

- A-S1. `omacom/omarchy` keeps the plugin manifest schema (`schemaVersion: 1`).
- A-S2. Upstream takes PRs from forks and routes suggestions through Discussions first.
- A-S3. `copyq` is not in Omarchy's default package set, so any inclusion must be opt-in or absorbed.
- A-S4. aarch64 (`omarchy-max`) is the verification machine; upstream x86_64 evidence comes from CI.
- A-S5. `o.universal_paste` exists in the packaged Omarchy bindings (`/usr/share/omarchy/default/hypr/bindings/clipboard.lua`) and is not renamed upstream. If it is, default paste fails and returns non-zero.
- A-S6. Target applications honour bracketed paste or treat a paste as literal text. The chord fixes the typing class; it cannot control a target that maps embedded newlines to submits.

### Sequencing

U1 gates every other unit — it publishes the helpers the rest of the work depends on reaching users. U2 anchors the published tree; U3 is independent of U2 and of U4. U4 and U5 are shipped gates that must stay green. U6 is draft-only work. U7 is externally blocked and does not start.

### Product Contract preservation

Changed: R4 — paste fallback corrected from typing the clip to sending a chord; the visible-failure clause withdrawn because no unit implemented it, so it is no longer promised. R14 added for published-repo parity. R6 bound stated at 80 rows. KTD6 rewritten as chord dispatch; KTD9 withdrawn; KTD8 narrowed to batch fetch without a persisted cache. R10 extended to the README. AE6 added.

---

## Implementation Units

### U1. Publish the corrected helpers to the standalone repo

**Files:** `plugins/lukedaduke.copyq/bin/copyq-paste.py`, `plugins/lukedaduke.copyq/bin/copyq-activate.sh`, `scripts/publish.sh`, `catalog.json`, `plugins/lukedaduke.copyq/manifest.json`

**Goal.** R14 holds: the published repo carries the same binary as the worktree, so an install gets the chord paste and no typing fallback.

**Approach.** The umbrella is ahead of the published tree by three commits (`85ee7d6`, `49835eb`, `86e6413`) that added `bin/copyq-paste.py` and removed the `wtype` fallback from `bin/copyq-activate.sh`. Published HEAD `45577c8` still contains `wl-paste | wtype -d 3 -`. Run `python3 scripts/check-release-readiness.py`, then `scripts/publish.sh lukedaduke.copyq`, then verify against a fresh clone rather than the worktree. Bump the manifest version if the publish gate requires it and keep `catalog.json` in parity in the same commit.

**Test Scenarios.**
1. Fresh clone of `duketopceo/omarchy-copyq` at published HEAD → `bin/copyq-paste.py` exists and is executable.
2. Same clone → `rg 'wtype' bin/` returns no invocation that passes clip content to a typing helper.
3. `omarchy plugin validate` on the clone exits zero.
4. `manifest.json` and `catalog.json` report the same version.

### U2. Anchor the paste contract in the published tree and correct the docs

**Files:** `plugins/lukedaduke.copyq/README.md`, `plugins/lukedaduke.copyq/AGENTS.md`, `plugins/lukedaduke.copyq/bin/copyq-paste.py`, `tests/test_copyq.py`

**Goal.** R4 and R10 hold, and the documentation matches the shipped behaviour.

**Approach.** Two gaps remain after the code fix. First, `README.md:50` still advertises the old behaviour: "Paste is best-effort: `copyq paste` first, then a `wtype`/`wl-paste` fallback on surfaces that ignore it." Replace it with the chord-per-app statement and document `pasteApps`. Second, the runtime assertion that a clip never reaches a typing helper exists in `tests/test_copyq.py`, but nothing prevents a future edit from reintroducing one; add a static scan over `bin/` that fails if clip content can reach `wtype`. `AGENTS.md` already carries the rule; keep it as the citation the test references.

**Test Scenarios.**
1. `README.md` contains no `wtype` mention; it documents `pasteApps` with the three value forms.
2. A source scan over `bin/` asserts no helper pipes clipboard content into `wtype`.
3. A window class configured as `none` → `paste()` dispatches nothing and returns zero.
4. A window whose class is unknown and whose tags are empty → falls through to `universal`.
5. `copyq paste` exits non-zero → the chord helper runs exactly once.

### U3. Batch the thumbnail fetch and make the bench honest

**Files:** `plugins/lukedaduke.copyq/bin/copyq-list.py`, `tests/test_copyq.py`

**Goal.** R6 holds at 80 rows across repeated runs, measured by a bench whose row count is trustworthy.

**Approach.** Two defects. First, thumbnails cost one `copyq` spawn per image (measured 22-28ms each, seven images on screen); KTD8 replaces that with a single `copyq eval` that writes each image to its content-keyed preview file, bypassing the dump's stdout cap. Second, `--bench` currently ignores its argument: `_limit_from_argv` returns the default whenever `sys.argv[1] == "--bench"`, so `--bench 200` benchmarks 80 rows and a later check could report a false pass. Make `--bench` read the trailing integer, and have it report per-stage timings so the PR body can show which term moved. Keep the content-keyed preview file and the existing per-image cap.

**Test Scenarios.**
1. `--bench 200` loads 200 rows, not 80.
2. Seven image rows → exactly one `copyq` invocation fetches image bytes.
3. A warm preview cache and unchanged history → zero preview files are rewritten.
4. `--bench` at 80 rows reports under 300ms across three consecutive runs.
5. A filter string appearing only past character 160 in a clip → the row is found, proving the full-text path survived.

**Execution note.** Record the before and after numbers; the baseline measured 154-157ms at 80 rows, so the PR must show the improvement rather than re-assert the bound.

### U4. Expandable: provider registry contract

**Files:** `plugins/lukedaduke.copyq/bin/copyq-list.py`, `tests/test_copyq.py`

**Goal.** R8 holds and is tested, not merely present.

**Approach.** The registry exists with two providers, but no test asserts the contract, so a future provider can drift from the entry shape. Add a stub provider registered in tests and assert it appears in the merged payload with no `main()` change, plus a config-propagation test. Do not build the actions submenu or file-row providers.

**Test Scenarios.**
1. A stub provider registered in tests yields its row in the merged payload with no `main()` change.
2. A config `rowLimit` of 20 propagates to the eval `LIMIT`.

### U5. Clean and polish: states and hints

**Files:** `plugins/lukedaduke.copyq/Overlay.qml`

**Goal.** R9 and R10 hold.

**Approach.** Distinct empty states and footer hints are shipped. Update the footer hint only if U2 or U3 changes a binding. Keep the retired `mode:"cursor"` payload tolerance and its comment. This unit is a regression gate, not new work.

**Test expectation:** none — presentation only; verify by summon under two themes.

### U6. Marketplace listing and upstream Discussion drafts

**Files:** none in the repo; drafts produced in chat for the user's approval.

**Goal.** R11's listing body and R12's Discussion exist as approved drafts.

**Approach.** Draft both artifacts and stop. The marketplace body follows `docs/UPSTREAM.md` and names the standalone repo. The Discussion carries the evidence pack — the reproduced R6 bench, test output, two-theme captures, the vault design — and names both shapes from KTD1 with an explicit request for the maintainer's preference. Sign as machine-authored. Filing is a user action and is not part of this plan's done criteria.

**Test expectation:** none — communication artifacts; the approval gate is the check.

### U7. Upstream PR in the shape the maintainer picks — externally blocked

**Files:** fork of `omacom/omarchy`

**Goal.** R13 holds.

**Approach.** Do not start. R13 depends on a maintainer answer to the U6 Discussion, and the two candidate shapes need materially different work — option (a) requires new `Commons.I18n` strings this plugin does not have; option (b) ports pins, search depth, and states onto upstream's `entryKey` model. Building either before the answer is speculative. Recorded here so the ladder is complete; unblocked when the Discussion returns a shape.

**Test expectation:** none until unblocked.

---

## Verification Contract

- `uv run --with pytest --with cryptography pytest -q tests/test_copyq.py` — the `cryptography` extra is required by `copyq_hotkeys.py`'s Fernet import; without it 16 tests error.
- `python3 scripts/check-release-readiness.py` and `omarchy plugin validate plugins/lukedaduke.copyq` — before and after publish.
- `python3 plugins/lukedaduke.copyq/bin/copyq-list.py --bench 80` — three runs, median under 300ms (R6), with the argument actually honoured.
- Fresh clone of the published repo for AE6; the worktree is not evidence for R14.
- AE5 by hand in a GUI text field and in `foot`.

## Definition of Done

- R1–R14 verified by their scenarios or a maintainer-visible artifact.
- A fresh clone of the published repo passes AE6: `copyq-paste.py` present, no `wtype` clip path.
- The 80-row bench is reproduced in the PR body with before and after numbers against the 154-157ms baseline.
- Both U6 artifacts exist as approved drafts; the user has filed them or explicitly deferred them.
- No commits to the packaged Omarchy tree, no CopyQ fork, no secrets in any artifact.
- Abandoned experimental code from this pass is removed from the diff rather than left in.
