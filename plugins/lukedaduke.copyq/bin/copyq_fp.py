#!/usr/bin/env python3
"""Content fingerprints for CopyQ rows.

Text rows: "t<fnv1a32-hex>:<unit-count>" — hashed over UTF-16 code units
because the identical function runs in the eval dump's JS (charCodeAt), so
a fingerprint computed at list time verifies at act time, emoji included.
Image rows: "i<sha256[:16]>" over the image bytes — computed where the
bytes already get pulled for the thumbnail.
"""
from __future__ import annotations

import hashlib

FNV_OFFSET = 2166136261
FNV_PRIME = 16777619
MAX_SCAN_ROWS = 400


def text_fp(text: str) -> str:
    raw = text.encode("utf-16-le", errors="surrogatepass")
    h = FNV_OFFSET
    for i in range(0, len(raw), 2):
        h ^= raw[i] | (raw[i + 1] << 8)
        h = (h * FNV_PRIME) & 0xFFFFFFFF
    return f"t{h:x}:{len(raw) // 2}"


def image_fp(data: bytes) -> str:
    return "i" + hashlib.sha256(data).hexdigest()[:16]


def is_text_fp(fp: str) -> bool:
    return fp.startswith("t")


def is_image_fp(fp: str) -> bool:
    return fp.startswith("i")
