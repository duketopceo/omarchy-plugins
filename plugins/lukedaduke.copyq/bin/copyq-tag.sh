#!/usr/bin/env bash
# Add, remove, or clear a CopyQ item tag on a history row by index/tab.
# --fp makes the action content-addressed: verify or re-locate the row the user
# saw before tagging it, so clipboard churn cannot tag the wrong clip.
#
# Tags are CopyQ's native item tags (plugins.itemtags), so there is no second
# tag store to keep in sync. `copyq-list.py` reads them back through the same
# plugin and exposes them on each entry.
set -euo pipefail

COPYQ="${COPYQ_BIN:-/usr/bin/copyq}"
INDEX=""
TAB="&clipboard"
FP=""
ACTION="add"
TAG=""
TIMEOUT_SECS=5
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

while (($# > 0)); do
  case "$1" in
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
    --tag)
      TAG="${2:-}"
      shift 2
      ;;
    --remove)
      ACTION="remove"
      shift
      ;;
    --clear)
      ACTION="clear"
      shift
      ;;
    *)
      echo "Usage: copyq-tag.sh --tag NAME --index <n> [--tab NAME] [--fp FP] [--remove|--clear]" >&2
      exit 2
      ;;
  esac
done

[[ "$INDEX" =~ ^[0-9]+$ ]] || exit 2
[[ -x $COPYQ ]] || exit 1

if [[ $ACTION != clear ]]; then
  # CopyQ compares tags case-insensitively, so normalise here rather than letting
  # Tags and tags become two tags.
  TAG=$(printf '%s' "$TAG" | tr '[:upper:]' '[:lower:]' | tr -d '[:space:]')
  [[ -n $TAG ]] || exit 2
  # A tag reaches a Lua string literal, so keep it to a conservative alphabet and
  # never attempt to escape arbitrary input into the expression.
  [[ $TAG =~ ^[a-z0-9._+-]+$ ]] || {
    echo "copyq-tag: tag may only contain a-z 0-9 . _ + -" >&2
    exit 2
  }
fi

if [[ -n $FP ]]; then
  resolved=$(/usr/bin/python3 "$SCRIPT_DIR/copyq-locate.py" --tab "$TAB" --index "$INDEX" --fp "$FP") || {
    echo "copyq-tag: row content not found (clipboard changed)" >&2
    exit 3
  }
  INDEX=$resolved
fi

case "$ACTION" in
  add) expr="plugins.itemtags.tag(\"$TAG\", $INDEX)" ;;
  remove) expr="plugins.itemtags.untag(\"$TAG\", $INDEX)" ;;
  clear) expr="plugins.itemtags.clearTags($INDEX)" ;;
esac

# The tab name is not under our control the way the tag is, and an eval script
# must carry no backslash escapes (copyq unescapes its argument). Refuse a tab
# that would need escaping rather than emitting a broken expression.
if [[ $TAB == *'\'* || $TAB == *'"'* ]]; then
  echo "copyq-tag: unsupported tab name" >&2
  exit 2
fi

/usr/bin/timeout "$TIMEOUT_SECS" "$COPYQ" eval -- \
  "tab(\"$TAB\"); $expr; print(JSON.stringify(plugins.itemtags.tags($INDEX)))" \
  >/dev/null 2>&1 || exit 1
