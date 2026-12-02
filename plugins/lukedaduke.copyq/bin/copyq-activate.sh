#!/usr/bin/env bash
# Activate (select + paste) or copy-only a CopyQ history row by index/tab.
# --fp makes the action content-addressed: the stored index is verified and,
# when clipboard churn shifted rows, re-located by fingerprint before act.
# Hot vault keys use --hot-id (decrypt + copy/paste via copyq_hotkeys.py).
set -euo pipefail

COPYQ="${COPYQ_BIN:-/usr/bin/copyq}"
MODE=paste
INDEX=""
TAB=""
FP=""
HOT_ID=""
TIMEOUT_SECS=3
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

while (($# > 0)); do
  case "$1" in
    --copy-only) MODE=copy; shift ;;
    --index)
      INDEX="${2:-}"
      shift 2
      ;;
    --tab)
      TAB="${2:-}"
      shift 2
      ;;
    --fp)
      FP="${2:-}"
      shift 2
      ;;
    --hot-id)
      HOT_ID="${2:-}"
      shift 2
      ;;
    *)
      echo "Usage: copyq-activate.sh (--index <n> [--tab NAME] [--fp FP] | --hot-id <id>) [--copy-only]" >&2
      exit 2
      ;;
  esac
done

if [[ -n $HOT_ID ]]; then
  args=(/usr/bin/python3 "$SCRIPT_DIR/copyq_hotkeys.py" activate --id "$HOT_ID")
  [[ $MODE == copy ]] && args+=(--copy-only)
  exec "${args[@]}"
fi

[[ "$INDEX" =~ ^[0-9]+$ ]] || exit 2
[[ -x $COPYQ ]] || exit 1

# Content-addressed resolution: a concurrent copy must not retarget the act.
if [[ -n $FP ]]; then
  resolved=$(/usr/bin/python3 "$SCRIPT_DIR/copyq-locate.py" --tab "${TAB:-&clipboard}" --index "$INDEX" --fp "$FP") || {
    echo "copyq-activate: row content not found (clipboard changed)" >&2
    exit 3
  }
  INDEX=$resolved
fi

run_copyq() {
  /usr/bin/timeout "$TIMEOUT_SECS" "$COPYQ" "$@" >/dev/null
}

if [[ -n $TAB ]]; then
  run_copyq tab "$TAB" select "$INDEX"
else
  run_copyq select "$INDEX"
fi

if [[ $MODE == paste ]]; then
  # Give the overlay a beat to dismiss so the previous window regains focus.
  sleep 0.08
  # Wayland cannot synthesize a paste key from a client, so `copyq paste`
  # usually fails with exit 4. copyq-paste.py then sends the right chord for
  # the focused app: Omarchy's universal paste, or a per-app override.
  # NEVER fall back to `wtype` here: it turns every "\n" in a multi-line clip
  # into a Return keypress, which submits the clip line by line.
  if ! run_copyq paste 2>/dev/null; then
    /usr/bin/python3 "$SCRIPT_DIR/copyq-paste.py" >/dev/null 2>&1 || true
  fi
fi
