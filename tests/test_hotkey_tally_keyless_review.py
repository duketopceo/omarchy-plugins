"""A record is never guessed onto a binding Hyprland reports without a key."""

from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path

import pytest

SOURCE = Path(__file__).resolve().parents[1] / "plugins/io.github.duketopceo.hotkey-tally/bin/hotkey-tally.py"


@pytest.fixture
def tally(tmp_path, monkeypatch):
    spec = spec_from_file_location("hotkey_tally_keyless", SOURCE)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    monkeypatch.setenv("XDG_STATE_HOME", str(tmp_path))
    return module


def live(module, monkeypatch, *binds):
    import json
    import subprocess
    out = json.dumps([{"modmask": m, "key": k, "keycode": 0, "description": d} for m, k, d in binds])
    monkeypatch.setattr(module.subprocess, "run",
                        lambda *a, **k: subprocess.CompletedProcess(a, 0, stdout=out))
    return {(r["key"], r["label"]): r["count"] for r in module._joined("config")}


def record(module, key, label):
    module._append({"ts": 1, "id": module.binding_id(label, key), "key": key, "label": label})


def test_a_stale_record_is_not_given_to_a_changed_binding(tally, monkeypatch):
    """SUPER+T was moved to SUPER+Y and Hyprland does not report the new key."""
    record(tally, "SUPER + T", "Terminal")
    rows = live(tally, monkeypatch, (64, "", "Terminal"))
    assert rows == {("SUPER", "Terminal"): None, ("SUPER + T", "Terminal (gone)"): 1}


def test_a_reported_new_key_starts_without_the_old_count(tally, monkeypatch):
    record(tally, "SUPER + T", "Terminal")
    rows = live(tally, monkeypatch, (64, "Y", "Terminal"))
    assert rows == {("SUPER + Y", "Terminal"): None, ("SUPER + T", "Terminal (gone)"): 1}
