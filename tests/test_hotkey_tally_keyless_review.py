"""A live binding Hyprland reports without a key still finds its count."""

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


def test_one_matching_record_supplies_the_missing_key(tally, monkeypatch):
    record(tally, "SUPER + T", "Terminal")
    assert live(tally, monkeypatch, (64, "", "Terminal")) == {("SUPER + T", "Terminal"): 1}


def test_other_modifiers_do_not_match(tally, monkeypatch):
    record(tally, "SUPER + SHIFT + T", "Terminal")
    rows = live(tally, monkeypatch, (64, "", "Terminal"))
    assert rows[("SUPER", "Terminal")] is None


def test_two_recorded_keys_are_ambiguous(tally, monkeypatch):
    record(tally, "SUPER + T", "Terminal")
    record(tally, "SUPER + Y", "Terminal")
    assert live(tally, monkeypatch, (64, "", "Terminal"))[("SUPER", "Terminal")] is None


def test_a_key_owned_by_another_binding_is_not_borrowed(tally, monkeypatch):
    record(tally, "SUPER + T", "Terminal")
    rows = live(tally, monkeypatch, (64, "T", "Terminal"), (64, "", "Terminal"))
    assert rows == {("SUPER + T", "Terminal"): 1, ("SUPER", "Terminal"): None}


def test_two_keyless_bindings_are_ambiguous(tally, monkeypatch):
    record(tally, "SUPER + T", "Terminal")
    rows = live(tally, monkeypatch, (64, "", "Terminal"), (64, "", "Terminal"))
    assert rows[("SUPER", "Terminal")] is None
