#!/usr/bin/env python3
"""Validate a single Omarchy plugin manifest at the repository root (standalone layout)."""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

REQUIRED = ("schemaVersion", "id", "name", "version", "author", "kinds", "entryPoints")
HOST_PATH_RE = re.compile(r"(?<![A-Za-z0-9_])/(?:home|Users|tmp|private/tmp)/")


def validate_manifest(path: Path, *, release: bool = False) -> list[str]:
    errors: list[str] = []
    try:
        data = json.loads(path.read_text())
    except json.JSONDecodeError as exc:
        return [f"{path}: invalid JSON: {exc}"]
    if not isinstance(data, dict):
        return [f"{path}: manifest must be an object"]
    for key in REQUIRED:
        if key not in data:
            errors.append(f"{path}: missing {key}")
    entry = data.get("entryPoints")
    root = path.parent
    if isinstance(entry, dict):
        for kind, rel in entry.items():
            target = root / str(rel)
            if not target.is_file():
                errors.append(f"{path}: entryPoints.{kind} missing file {rel}")
    elif "entryPoints" in data:
        errors.append(f"{path}: entryPoints must be an object")
    kinds = data.get("kinds")
    if kinds is not None and not isinstance(kinds, list):
        errors.append(f"{path}: kinds must be a list")
    if release:
        if any(item.is_symlink() for item in root.rglob("*")):
            errors.append(f"{root}: release tree contains a symlink")
        generated_names = {"__pycache__", "node_modules", "target", "build", "dist"}
        if any(part in generated_names or part.endswith(".pyc") for part in root.rglob("*")):
            errors.append(f"{root}: release tree contains generated artifacts")
        for file_path in root.rglob("*"):
            if not file_path.is_file() or file_path.suffix.lower() not in {
                ".qml",
                ".py",
                ".sh",
                ".json",
                ".md",
            }:
                continue
            try:
                if file_path.stat().st_size > 1024 * 1024:
                    continue
                if HOST_PATH_RE.search(file_path.read_text()):
                    errors.append(f"{root}: host-absolute path in {file_path.relative_to(root)}")
                    break
            except (OSError, UnicodeDecodeError):
                continue
    return errors


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--manifest",
        type=Path,
        default=Path("manifest.json"),
        help="path to manifest.json (default: ./manifest.json)",
    )
    parser.add_argument("--release", action="store_true", help="apply release-copy checks on the repo tree")
    args = parser.parse_args(argv)
    manifest = args.manifest.resolve()
    if not manifest.is_file():
        print(f"{manifest}: not found", file=sys.stderr)
        return 1
    errors = validate_manifest(manifest, release=args.release)
    if errors:
        for line in errors:
            print(line, file=sys.stderr)
        return 1
    plugin_id = json.loads(manifest.read_text()).get("id", manifest.parent.name)
    print(f"ok: {plugin_id}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())