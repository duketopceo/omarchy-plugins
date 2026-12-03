#!/usr/bin/env python3
"""Parse the picker's filter text into a query the overlay can match with.

The filter accepts plain text plus operators, so `tag:review type:image stripe`
means "rows tagged review, of type image, whose text mentions stripe". Operators
are only recognised where they appear as a leading `<name>:<value>` token, so a
clip whose text contains the words `tag:` or `type:` still filters as text.

Supported operators:

    tag:<name>      row carries the CopyQ item tag <name> (case-insensitive)
    pinned:true     row is pinned (also: pinned:1 / pinned:0 for the inverse)
    type:text       row type is text, image, or empty
    hot:true        row lives in the hot vault

Everything else, including a bare word after operators, is free text matched
case-insensitively against the row's full text, falling back to its preview.

Exposed to QML through the envelope the overlay already consumes:

    javascript copyq-search.py "<filter text>"
    {"ok": true, "text": "stripe", "tags": ["review"], "pinned": null,
     "type": "image", "hot": null, "operators": 2}

`operators` is the count recognised, so the overlay can tell an empty result
caused by a filter from one caused by a typo'd operator. `pinned` and `hot` are
`true`, `false`, or `null` when unspecified.
"""
from __future__ import annotations

import json
import re
import sys

# A leading `<name>:<value>` with no whitespace inside either side.
_OPERATOR = re.compile(r"^(tag|pinned|type|hot):(\S+)$", re.IGNORECASE)

_TRUTHY = {"true", "1", "yes", "on"}
_FALSY = {"false", "0", "no", "off"}
_TYPES = {"text", "image", "empty"}


def parse(filter_text: str) -> dict:
    """Split filter text into operators and free text. Never raises."""
    tags: list[str] = []
    pinned: bool | None = None
    row_type: str | None = None
    hot: bool | None = None
    free: list[str] = []
    operators = 0

    for token in str(filter_text or "").split():
        match = _OPERATOR.match(token)
        if match is None:
            free.append(token)
            continue

        name = match.group(1).lower()
        value = match.group(2)

        if name == "tag":
            tag = value.strip().lower()
            if not tag:
                # `tag:` alone is a half-typed operator; keep it as text so the
                # row the user is looking at does not vanish mid-keystroke.
                free.append(token)
                continue
            if tag not in tags:
                tags.append(tag)
            operators += 1
        elif name in {"pinned", "hot"}:
            lowered = value.lower()
            if lowered in _TRUTHY:
                flag: bool | None = True
            elif lowered in _FALSY:
                flag = False
            else:
                free.append(token)
                continue
            if name == "pinned":
                pinned = flag
            else:
                hot = flag
            operators += 1
        else:  # type
            lowered = value.lower()
            if lowered not in _TYPES:
                free.append(token)
                continue
            row_type = lowered
            operators += 1

    return {
        "ok": True,
        "text": " ".join(free),
        "tags": tags,
        "pinned": pinned,
        "type": row_type,
        "hot": hot,
        "operators": operators,
    }


def main(argv: list[str] | None = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    if args and args[0] in {"--help", "-h"}:
        print(__doc__.strip())
        return 0
    print(json.dumps(parse(" ".join(args)), ensure_ascii=False), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
