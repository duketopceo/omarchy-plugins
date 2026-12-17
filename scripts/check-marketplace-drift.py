#!/usr/bin/env python3
"""Compare marketplace listingValidatedCommit vs upstream default-branch HEAD for Luke listings."""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
import urllib.error
import urllib.request
from dataclasses import dataclass
from typing import Any

CATALOG_URL = "https://raw.githubusercontent.com/omacom/omarchy-plugin-marketplace/main/site/catalog.json"
VERIFY_ISSUE_URL = (
    "https://github.com/omacom/omarchy-plugin-marketplace/issues/new?template=verify-plugin.yml"
)

# Marketplace-listed Luke plugins (authoritative repo default branches).
TRACKED: list[dict[str, str]] = [
    {"id": "lukedaduke.fan", "github": "duketopceo/omarchy-fan", "branch": "main"},
    {"id": "lukedaduke.standby", "github": "duketopceo/omarchy-standby", "branch": "main"},
    {"id": "lukedaduke.nexus", "github": "duketopceo/omarchy-nexus", "branch": "main"},
    {"id": "lukedaduke.power", "github": "duketopceo/omarchy-power", "branch": "main"},
    {"id": "io.github.duketopceo.bumblebee", "github": "duketopceo/omarchy-bumblebee", "branch": "main"},
    {"id": "io.github.duketopceo.numbat", "github": "duketopceo/omarchy-numbat", "branch": "main"},
    {"id": "io.github.duketopceo.pplx", "github": "duketopceo/omarchy-pplx", "branch": "main"},
    {"id": "io.github.duketopceo.dayflow", "github": "duketopceo/dayflow-linux", "branch": "master"},
    {"id": "io.github.duketopceo.nordvpn", "github": "duketopceo/omarchy-nordvpn", "branch": "main"},
    {"id": "lukedaduke.agents", "github": "duketopceo/omarchy-agents", "branch": "main"},
    {"id": "lukedaduke.connections", "github": "duketopceo/omarchy-connections", "branch": "main"},
    {"id": "lukedaduke.ticker", "github": "duketopceo/omarchy-ticker", "branch": "main"},
]


@dataclass(frozen=True)
class DriftRow:
    plugin_id: str
    listed_sha: str
    upstream_sha: str
    coverage: str
    github: str
    branch: str


def _fetch_catalog() -> dict[str, Any]:
    try:
        with urllib.request.urlopen(CATALOG_URL, timeout=60) as response:
            payload = json.loads(response.read().decode("utf-8"))
    except (urllib.error.URLError, json.JSONDecodeError, TimeoutError) as exc:
        raise RuntimeError(f"unable to fetch marketplace catalog: {exc}") from exc
    if not isinstance(payload, dict):
        raise RuntimeError("marketplace catalog must be an object")
    return payload


def _catalog_by_id(catalog: dict[str, Any]) -> dict[str, dict[str, Any]]:
    plugins = catalog.get("plugins")
    if not isinstance(plugins, list):
        raise RuntimeError("catalog.plugins must be a list")
    out: dict[str, dict[str, Any]] = {}
    for entry in plugins:
        if isinstance(entry, dict) and isinstance(entry.get("id"), str):
            out[entry["id"]] = entry
    return out


def _upstream_head(github: str, branch: str) -> str:
    proc = subprocess.run(
        ["git", "ls-remote", f"https://github.com/{github}.git", f"refs/heads/{branch}"],
        capture_output=True,
        text=True,
        check=False,
    )
    if proc.returncode != 0 or not proc.stdout.strip():
        raise RuntimeError(f"git ls-remote failed for {github}@{branch}: {proc.stderr.strip()}")
    return proc.stdout.strip().split()[0]


def collect_rows() -> list[DriftRow]:
    catalog = _fetch_catalog()
    by_id = _catalog_by_id(catalog)
    rows: list[DriftRow] = []
    for item in TRACKED:
        plugin_id = item["id"]
        entry = by_id.get(plugin_id)
        if entry is None:
            raise RuntimeError(f"{plugin_id} missing from marketplace catalog")
        listed = str(entry.get("listingValidatedCommit") or "")
        if len(listed) != 40:
            raise RuntimeError(f"{plugin_id}: invalid listingValidatedCommit {listed!r}")
        upstream = _upstream_head(item["github"], item["branch"])
        coverage = str(entry.get("verificationCoverage") or "")
        rows.append(
            DriftRow(
                plugin_id=plugin_id,
                listed_sha=listed,
                upstream_sha=upstream,
                coverage=coverage,
                github=item["github"],
                branch=item["branch"],
            )
        )
    return rows


def _render_markdown(rows: list[DriftRow]) -> str:
    drifting = [row for row in rows if row.listed_sha != row.upstream_sha]
    lines = ["## Marketplace listing drift", "", f"Tracked plugins: **{len(rows)}**", ""]
    if not drifting:
        lines.append("All listed SHAs match upstream default-branch HEAD.")
        return "\n".join(lines) + "\n"
    lines.extend(
        [
            f"**{len(drifting)}** plugin(s) have upstream HEAD ahead of `listingValidatedCommit`.",
            "",
            "Open a [Verify or update a listed plugin]({}) issue per plugin with ".format(VERIFY_ISSUE_URL),
            "**Verification action** → `Verify and publish a newer upstream commit` and **Target commit** → upstream SHA below.",
            "",
            "| Plugin ID | Listed SHA | Upstream HEAD | Coverage |",
            "|-----------|------------|---------------|----------|",
        ]
    )
    for row in drifting:
        lines.append(
            f"| `{row.plugin_id}` | `{row.listed_sha[:12]}…` | `{row.upstream_sha}` | `{row.coverage}` |"
        )
    lines.append("")
    lines.append("Maintainer **`approved-and-verified`** on the issue promotes the listing; CI does not open issues.")
    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--fail-on-drift",
        action="store_true",
        help="exit 1 when any listing SHA differs from upstream HEAD (default: warn only)",
    )
    parser.add_argument("--summary-file", type=str, help="write GitHub step summary markdown to this path")
    args = parser.parse_args(argv)
    try:
        rows = collect_rows()
    except RuntimeError as exc:
        print(exc, file=sys.stderr)
        return 1
    drifting = [row for row in rows if row.listed_sha != row.upstream_sha]
    markdown = _render_markdown(rows)
    if args.summary_file:
        with open(args.summary_file, "w", encoding="utf-8") as handle:
            handle.write(markdown)
    print(markdown, end="")
    if drifting:
        if args.fail_on_drift:
            print(f"drift: {len(drifting)} listing(s) behind upstream", file=sys.stderr)
            return 1
        print(f"warn: {len(drifting)} listing(s) behind upstream (passing; re-run with --fail-on-drift to fail)", file=sys.stderr)
    else:
        print("ok: marketplace listings match upstream HEAD")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())