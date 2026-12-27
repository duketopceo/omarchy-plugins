"""bin/island-live: set, drop and list live activities in tmpfs."""

from __future__ import annotations

import fcntl
import json
import os
import stat
import subprocess
import sys
import time
from pathlib import Path

import pytest

PLUGIN = Path(__file__).resolve().parents[1] / "plugins/io.github.duketopceo.island"
SCRIPT = PLUGIN / "bin/island-live"


def live(root: Path, *args: str):
    return subprocess.run([sys.executable, str(SCRIPT), "--root", str(root), *args],
                          capture_output=True, text=True, timeout=20, check=False)


def files(root: Path):
    d = root / "island/live"
    return sorted(p.name for p in d.iterdir()) if d.is_dir() else []


def test_set_then_list_round_trips_one_entry(tmp_path):
    r = live(tmp_path, "set", "build", "--text", "Deploy", "--card", "Step 2", "--glyph", "bell",
             "--priority", "critical", "--progress", "0.5", "--ttl", "120")
    assert r.returncode == 0, r.stderr
    out = json.loads(live(tmp_path, "list").stdout)
    assert out["ok"] is True and len(out["entries"]) == 1
    e = out["entries"][0]
    assert (e["id"], e["text"], e["card"], e["glyph"], e["priority"], e["progress"], e["ttl"]) == \
        ("build", "Deploy", "Step 2", "bell", "critical", 0.5, 120)
    assert isinstance(e["updated"], (int, float))


def test_defaults_are_live_priority_and_five_minutes(tmp_path):
    assert live(tmp_path, "set", "a", "--text", "x").returncode == 0
    e = json.loads(live(tmp_path, "list").stdout)["entries"][0]
    assert e["priority"] == "live" and e["ttl"] == 300


def test_ttl_over_an_hour_is_clamped(tmp_path):
    assert live(tmp_path, "set", "a", "--text", "x", "--ttl", "99999").returncode == 0
    assert json.loads(live(tmp_path, "list").stdout)["entries"][0]["ttl"] == 3600


def test_set_again_replaces_and_drop_removes(tmp_path):
    live(tmp_path, "set", "a", "--text", "one")
    live(tmp_path, "set", "a", "--text", "two")
    assert [e["text"] for e in json.loads(live(tmp_path, "list").stdout)["entries"]] == ["two"]
    assert live(tmp_path, "drop", "a").returncode == 0
    assert json.loads(live(tmp_path, "list").stdout)["entries"] == []
    assert live(tmp_path, "drop", "a").returncode == 0  # dropping nothing is fine


def test_bad_id_is_rejected_and_writes_nothing(tmp_path):
    for bad in ("Bad", "a b", "../x", "", "x" * 41, "a/b"):
        r = live(tmp_path, "set", bad, "--text", "x")
        assert r.returncode != 0, bad
    assert files(tmp_path) == []
    assert live(tmp_path, "drop", "../x").returncode != 0


def test_bad_options_are_rejected(tmp_path):
    assert live(tmp_path, "set", "a", "--text", "x", "--priority", "urgent").returncode != 0
    assert live(tmp_path, "set", "a", "--text", "x", "--progress", "2").returncode != 0
    assert live(tmp_path, "set", "a", "--text", "x", "--ttl", "0").returncode != 0
    assert live(tmp_path, "set", "a", "--text", "x", "--glyph", "Not A Glyph").returncode != 0
    assert live(tmp_path, "set", "a", "--text", "").returncode != 0
    assert live(tmp_path, "set", "a", "--text", "x", "--url", "https://x.test").returncode != 0
    assert live(tmp_path, "set", "a", "--text", "x", "--open", "xdg-open").returncode != 0
    assert files(tmp_path) == []


def test_ninth_entry_is_rejected_but_updating_one_is_not(tmp_path):
    for i in range(8):
        assert live(tmp_path, "set", f"e{i}", "--text", "x").returncode == 0
    assert live(tmp_path, "set", "e9", "--text", "x").returncode != 0
    assert "e9.json" not in files(tmp_path)
    assert live(tmp_path, "set", "e3", "--text", "again").returncode == 0
    assert len(files(tmp_path)) == 8


def test_expired_entries_are_not_counted_or_listed(tmp_path):
    for i in range(8):
        live(tmp_path, "set", f"e{i}", "--text", "x", "--ttl", "1")
    for p in (tmp_path / "island/live").iterdir():
        d = json.loads(p.read_text())
        d["updated"] = d["updated"] - 100
        p.write_text(json.dumps(d))
    assert json.loads(live(tmp_path, "list").stdout)["entries"] == []
    assert live(tmp_path, "set", "fresh", "--text", "x").returncode == 0


def test_file_and_directory_modes(tmp_path):
    live(tmp_path, "set", "a", "--text", "x")
    d = tmp_path / "island/live"
    assert stat.S_IMODE(d.stat().st_mode) == 0o700
    assert stat.S_IMODE((tmp_path / "island").stat().st_mode) == 0o700
    assert stat.S_IMODE((d / "a.json").stat().st_mode) == 0o600


def test_symlinked_entry_and_symlinked_dir_are_ignored(tmp_path):
    live(tmp_path, "set", "a", "--text", "x")
    d = tmp_path / "island/live"
    secret = tmp_path / "elsewhere.json"
    # A fresh, valid entry: only the symlink refusal can keep it out of the list.
    secret.write_text(json.dumps({"id": "evil", "text": "x", "updated": time.time(), "ttl": 3600}))
    (d / "evil.json").symlink_to(secret)
    assert [e["id"] for e in json.loads(live(tmp_path, "list").stdout)["entries"]] == ["a"]
    # a live dir that is itself a symlink is refused on write and reads as empty
    other = tmp_path / "other"
    other.mkdir()
    root2 = tmp_path / "r2"
    (root2 / "island").mkdir(parents=True)
    (root2 / "island/live").symlink_to(other)
    assert live(root2, "set", "a", "--text", "x").returncode != 0
    assert list(other.iterdir()) == []
    assert json.loads(live(root2, "list").stdout)["entries"] == []


def test_list_drops_unknown_fields_and_malformed_files(tmp_path):
    live(tmp_path, "set", "a", "--text", "x")
    d = tmp_path / "island/live"
    (d / "b.json").write_text(json.dumps({"id": "b", "text": "y", "updated": 2e9, "ttl": 60, "open": "xdg-open /x",
                                           "argv": ["x"], "url": "https://x.test"}))
    (d / "c.json").write_text("{not json")
    (d / "notes.txt").write_text("x")
    out = json.loads(live(tmp_path, "list").stdout)["entries"]
    assert sorted(e["id"] for e in out) == ["a"]  # b has updated far in the future: invalid
    now = json.loads((d / "a.json").read_text())["updated"]
    (d / "b.json").write_text(json.dumps({"id": "b", "text": "y", "updated": now, "ttl": 60, "open": "xdg-open /x",
                                           "argv": ["x"], "url": "https://x.test"}))
    out = {e["id"]: e for e in json.loads(live(tmp_path, "list").stdout)["entries"]}
    assert set(out) == {"a", "b"} and not ({"open", "argv", "url"} & set(out["b"]))


def test_runtime_dir_comes_from_xdg_when_no_root(tmp_path):
    env = {**os.environ, "XDG_RUNTIME_DIR": str(tmp_path)}
    r = subprocess.run([sys.executable, str(SCRIPT), "set", "a", "--text", "x"], env=env,
                       capture_output=True, text=True, timeout=20, check=False)
    assert r.returncode == 0 and files(tmp_path) == ["a.json"]
    env.pop("XDG_RUNTIME_DIR")
    r = subprocess.run([sys.executable, str(SCRIPT), "list"], env=env, capture_output=True, text=True,
                       timeout=20, check=False)
    assert r.returncode != 0


@pytest.mark.parametrize("field", ["ttl", "updated"])
@pytest.mark.parametrize("value", ["NaN", "Infinity", "-Infinity", "1" + "0" * 400])
def test_a_non_finite_number_breaks_neither_list_nor_set(tmp_path, field, value):
    live(tmp_path, "set", "a", "--text", "x")
    nums = {"ttl": "60", "updated": repr(time.time()), field: value}
    (tmp_path / "island/live/bad.json").write_text(
        '{"id": "bad", "text": "y", "ttl": %s, "updated": %s}' % (nums["ttl"], nums["updated"]))
    r = live(tmp_path, "list")
    assert r.returncode == 0, r.stderr
    assert [e["id"] for e in json.loads(r.stdout)["entries"]] == ["a"]
    assert live(tmp_path, "set", "b", "--text", "x").returncode == 0


def test_deeply_nested_json_is_skipped(tmp_path):
    live(tmp_path, "set", "a", "--text", "x")
    (tmp_path / "island/live/bad.json").write_text("[" * 4000)
    assert [e["id"] for e in json.loads(live(tmp_path, "list").stdout)["entries"]] == ["a"]


def test_set_counts_entries_only_once_it_holds_the_lock(tmp_path):
    live(tmp_path, "set", "e0", "--text", "x")
    d = tmp_path / "island/live"
    lock = os.open(d, os.O_RDONLY)
    fcntl.flock(lock, fcntl.LOCK_EX)
    p = subprocess.Popen([sys.executable, str(SCRIPT), "--root", str(tmp_path), "set", "late", "--text", "x"],
                         stderr=subprocess.PIPE, text=True)
    try:
        with pytest.raises(subprocess.TimeoutExpired):
            p.wait(timeout=1)
        for i in range(1, 8):
            (d / f"e{i}.json").write_text(json.dumps({"id": f"e{i}", "text": "x", "updated": time.time(), "ttl": 60}))
    finally:
        os.close(lock)
    _, err = p.communicate(timeout=20)
    assert p.returncode == 1 and "at most 8" in err and "late.json" not in files(tmp_path)


def test_the_longest_text_in_any_script_is_still_readable(tmp_path):
    text = "\U0001f600" * 200
    assert live(tmp_path, "set", "a", "--text", text, "--card", text).returncode == 0
    e = json.loads(live(tmp_path, "list").stdout)["entries"]
    assert len(e) == 1 and e[0]["text"] == text and e[0]["card"] == text
    assert text in (tmp_path / "island/live/a.json").read_text(encoding="utf-8")


def test_first_use_by_several_writers_at_once_works(tmp_path):
    for n in range(5):
        root = tmp_path / str(n)
        ps = [subprocess.Popen([sys.executable, str(SCRIPT), "--root", str(root), "set", f"e{i}", "--text", "x"],
                               stderr=subprocess.PIPE, text=True) for i in range(4)]
        errs = [p.communicate(timeout=20)[1] for p in ps]
        assert [p.returncode for p in ps] == [0] * 4, errs
