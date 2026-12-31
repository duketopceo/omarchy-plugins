"""homeindex (machine/bin) never shows a traceback: missing tools, timeouts and
missing lanes become a notify/stderr message."""

from __future__ import annotations

import importlib.machinery
import importlib.util
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "machine" / "bin" / "homeindex"
SLEEP = shutil.which("sleep") or "/usr/bin/sleep"


def fake_bin(tmp_path: Path, name: str, body: str) -> Path:
    bindir = tmp_path / "bin"
    bindir.mkdir(exist_ok=True)
    tool = bindir / name
    tool.write_text("#!/bin/sh\n" + body + "\n")
    tool.chmod(0o755)
    return bindir


def run(tmp_path: Path, *args: str, bindir: Path | None = None) -> subprocess.CompletedProcess:
    home = tmp_path / "home"
    home.mkdir(exist_ok=True)
    path = str(bindir or (tmp_path / "empty"))
    (tmp_path / "empty").mkdir(exist_ok=True)
    env = {"HOME": str(home), "PATH": path}
    return subprocess.run(
        [sys.executable, str(SCRIPT), *args],
        capture_output=True, text=True, env=env, timeout=30,
    )


def load_module():
    loader = importlib.machinery.SourceFileLoader("homeindex_under_test", str(SCRIPT))
    spec = importlib.util.spec_from_loader(loader.name, loader)
    module = importlib.util.module_from_spec(spec)
    loader.exec_module(module)
    return module


def test_missing_audit_tool_exits_zero_with_message(tmp_path) -> None:
    out = run(tmp_path, "audit")
    assert out.returncode == 0
    assert "Traceback" not in out.stderr
    assert "home-index-audit" in out.stdout + out.stderr
    assert "not found" in out.stdout + out.stderr


def test_audit_timeout_exits_zero_with_timeout_message(tmp_path, monkeypatch, capsys) -> None:
    bindir = fake_bin(tmp_path, "home-index-audit", f"exec {SLEEP} 5")
    monkeypatch.setenv("PATH", str(bindir))
    module = load_module()
    module.AUDIT_TIMEOUT = 0.5
    monkeypatch.setattr(sys, "argv", ["homeindex", "audit"])
    assert module.main() == 0
    captured = capsys.readouterr()
    assert "timed out" in captured.out + captured.err


def test_open_missing_lane_reports_it(tmp_path) -> None:
    calls = tmp_path / "calls"
    bindir = fake_bin(tmp_path, "xdg-open", f'echo "$1" > {calls}')
    out = run(tmp_path, "open", "shots", bindir=bindir)
    assert "Traceback" not in out.stderr
    assert not calls.exists()
    assert "shots" in out.stdout + out.stderr
    assert out.returncode == 0


def test_open_existing_lane_calls_xdg_open(tmp_path) -> None:
    calls = tmp_path / "calls"
    bindir = fake_bin(tmp_path, "xdg-open", f'echo "$1" > {calls}')
    shots = tmp_path / "home" / "Pictures" / "Screenshots"
    shots.mkdir(parents=True)
    out = run(tmp_path, "open", "shots", bindir=bindir)
    assert out.returncode == 0
    assert calls.read_text().strip() == str(shots)


def test_missing_xdg_open_reports_it(tmp_path) -> None:
    out = run(tmp_path, "open")
    assert out.returncode == 0
    assert "Traceback" not in out.stderr
    assert "xdg-open" in out.stdout + out.stderr


def test_rebuild_without_indexer_reports_it(tmp_path) -> None:
    out = run(tmp_path, "rebuild")
    assert "Traceback" not in out.stderr
    assert "No indexer found" in out.stdout + out.stderr


def test_no_args_prints_usage(tmp_path) -> None:
    out = run(tmp_path)
    assert out.returncode == 2
    assert "Usage" in out.stdout
