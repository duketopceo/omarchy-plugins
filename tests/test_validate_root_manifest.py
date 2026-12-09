from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "validate-root-manifest.py"
SAMPLE = ROOT / "plugins" / "lukedaduke.fan" / "manifest.json"


def test_valid_manifest_ok() -> None:
    proc = subprocess.run(
        [sys.executable, str(SCRIPT), "--manifest", str(SAMPLE)],
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 0, proc.stderr
    assert "lukedaduke.fan" in proc.stdout


def test_missing_entry_point_fails(tmp_path: Path) -> None:
    data = json.loads(SAMPLE.read_text())
    data["entryPoints"] = {"bar": "MissingPanel.qml"}
    manifest = tmp_path / "manifest.json"
    manifest.write_text(json.dumps(data))
    proc = subprocess.run(
        [sys.executable, str(SCRIPT), "--manifest", str(manifest)],
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode != 0
    assert "missing file" in proc.stderr