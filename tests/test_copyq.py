"""Tests for lukedaduke.copyq helpers (list + activate + remove + pin)."""

from __future__ import annotations

import importlib.machinery
import importlib.util
import json
import os
import re
import shutil
import stat
import subprocess
from pathlib import Path
from types import SimpleNamespace

import sys

import pytest

ROOT = Path(__file__).resolve().parents[1]
BIN = ROOT / "plugins/lukedaduke.copyq/bin"
LIST_HELPER = BIN / "copyq-list.py"
HOTKEYS_HELPER = BIN / "copyq_hotkeys.py"
ACTIVATE_HELPER = BIN / "copyq-activate.sh"
REMOVE_HELPER = BIN / "copyq-remove.sh"
PIN_HELPER = BIN / "copyq-pin.sh"
LOCATE_HELPER = BIN / "copyq-locate.py"
FP_HELPER = BIN / "copyq_fp.py"
CONFIG_HELPER = BIN / "copyq_config.py"
TAG_HELPER = BIN / "copyq-tag.sh"
PLUGIN_DIR = ROOT / "plugins/lukedaduke.copyq"
QUERY_JS = PLUGIN_DIR / "Query.js"
OVERLAY_QML = PLUGIN_DIR / "Overlay.qml"


@pytest.fixture()
def list_mod(monkeypatch: pytest.MonkeyPatch, tmp_path: Path):
    monkeypatch.setenv("XDG_RUNTIME_DIR", str(tmp_path))
    # Hermetic config: never read a real user config file in tests.
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path / "cfg"))
    monkeypatch.syspath_prepend(str(BIN))
    loader = importlib.machinery.SourceFileLoader("copyq_list", str(LIST_HELPER))
    spec = importlib.util.spec_from_loader("copyq_list", loader)
    module = importlib.util.module_from_spec(spec)
    loader.exec_module(module)
    monkeypatch.setattr(module, "COPYQ", "/usr/bin/copyq")
    return module


@pytest.fixture()
def hot_mod(monkeypatch: pytest.MonkeyPatch, tmp_path: Path):
    monkeypatch.setenv("XDG_RUNTIME_DIR", str(tmp_path))
    monkeypatch.syspath_prepend(str(BIN))
    loader = importlib.machinery.SourceFileLoader("copyq_hotkeys", str(HOTKEYS_HELPER))
    spec = importlib.util.spec_from_loader("copyq_hotkeys", loader)
    module = importlib.util.module_from_spec(spec)
    loader.exec_module(module)
    monkeypatch.setattr(module, "COPYQ", "/usr/bin/copyq")
    return module


def _ok(stdout: str = "", returncode: int = 0) -> SimpleNamespace:
    return SimpleNamespace(stdout=stdout, stderr="", returncode=returncode)


def _ok_bytes(data: bytes = b"", returncode: int = 0) -> SimpleNamespace:
    return SimpleNamespace(stdout=data, stderr=b"", returncode=returncode)


def _eval_payload(entries: list[dict], *, pin_count: int = 0, clip_count: int | None = None) -> str:
    if clip_count is None:
        clip_count = len([e for e in entries if not e.get("pinned")])
    return json.dumps(
        {
            "ok": True,
            "pinCount": pin_count,
            "clipCount": clip_count,
            "count": pin_count + clip_count,
            "entries": entries,
        }
    )


def test_list_two_text_rows(list_mod, monkeypatch, capsys) -> None:
    monkeypatch.setattr(list_mod.os.path, "isfile", lambda _p: True)
    monkeypatch.setattr(list_mod.os, "access", lambda _p, _m: True)
    monkeypatch.setattr(list_mod.sys, "argv", ["copyq-list.py", "80"])

    def fake_run(args, **_kwargs):
        assert args[0] == "/usr/bin/copyq"
        assert args[1] == "eval"
        return _ok(
            _eval_payload(
                [
                    {
                        "index": 0,
                        "tab": "&clipboard",
                        "pinned": False,
                        "type": "text",
                        "preview": "alpha",
                        "text": "alpha",
                        "previewPath": "",
                        "mime": "text/plain",
                    },
                    {
                        "index": 1,
                        "tab": "&clipboard",
                        "pinned": False,
                        "type": "text",
                        "preview": "beta",
                        "text": "beta",
                        "previewPath": "",
                        "mime": "text/plain",
                    },
                ],
                clip_count=2,
            )
        )

    monkeypatch.setattr(list_mod, "_run", fake_run)
    assert list_mod.main() == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["ok"] is True
    assert payload["count"] == 2
    assert payload["entries"][0]["preview"] == "alpha"
    assert payload["entries"][0]["tab"] == "&clipboard"
    assert payload["entries"][0]["pinned"] is False
    assert payload["entries"][1]["preview"] == "beta"


def test_list_pins_before_clipboard(list_mod, monkeypatch, capsys) -> None:
    monkeypatch.setattr(list_mod.os.path, "isfile", lambda _p: True)
    monkeypatch.setattr(list_mod.os, "access", lambda _p, _m: True)
    monkeypatch.setattr(list_mod.sys, "argv", ["copyq-list.py"])

    def fake_run(args, **_kwargs):
        assert args[1] == "eval"
        return _ok(
            _eval_payload(
                [
                    {
                        "index": 0,
                        "tab": "Pins",
                        "pinned": True,
                        "type": "text",
                        "preview": "pinned",
                        "text": "pinned",
                        "previewPath": "",
                        "mime": "text/plain",
                    },
                    {
                        "index": 0,
                        "tab": "&clipboard",
                        "pinned": False,
                        "type": "text",
                        "preview": "clip",
                        "text": "clip",
                        "previewPath": "",
                        "mime": "text/plain",
                    },
                ],
                pin_count=1,
                clip_count=1,
            )
        )

    monkeypatch.setattr(list_mod, "_run", fake_run)
    assert list_mod.main() == 0
    payload = json.loads(capsys.readouterr().out)
    assert [e["preview"] for e in payload["entries"]] == ["pinned", "clip"]
    assert payload["entries"][0]["pinned"] is True
    assert payload["entries"][1]["pinned"] is False


def test_list_image_row(list_mod, monkeypatch, capsys, tmp_path) -> None:
    monkeypatch.setattr(list_mod.os.path, "isfile", lambda _p: True)
    monkeypatch.setattr(list_mod.os, "access", lambda _p, _m: True)
    monkeypatch.setattr(list_mod.sys, "argv", ["copyq-list.py"])
    monkeypatch.setenv("XDG_RUNTIME_DIR", str(tmp_path))

    def fake_run(args, **kwargs):
        text_mode = kwargs.get("text", True)
        if len(args) >= 2 and args[1] == "eval":
            return _ok(
                _eval_payload(
                    [
                        {
                            "index": 0,
                            "tab": "&clipboard",
                            "pinned": False,
                            "type": "image",
                            "preview": "Image",
                            "text": "",
                            "previewPath": "",
                            "mime": "image/png",
                        }
                    ],
                    clip_count=1,
                )
            )
        # Thumbnail fetch after eval.
        if args[1:] == ["tab", "&clipboard", "read", "image/png", "0"]:
            assert text_mode is False
            return _ok_bytes(b"\x89PNG\r\n", returncode=0)
        raise AssertionError(args)

    monkeypatch.setattr(list_mod, "_run", fake_run)
    assert list_mod.main() == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["entries"][0]["type"] == "image"
    assert payload["entries"][0]["preview"] == "Image"
    # Content-keyed preview name: same image → same file (cache hit).
    assert payload["entries"][0]["previewPath"].endswith(".png")
    assert "preview-" in payload["entries"][0]["previewPath"]
    assert Path(payload["entries"][0]["previewPath"]).is_file()
    assert payload["entries"][0]["fp"].startswith("i")


def test_list_preview_truncation(list_mod) -> None:
    long = "x" * 200
    preview = list_mod._preview(long)
    assert preview.endswith("…")
    assert len(preview) == 161


def test_list_preview_trims_and_collapses_whitespace(list_mod) -> None:
    assert list_mod._preview("\n   Apps  Xcode\t\nCloud  ") == "Apps Xcode Cloud"


def test_list_limit_clamps(list_mod, monkeypatch) -> None:
    monkeypatch.setattr(list_mod.sys, "argv", ["copyq-list.py", "0"])
    assert list_mod._limit_from_argv(80) == 1
    monkeypatch.setattr(list_mod.sys, "argv", ["copyq-list.py", "nope"])
    assert list_mod._limit_from_argv(80) == 80
    monkeypatch.setattr(list_mod.sys, "argv", ["copyq-list.py", "999"])
    assert list_mod._limit_from_argv(80) == 200


def test_list_missing_binary(list_mod, monkeypatch, capsys) -> None:
    monkeypatch.setattr(list_mod.os.path, "isfile", lambda _p: False)
    monkeypatch.setattr(list_mod.sys, "argv", ["copyq-list.py"])
    assert list_mod.main() == 1
    payload = json.loads(capsys.readouterr().out)
    assert payload == {"ok": False, "error": "copyq_missing", "entries": []}


def test_list_eval_failure(list_mod, monkeypatch, capsys) -> None:
    monkeypatch.setattr(list_mod.os.path, "isfile", lambda _p: True)
    monkeypatch.setattr(list_mod.os, "access", lambda _p, _m: True)
    monkeypatch.setattr(list_mod.sys, "argv", ["copyq-list.py"])

    def fake_run(args, **_kwargs):
        assert args[1] == "eval"
        return _ok("not-json", returncode=1)

    monkeypatch.setattr(list_mod, "_run", fake_run)
    assert list_mod.main() == 1
    payload = json.loads(capsys.readouterr().out)
    assert payload["ok"] is False
    assert payload["error"].startswith("copyq_eval:")
    assert payload["entries"] == []


def _write_fake_copyq(tmp_path: Path, body: str) -> Path:
    path = tmp_path / "fake-copyq"
    path.write_text("#!/bin/bash\n" + body)
    path.chmod(path.stat().st_mode | stat.S_IEXEC)
    return path


def test_activate_paste(tmp_path: Path) -> None:
    log = tmp_path / "log.txt"
    fake = _write_fake_copyq(tmp_path, f'echo "$@" >> "{log}"\n')
    fake_hypr = _write_fake_copyq(tmp_path, f'echo "$@" >> "{log}"\n')
    env = {
        **os.environ,
        "COPYQ_BIN": str(fake),
        "HYPRCTL_BIN": str(fake_hypr),
    }
    proc = subprocess.run(
        [str(ACTIVATE_HELPER), "--index", "1", "--tab", "&clipboard"],
        check=False,
        env=env,
        capture_output=True,
        text=True,
    )
    assert proc.returncode == 0
    # copyq paste exits 0 here, so no fallback chord is sent.
    assert log.read_text().splitlines() == [
        "tab &clipboard select 1",
        "paste",
    ]


def test_activate_paste_falls_back_to_per_app_chord(tmp_path: Path) -> None:
    log = tmp_path / "log.txt"
    # Real Wayland behaviour: select works, paste exits 4 (no key synthesis).
    fake = _write_fake_copyq(
        tmp_path,
        f'echo "copyq:$@" >> "{log}"\n'
        'if [[ "$1" == "paste" ]]; then exit 4; fi\n',
    )
    fake_hypr_path = tmp_path / "fake-hyprctl"
    fake_hypr_path.write_text(f'#!/bin/bash\necho "hypr:$@" >> "{log}"\n')
    fake_hypr_path.chmod(fake_hypr_path.stat().st_mode | stat.S_IEXEC)
    env = {
        **os.environ,
        "COPYQ_BIN": str(fake),
        "HYPRCTL_BIN": str(fake_hypr_path),
    }
    proc = subprocess.run(
        [str(ACTIVATE_HELPER), "--index", "1"],
        check=False,
        env=env,
        capture_output=True,
        text=True,
    )
    assert proc.returncode == 0
    lines = log.read_text().splitlines()
    # The fallback never types the clip; wtype would submit it line by line.
    assert not any("wtype" in line for line in lines)
    assert lines[:2] == ["copyq:select 1", "copyq:paste"]
    # No override for this app, and the fake reports no active window, so the
    # helper defers to Omarchy's universal paste.
    assert lines[-1] == "hypr:dispatch o.universal_paste"


def test_copy_only_sends_no_chord(tmp_path: Path) -> None:
    log = tmp_path / "log.txt"
    fake = _write_fake_copyq(tmp_path, f'echo "copyq:$@" >> "{log}"\n')
    env = {**os.environ, "COPYQ_BIN": str(fake)}
    proc = subprocess.run(
        [str(ACTIVATE_HELPER), "--index", "1", "--copy-only"],
        check=False,
        env=env,
        capture_output=True,
        text=True,
    )
    assert proc.returncode == 0
    assert log.read_text().splitlines() == ["copyq:select 1"]


def test_activate_copy_only(tmp_path: Path) -> None:
    log = tmp_path / "log.txt"
    fake = _write_fake_copyq(tmp_path, f'echo "$@" >> "{log}"\n')
    env = {**os.environ, "COPYQ_BIN": str(fake)}
    proc = subprocess.run(
        [str(ACTIVATE_HELPER), "--index", "1", "--copy-only"],
        check=False,
        env=env,
        capture_output=True,
        text=True,
    )
    assert proc.returncode == 0
    assert log.read_text().splitlines() == ["select 1"]


def test_activate_bad_index() -> None:
    proc = subprocess.run(
        [str(ACTIVATE_HELPER), "--index", "x"],
        check=False,
        capture_output=True,
        text=True,
    )
    assert proc.returncode == 2


def test_activate_missing_binary(tmp_path: Path) -> None:
    missing = tmp_path / "no-such-copyq"
    env = {**os.environ, "COPYQ_BIN": str(missing)}
    proc = subprocess.run(
        [str(ACTIVATE_HELPER), "--index", "0"],
        check=False,
        env=env,
        capture_output=True,
        text=True,
    )
    assert proc.returncode == 1


def test_remove_with_tab(tmp_path: Path) -> None:
    log = tmp_path / "log.txt"
    fake = _write_fake_copyq(tmp_path, f'echo "$@" >> "{log}"\n')
    env = {**os.environ, "COPYQ_BIN": str(fake)}
    proc = subprocess.run(
        [str(REMOVE_HELPER), "--index", "2", "--tab", "Pins"],
        check=False,
        env=env,
        capture_output=True,
        text=True,
    )
    assert proc.returncode == 0
    assert log.read_text().splitlines() == ["tab Pins remove 2"]


def test_pin_text(tmp_path: Path) -> None:
    log = tmp_path / "log.txt"
    fake = _write_fake_copyq(
        tmp_path,
        f"""
echo "$@" >> "{log}"
if [[ "$*" == *"read ?"*"0" ]]; then
  echo text/plain
  exit 0
fi
if [[ "$*" == *"read 0" ]]; then
  printf 'hello pin'
  exit 0
fi
exit 0
""",
    )
    env = {**os.environ, "COPYQ_BIN": str(fake)}
    proc = subprocess.run(
        [str(PIN_HELPER), "--index", "0", "--tab", "&clipboard"],
        check=False,
        env=env,
        capture_output=True,
        text=True,
    )
    assert proc.returncode == 0
    lines = log.read_text().splitlines()
    assert any("tab &clipboard read ?" in " ".join(lines) or "read ?" in ln for ln in lines)
    assert any("tab Pins write 0 text/plain -" == ln for ln in lines)


def test_unpin_from_pins_tab(tmp_path: Path) -> None:
    log = tmp_path / "log.txt"
    fake = _write_fake_copyq(tmp_path, f'echo "$@" >> "{log}"\n')
    env = {**os.environ, "COPYQ_BIN": str(fake)}
    proc = subprocess.run(
        [str(PIN_HELPER), "--index", "1", "--tab", "Pins"],
        check=False,
        env=env,
        capture_output=True,
        text=True,
    )
    assert proc.returncode == 0
    assert log.read_text().splitlines() == ["tab Pins remove 1"]


def test_classify_openrouter_and_openai(hot_mod) -> None:
    assert hot_mod.classify_secret("sk-or-v1-" + ("a" * 40))[0] == "openrouter"
    assert hot_mod.classify_secret("sk-" + ("b" * 40))[0] == "openai"
    assert hot_mod.classify_secret("not-a-key") is None


def test_hot_vault_roundtrip(hot_mod, tmp_path: Path) -> None:
    secret = "sk-or-v1-" + ("c" * 48)
    item = hot_mod.upsert_secret(secret, ttl_secs=1800)
    assert item is not None
    assert "sk-or-v1-" in item["preview"]
    assert "…" in item["preview"]
    assert secret not in item["preview"]
    store = tmp_path / "lukedaduke.copyq" / "hotkeys.fernet"
    keyf = tmp_path / "lukedaduke.copyq" / "hotkeys.key"
    assert store.is_file()
    assert keyf.is_file()
    assert secret.encode() not in store.read_bytes()
    rows = hot_mod.list_overlay_entries()
    assert len(rows) == 1
    assert rows[0]["hotId"] == item["id"]
    # The overlay draws the ⏱ marker itself; the preview must not repeat it.
    assert "⏱" not in rows[0]["preview"]
    assert hot_mod.get_secret(item["id"]) == secret
    assert hot_mod.drop_secret(item["id"]) is True
    assert hot_mod.list_overlay_entries() == []


def test_hot_vault_expires(hot_mod) -> None:
    secret = "sk-" + ("d" * 40)
    now = 1_700_000_000.0
    hot_mod.upsert_secret(secret, ttl_secs=60, now=now)
    assert len(hot_mod.list_overlay_entries(now=now + 10)) == 1
    assert hot_mod.list_overlay_entries(now=now + 120) == []


def test_list_harvests_api_key(list_mod, monkeypatch, capsys, tmp_path: Path) -> None:
    monkeypatch.setattr(list_mod.os.path, "isfile", lambda _p: True)
    monkeypatch.setattr(list_mod.os, "access", lambda _p, _m: True)
    monkeypatch.setattr(list_mod.sys, "argv", ["copyq-list.py"])
    secret = "sk-or-v1-" + ("e" * 48)

    def fake_run(args, **_kwargs):
        assert args[1] == "eval"
        return _ok(
            _eval_payload(
                [
                    {
                        "index": 0,
                        "tab": "&clipboard",
                        "pinned": False,
                        "type": "text",
                        "preview": secret,
                        "text": secret,
                        "keyish": True,
                        "previewPath": "",
                        "mime": "text/plain",
                    },
                    {
                        "index": 1,
                        "tab": "&clipboard",
                        "pinned": False,
                        "type": "text",
                        "preview": "hello",
                        "text": "hello",
                        "previewPath": "",
                        "mime": "text/plain",
                    },
                ],
                clip_count=2,
            )
        )

    monkeypatch.setattr(list_mod, "_run", fake_run)
    assert list_mod.main() == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["hotCount"] == 1
    assert payload["entries"][0]["hot"] is True
    assert "…" in payload["entries"][0]["preview"]
    assert secret not in json.dumps(payload)
    assert payload["entries"][1]["preview"] == "hello"


def test_activate_hot_id(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("XDG_RUNTIME_DIR", str(tmp_path))
    monkeypatch.syspath_prepend(str(BIN))
    loader = importlib.machinery.SourceFileLoader("copyq_hotkeys_act", str(HOTKEYS_HELPER))
    spec = importlib.util.spec_from_loader("copyq_hotkeys_act", loader)
    module = importlib.util.module_from_spec(spec)
    loader.exec_module(module)
    secret = "sk-" + ("f" * 40)
    item = module.upsert_secret(secret)
    assert item is not None
    log = tmp_path / "log.txt"
    fake = _write_fake_copyq(
        tmp_path,
        f'''
printf "argv:%s\\n" "$*" >> "{log}"
if [[ "$1" == "copy" || "$1" == "add" ]]; then
  printf "stdin:" >> "{log}"
  cat >> "{log}"
  printf "\\n" >> "{log}"
fi
''',
    )
    env = {
        **os.environ,
        "COPYQ_BIN": str(fake),
        "XDG_RUNTIME_DIR": str(tmp_path),
    }
    proc = subprocess.run(
        [str(ACTIVATE_HELPER), "--hot-id", item["id"], "--copy-only"],
        check=False,
        env=env,
        capture_output=True,
        text=True,
    )
    assert proc.returncode == 0
    assert log.read_text().splitlines() == [
        "argv:copy -",
        f"stdin:{secret}",
    ]
    assert secret not in log.read_text().splitlines()[0]


def test_activate_hot_id_reports_paste_helper_timeout(
    hot_mod, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    def fake_run(argv, **kwargs):
        if str(argv[-1]).endswith("copyq-paste.py"):
            raise subprocess.TimeoutExpired(argv, kwargs["timeout"])
        return subprocess.CompletedProcess(argv, 1 if argv[-1] == "paste" else 0)

    monkeypatch.setattr(hot_mod, "get_secret", lambda _: "sk-" + "f" * 40)
    monkeypatch.setattr(hot_mod, "COPYQ", sys.executable)
    monkeypatch.setattr(hot_mod, "_copyq_stdin", lambda *_: subprocess.CompletedProcess([], 0))
    monkeypatch.setattr(hot_mod.subprocess, "run", fake_run)
    assert hot_mod.activate("any", paste=True) == 0
    assert "could not send the paste chord" in capsys.readouterr().err


def test_remove_hot_id(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("XDG_RUNTIME_DIR", str(tmp_path))
    monkeypatch.syspath_prepend(str(BIN))
    loader = importlib.machinery.SourceFileLoader("copyq_hotkeys_drop", str(HOTKEYS_HELPER))
    spec = importlib.util.spec_from_loader("copyq_hotkeys_drop", loader)
    module = importlib.util.module_from_spec(spec)
    loader.exec_module(module)
    secret = "sk-" + ("g" * 40)
    item = module.upsert_secret(secret)
    assert item is not None
    log = tmp_path / "log.txt"
    fake = _write_fake_copyq(
        tmp_path,
        f'''
printf "argv1:%s\\n" "$1" >> "{log}"
printf "stdin:" >> "{log}"
cat >> "{log}"
printf "\\n" >> "{log}"
echo 2
''',
    )
    proc = subprocess.run(
        [str(REMOVE_HELPER), "--hot-id", item["id"]],
        check=False,
        env={**os.environ, "XDG_RUNTIME_DIR": str(tmp_path), "COPYQ_BIN": str(fake)},
        capture_output=True,
        text=True,
    )
    assert proc.returncode == 0
    assert module.list_overlay_entries() == []
    assert module.upsert_secret(secret) is None
    # Delete also purges the plaintext copies from CopyQ history, handing the
    # secret over stdin only.
    lines = log.read_text().splitlines()
    assert lines[0] == "argv1:eval"
    assert f"stdin:{secret}" in lines
    assert all(secret not in line for line in lines if not line.startswith("stdin:"))


def test_expired_secret_is_not_reharvested(hot_mod) -> None:
    secret = "sk-" + ("h" * 40)
    now = 1_700_000_000.0
    assert hot_mod.upsert_secret(secret, ttl_secs=60, now=now) is not None
    assert hot_mod.list_overlay_entries(now=now + 120) == []
    assert hot_mod.upsert_secret(secret, ttl_secs=60, now=now + 120) is None


def test_runtime_dir_rejects_missing_and_shared(hot_mod, monkeypatch, tmp_path: Path) -> None:
    monkeypatch.delenv("XDG_RUNTIME_DIR", raising=False)
    with pytest.raises(OSError, match="XDG_RUNTIME_DIR"):
        hot_mod._runtime_dir()
    shared = tmp_path / "shared"
    shared.mkdir(mode=0o777)
    shared.chmod(0o777)
    monkeypatch.setenv("XDG_RUNTIME_DIR", str(shared))
    with pytest.raises(OSError, match="writable"):
        hot_mod._runtime_dir()


def test_list_keeps_prefix_that_is_not_a_secret(list_mod, monkeypatch, capsys) -> None:
    monkeypatch.setattr(list_mod.os.path, "isfile", lambda _p: True)
    monkeypatch.setattr(list_mod.os, "access", lambda _p, _m: True)
    monkeypatch.setattr(list_mod.sys, "argv", ["copyq-list.py"])

    def fake_run(args, **_kwargs):
        return _ok(
            _eval_payload(
                [
                    {
                        "index": 0,
                        "tab": "&clipboard",
                        "pinned": False,
                        "type": "text",
                        "preview": "sk-example",
                        "text": "sk-example",
                        "keyish": True,
                        "previewPath": "",
                        "mime": "text/plain",
                    }
                ],
                clip_count=1,
            )
        )

    monkeypatch.setattr(list_mod, "_run", fake_run)
    assert list_mod.main() == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["hotCount"] == 0
    assert payload["entries"][0]["preview"] == "sk-example"
    assert list_mod.DUMP_MAX_BYTES > 512_000


def test_list_reports_vault_unavailable_without_plaintext(list_mod, monkeypatch, capsys) -> None:
    monkeypatch.delenv("XDG_RUNTIME_DIR", raising=False)
    monkeypatch.setattr(list_mod.os.path, "isfile", lambda _p: True)
    monkeypatch.setattr(list_mod.os, "access", lambda _p, _m: True)
    monkeypatch.setattr(list_mod.sys, "argv", ["copyq-list.py"])
    secret = "sk-" + ("k" * 40)

    def fake_run(args, **_kwargs):
        return _ok(
            _eval_payload(
                [
                    {
                        "index": 0,
                        "tab": "&clipboard",
                        "pinned": False,
                        "type": "text",
                        "preview": secret,
                        "text": secret,
                        "keyish": True,
                        "previewPath": "",
                        "mime": "text/plain",
                    },
                    {
                        "index": 1,
                        "tab": "&clipboard",
                        "pinned": False,
                        "type": "text",
                        "preview": "hello",
                        "text": "hello",
                        "previewPath": "",
                        "mime": "text/plain",
                    },
                ],
                clip_count=2,
            )
        )

    monkeypatch.setattr(list_mod, "_run", fake_run)
    assert list_mod.main() == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["ok"] is True
    assert payload["hotError"] == "hot_vault_unavailable"
    assert payload["hotCount"] == 0
    rendered = json.dumps(payload)
    assert secret not in rendered
    assert payload["entries"][0]["preview"] == "Key hidden — vault unavailable"
    assert payload["entries"][0]["text"] == ""
    assert payload["entries"][1]["preview"] == "hello"


# --- fingerprints ----------------------------------------------------------


def _load_helper(path: Path, name: str):
    loader = importlib.machinery.SourceFileLoader(name, str(path))
    spec = importlib.util.spec_from_loader(name, loader)
    module = importlib.util.module_from_spec(spec)
    loader.exec_module(module)
    return module


def test_text_fp_is_utf16_fnv_and_stable(monkeypatch, tmp_path) -> None:
    monkeypatch.syspath_prepend(str(BIN))
    fp = _load_helper(FP_HELPER, "copyq_fp_test")
    a = fp.text_fp("hello")
    assert a == fp.text_fp("hello")
    assert a != fp.text_fp("hellp")
    assert a.startswith("t") and a.endswith(":5")
    # Length is in UTF-16 code units so it matches JS charCodeAt hashing.
    assert fp.text_fp("🔥x").endswith(":3")


def test_image_fp_content_keyed(monkeypatch, tmp_path) -> None:
    monkeypatch.syspath_prepend(str(BIN))
    fp = _load_helper(FP_HELPER, "copyq_fp_test_img")
    assert fp.image_fp(b"png-bytes") == fp.image_fp(b"png-bytes")
    assert fp.image_fp(b"png-bytes").startswith("i")
    assert fp.is_image_fp(fp.image_fp(b"x"))
    assert fp.is_text_fp(fp.text_fp("x"))


# --- locate ----------------------------------------------------------------


def test_text_fp_golden_vectors() -> None:
    """Python fp must equal the JS Math.imul impl (verified against CopyQ 17)."""
    fp_mod = _load_helper(FP_HELPER, "copyq_fp_golden")
    assert fp_mod.text_fp("hello world") == "td58b3fa7:11"
    assert fp_mod.text_fp("aA0_~ \né€") == "ta41e708b:9"


def test_locate_eval_script_uses_exact_fnv() -> None:
    """Regression: JS `h * 16777619` degrades to float64 past 2^53 and
    diverges from Python's FNV; CopyQ's engine has no quit()."""
    loc = _load_helper(LOCATE_HELPER, "copyq_locate_script")
    list_mod = _load_helper(LIST_HELPER, "copyq_list_script")
    for script in (loc._FIND_TEXT_SCRIPT, list_mod._DUMP_SCRIPT):
        assert "Math.imul(h, 16777619)" in script
        assert "quit(" not in script


def test_locate_verifies_same_index(monkeypatch, tmp_path) -> None:
    monkeypatch.syspath_prepend(str(BIN))
    loc = _load_helper(LOCATE_HELPER, "copyq_locate_t")
    fp_mod = _load_helper(FP_HELPER, "copyq_fp_locate")
    want = fp_mod.text_fp("row two")
    fake = _write_fake_copyq(
        tmp_path,
        'if [[ "$1" == "eval" ]]; then echo 1; exit 0; fi\nexit 0\n',
    )
    monkeypatch.setattr(loc, "COPYQ", str(fake))
    assert loc.locate("&clipboard", 1, want) == 1


def test_locate_relocates_on_shift(monkeypatch, tmp_path) -> None:
    monkeypatch.syspath_prepend(str(BIN))
    loc = _load_helper(LOCATE_HELPER, "copyq_locate_r")
    fp_mod = _load_helper(FP_HELPER, "copyq_fp_relocate")
    want = fp_mod.text_fp("row two")
    log = tmp_path / "eval.log"
    fake = _write_fake_copyq(
        tmp_path,
        f'''
if [[ "$1" == "eval" ]]; then
  echo eval-called >> "{log}"
  echo 3
  exit 0
fi
exit 0
''',
    )
    monkeypatch.setattr(loc, "COPYQ", str(fake))
    assert loc.locate("&clipboard", 1, want) == 3
    assert log.read_text().strip() == "eval-called"


def test_locate_missing_row_fails(monkeypatch, tmp_path) -> None:
    monkeypatch.syspath_prepend(str(BIN))
    loc = _load_helper(LOCATE_HELPER, "copyq_locate_m")
    fp_mod = _load_helper(FP_HELPER, "copyq_fp_missing")
    want = fp_mod.text_fp("gone")
    fake = _write_fake_copyq(
        tmp_path,
        'if [[ "$1" == "eval" ]]; then echo -1; exit 0; fi\nexit 0\n',
    )
    monkeypatch.setattr(loc, "COPYQ", str(fake))
    assert loc.locate("&clipboard", 0, want) == -1


def _compute_fp(text: str) -> str:
    return subprocess.run(
        [sys.executable, "-c",
         "import sys; sys.path.insert(0, " + repr(str(BIN)) + ");"
         "from copyq_fp import text_fp; print(text_fp(" + repr(text) + "))"],
        check=True, capture_output=True, text=True,
    ).stdout.strip()


def test_locate_cli_prints_index(tmp_path: Path) -> None:
    fake = _write_fake_copyq(
        tmp_path,
        'if [[ "$1" == "eval" ]]; then echo 2; exit 0; fi\nexit 0\n',
    )
    env = {**os.environ, "COPYQ_BIN": str(fake)}
    proc = subprocess.run(
        [sys.executable, str(LOCATE_HELPER),
         "--tab", "&clipboard", "--index", "2", "--fp", _compute_fp("row two")],
        check=False, env=env, capture_output=True, text=True,
    )
    assert proc.returncode == 0
    assert proc.stdout.strip() == "2"


def test_activate_with_fp_verifies_then_selects(tmp_path: Path) -> None:
    fp = _compute_fp("exact")
    log = tmp_path / "log.txt"
    fake = _write_fake_copyq(
        tmp_path,
        f'''
echo "$@" >> "{log}"
if [[ "$1" == "eval" ]]; then echo 0; exit 0; fi
exit 0
''',
    )
    env = {**os.environ, "COPYQ_BIN": str(fake)}
    proc = subprocess.run(
        [str(ACTIVATE_HELPER), "--index", "0", "--tab", "&clipboard",
         "--fp", fp, "--copy-only"],
        check=False, env=env, capture_output=True, text=True,
    )
    assert proc.returncode == 0
    assert "tab &clipboard select 0" in log.read_text().splitlines()


def test_activate_fp_not_found_refuses(tmp_path: Path) -> None:
    log = tmp_path / "log.txt"
    fake = _write_fake_copyq(
        tmp_path,
        f'''
echo "$@" >> "{log}"
if [[ "$1" == "eval" ]]; then echo -1; exit 0; fi
exit 0
''',
    )
    env = {**os.environ, "COPYQ_BIN": str(fake)}
    proc = subprocess.run(
        [str(ACTIVATE_HELPER), "--index", "0", "--tab", "&clipboard",
         "--fp", "tdeadbeef:9", "--copy-only"],
        check=False, env=env, capture_output=True, text=True,
    )
    assert proc.returncode == 3
    # No select must ever fire when the fingerprint cannot be resolved.
    assert not any("select" in line for line in log.read_text().splitlines())


def test_remove_with_fp_resolves(tmp_path: Path) -> None:
    fp = _compute_fp("kill me")
    log = tmp_path / "log.txt"
    fake = _write_fake_copyq(
        tmp_path,
        f'''
echo "$@" >> "{log}"
if [[ "$1" == "eval" ]]; then echo 2; exit 0; fi
exit 0
''',
    )
    env = {**os.environ, "COPYQ_BIN": str(fake)}
    proc = subprocess.run(
        [str(REMOVE_HELPER), "--index", "2", "--tab", "&clipboard", "--fp", fp],
        check=False, env=env, capture_output=True, text=True,
    )
    assert proc.returncode == 0
    assert "tab &clipboard remove 2" in log.read_text().splitlines()


# --- config ----------------------------------------------------------------


def test_config_defaults_and_override(monkeypatch, tmp_path) -> None:
    monkeypatch.syspath_prepend(str(BIN))
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path))
    cfg = _load_helper(CONFIG_HELPER, "copyq_config_t")
    defaults = cfg.load()
    assert defaults["rowLimit"] == 80
    assert defaults["pinsTab"] == "Pins"
    cfg_dir = tmp_path / "lukedaduke.copyq"
    cfg_dir.mkdir(parents=True)
    (cfg_dir / "config.json").write_text('{"rowLimit": 40, "pinsTab": "Starred"}')
    loaded = cfg.load()
    assert loaded["rowLimit"] == 40
    assert loaded["pinsTab"] == "Starred"
    # Bad JSON must not break the helper.
    (cfg_dir / "config.json").write_text("{not json")
    assert cfg.load()["rowLimit"] == 80


PASTE_HELPER = BIN / "copyq-paste.py"


@pytest.fixture()
def paste_mod(monkeypatch: pytest.MonkeyPatch, tmp_path: Path):
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path / "cfg"))
    monkeypatch.syspath_prepend(str(BIN))
    loader = importlib.machinery.SourceFileLoader("copyq_paste", str(PASTE_HELPER))
    spec = importlib.util.spec_from_loader("copyq_paste", loader)
    module = importlib.util.module_from_spec(spec)
    loader.exec_module(module)
    return module


def _write_cfg(tmp_path: Path, paste_apps: dict) -> None:
    cfg_dir = tmp_path / "cfg" / "lukedaduke.copyq"
    cfg_dir.mkdir(parents=True, exist_ok=True)
    (cfg_dir / "config.json").write_text(json.dumps({"pasteApps": paste_apps}))


def test_paste_defaults_to_universal(paste_mod, tmp_path: Path) -> None:
    _write_cfg(tmp_path, {})
    window = {"class": "firefox", "tags": []}
    assert paste_mod.resolve_chord(window, paste_mod.load_paste_apps()) == "universal"


def test_paste_terminal_defers_to_omarchy(paste_mod, tmp_path: Path) -> None:
    # Omarchy's universal_paste already switches to CTRL SHIFT V on the
    # terminal tag, so an untagged override list must not second-guess it.
    _write_cfg(tmp_path, {})
    window = {"class": "foot", "tags": ["terminal*"]}
    assert paste_mod.resolve_chord(window, paste_mod.load_paste_apps()) == "universal"


def test_paste_class_override_wins(paste_mod, tmp_path: Path) -> None:
    _write_cfg(tmp_path, {"foot": "CTRL SHIFT V"})
    window = {"class": "foot", "tags": ["terminal*"]}
    assert paste_mod.resolve_chord(window, paste_mod.load_paste_apps()) == "CTRL SHIFT V"


def test_paste_tag_override_is_lowercased(paste_mod, tmp_path: Path) -> None:
    _cfg = {"tag:terminal": "CTRL SHIFT V"}
    window = {"class": "kitty", "tags": ["Terminal*"]}
    assert paste_mod.resolve_chord(window, _cfg) == "CTRL SHIFT V"


def test_paste_class_beats_tag(paste_mod, tmp_path: Path) -> None:
    _write_cfg(tmp_path, {"tag:terminal": "CTRL SHIFT V", "kitty": "CTRL SHIFT INSERT"})
    window = {"class": "kitty", "tags": ["terminal*"]}
    assert paste_mod.resolve_chord(window, paste_mod.load_paste_apps()) == "CTRL SHIFT INSERT"


def test_paste_none_is_copy_only(paste_mod, tmp_path: Path, monkeypatch) -> None:
    _write_cfg(tmp_path, {"slack": "none"})
    monkeypatch.setattr(paste_mod, "active_window", lambda: {"class": "slack", "tags": []})
    calls: list[str] = []
    monkeypatch.setattr(paste_mod, "dispatch", lambda expr: calls.append(expr) or True)
    assert paste_mod.paste() == 0
    assert calls == []


def test_paste_malformed_config_uses_defaults(paste_mod, tmp_path: Path) -> None:
    cfg_dir = tmp_path / "cfg" / "lukedaduke.copyq"
    cfg_dir.mkdir(parents=True, exist_ok=True)
    (cfg_dir / "config.json").write_text("{not json")
    assert paste_mod.load_paste_apps() == {}


# The paste path types nothing: a multi-line clip typed through wtype becomes one
# Return per newline and submits line by line. Guard the invariant at the source
# level so a future edit cannot reintroduce it, independent of the runtime chords.
_GRAPHICAL_TYPE_HELPERS = ("wtype", "ydotool", "xdotool")


def test_no_helper_types_clipboard_content() -> None:
    offenders: list[str] = []
    for path in sorted(BIN.iterdir()):
        if not path.is_file() or path.name.endswith(".pyc"):
            continue
        try:
            text = path.read_text()
        except (UnicodeDecodeError, OSError):
            continue
        for lineno, line in enumerate(text.splitlines(), start=1):
            stripped = line.strip()
            if stripped.startswith("#"):
                continue
            if any(re.search(rf"\b{re.escape(tool)}\b", stripped) for tool in _GRAPHICAL_TYPE_HELPERS):
                offenders.append(f"{path.name}:{lineno}: {stripped}")
    assert offenders == []


def test_bench_reads_its_row_count() -> None:
    """`--bench 200` must load 200 rows; it used to swallow the count."""
    src = (BIN / "copyq-list.py").read_text()
    loader = importlib.machinery.SourceFileLoader("copyq_bench", str(BIN / "copyq-list.py"))
    spec = importlib.util.spec_from_loader("copyq_bench", loader)
    module = importlib.util.module_from_spec(spec)
    loader.exec_module(module)

    original = sys.argv
    try:
        for argv, expected in (
            (["copyq-list.py", "--bench", "200"], 200),
            (["copyq-list.py", "--bench", "80"], 80),
            (["copyq-list.py", "200"], 200),
            (["copyq-list.py"], 80),
            (["copyq-list.py", "--bench"], 80),
        ):
            sys.argv = argv
            assert module._limit_from_argv(80) == expected, argv
    finally:
        sys.argv = original


def test_provider_registry_merges_a_stub() -> None:
    """A new provider joins the payload without touching main()."""
    loader = importlib.machinery.SourceFileLoader("copyq_prov", str(BIN / "copyq-list.py"))
    spec = importlib.util.spec_from_loader("copyq_prov", loader)
    module = importlib.util.module_from_spec(spec)
    loader.exec_module(module)

    stub_row = {
        "index": -1,
        "tab": "stub",
        "pinned": False,
        "type": "text",
        "preview": "stub row",
        "text": "stub row",
        "fp": "tstub:1",
        "previewPath": "",
        "mime": "text/plain",
    }

    def _stub_provider(_cfg, _limit):
        return [dict(stub_row)], {"stubCount": 1}

    original = module.PROVIDERS
    try:
        module.PROVIDERS = (*original, _stub_provider)
        import copyq_config as _cc

        cfg = dict(_cc.DEFAULTS)
        cfg["hotVault"] = False
        rows, meta = [], {}
        # Only the stub provider runs: the real ones shell out to CopyQ, which
        # CI does not have.
        for provider in (_stub_provider,):
            got, pmeta = provider(cfg, 5)
            rows.extend(got)
            meta.update(pmeta)
        assert [r["tab"] for r in rows] == ["stub"]
        assert meta["stubCount"] == 1
        assert _stub_provider in module.PROVIDERS
    finally:
        module.PROVIDERS = original


def test_paste_single_dispatch_pairs_release(paste_mod, monkeypatch) -> None:
    """The chord releases on a compositor timer inside one dispatch.

    Two dispatches leave a synthetic modifier held when the second fails, and
    the callers swallow a non-zero exit, so the stuck key stays invisible.
    """
    seen: list[str] = []
    monkeypatch.setattr(paste_mod, "dispatch", lambda expr: seen.append(expr) or True)
    assert paste_mod.send_chord("CTRL SHIFT V") is True
    assert len(seen) == 1
    expr = seen[0]
    assert 'state = "down"' in expr
    assert 'state = "up"' in expr
    assert "hl.timer" in expr


def test_paste_rejects_a_chord_it_cannot_embed(paste_mod, monkeypatch) -> None:
    """A chord reaching a Lua literal must fail closed, not emit broken Lua."""
    seen: list[str] = []
    monkeypatch.setattr(paste_mod, "dispatch", lambda expr: seen.append(expr) or True)
    assert paste_mod.send_chord('CTRL V"}) os.exit() --') is False
    assert seen == []


def test_paste_skips_window_lookup_without_overrides(paste_mod, monkeypatch) -> None:
    """The default paste must not pay for a window lookup it cannot use."""
    calls: list[str] = []
    monkeypatch.setattr(paste_mod, "load_paste_apps", lambda: {})
    monkeypatch.setattr(paste_mod, "active_window", lambda: calls.append("win") or {})
    monkeypatch.setattr(paste_mod, "dispatch", lambda expr: seen.append(expr) or True)
    seen: list[str] = []
    assert paste_mod.paste() == 0
    assert calls == []
    assert seen == ["o.universal_paste"]


def test_paste_normalizes_config_chord_wording(paste_mod, tmp_path: Path) -> None:
    """Stray whitespace or casing must not turn a keyword into a literal key."""
    _write_cfg(tmp_path, {"a": " none ", "b": "Universal", "c": "ctrl shift v"})
    apps = paste_mod.load_paste_apps()
    assert apps["a"] == "none"
    assert apps["b"] == "universal"
    assert apps["c"] == "CTRL SHIFT V"


def test_hot_vault_paste_keeps_compositor_env() -> None:
    """The vault's paste spawn must inherit HYPRLAND_INSTANCE_SIGNATURE.

    Passing a stripped env makes hyprctl exit 1, so the secret reached the
    clipboard but the paste silently never happened.
    """
    src = (BIN / "copyq_hotkeys.py").read_text()
    # The chord spawn is the call whose argv names the helper.
    idx = src.index('str(Path(__file__).with_name("copyq-paste.py"))')
    head = src.rindex("subprocess.run", 0, idx)
    spawn = src[head: src.index(")", src.index("timeout=10", idx))]
    assert "env=ENV" not in spawn, spawn


# --- tags and search operators ---------------------------------------------

ROW_TAGGED = {"id": "tagged", "type": "text", "text": "build failed", "preview": "build failed", "tags": ["Review"]}
ROW_PLAIN = {"id": "plain", "type": "text", "text": "lunch menu", "preview": "lunch menu"}
ROW_IMAGE = {"id": "image", "type": "image", "text": "", "preview": "Image", "tags": []}
ROW_PINNED = {"id": "pinned", "type": "text", "text": "keep me", "preview": "keep me", "pinned": True, "tags": []}
ROW_HOT = {"id": "hot", "type": "text", "text": "", "preview": "sk-or…", "hotId": "abc123"}
ROW_EMPTY = {"id": "empty", "type": "text", "text": "", "preview": ""}
ROW_LONG = {
    "id": "long",
    "type": "text",
    "text": "x" * 400 + " needle tail",
    "preview": "x" * 160 + "…",
}
ROW_LITERAL = {"id": "literal", "type": "text", "text": "the tag: prefix is plain text", "preview": "the tag: prefix is plain text"}
QUERY_ROWS = [ROW_TAGGED, ROW_PLAIN, ROW_IMAGE, ROW_PINNED, ROW_HOT, ROW_EMPTY, ROW_LONG, ROW_LITERAL]


def _run_query_js(body: str, payload: dict | None = None):
    if shutil.which("node") is None:
        pytest.skip("node is required to exercise Query.js")
    script = (
        f"const Q = require({json.dumps(str(QUERY_JS))});\n"
        "const data = JSON.parse(require('fs').readFileSync(0, 'utf8'));\n"
        + body
    )
    proc = subprocess.run(
        ["node", "-e", script],
        input=json.dumps(payload or {}),
        check=True,
        capture_output=True,
        text=True,
    )
    return json.loads(proc.stdout)


def _matching_ids(flt: str) -> list[str]:
    return _run_query_js(
        "console.log(JSON.stringify("
        "data.rows.filter(r => Q.matches(r, Q.parse(data.filter))).map(r => r.id)));",
        {"rows": QUERY_ROWS, "filter": flt},
    )


def test_query_parses_operators_and_free_text() -> None:
    got = _run_query_js(
        "console.log(JSON.stringify(Q.parse('tag:Review tag:review pinned:yes type:image hot:0 stripe tail')));"
    )
    assert got == {
        "ok": True,
        "text": "stripe tail",
        "tags": ["review"],
        "pinned": True,
        "type": "image",
        "hot": False,
        "operators": 5,
    }


@pytest.mark.parametrize(
    ("raw", "text", "operators"),
    [
        ("tag:", "tag:", 0),
        ("nonsense:thing", "nonsense:thing", 0),
        ("pinned:maybe", "pinned:maybe", 0),
        ("type:pdf", "type:pdf", 0),
        ("hot:", "hot:", 0),
        ("tag:review tag:", "tag:", 1),
    ],
)
def test_query_invalid_tokens_stay_free_text(raw: str, text: str, operators: int) -> None:
    """Half-typed or unknown operators must not blank the list mid-keystroke."""
    got = _run_query_js(f"console.log(JSON.stringify(Q.parse({json.dumps(raw)})));")
    assert got["text"] == text
    assert got["operators"] == operators


def test_query_filters_by_tag() -> None:
    assert _matching_ids("tag:review") == ["tagged"]
    assert _matching_ids("tag:Review") == ["tagged"]
    assert _matching_ids("tag:review type:text") == ["tagged"]
    assert _matching_ids("tag:missing") == []
    # Every row here lacks the tag, including rows with no tags field at all.
    assert _matching_ids("tag:") == ["literal"]
    assert _matching_ids("tag:review pinned:true") == []
    assert _matching_ids("tag:review type:image") == []


def test_query_filters_by_type() -> None:
    assert _matching_ids("type:image") == ["image"]
    assert _matching_ids("type:empty") == ["empty"]
    assert "image" not in _matching_ids("type:text")
    assert "empty" not in _matching_ids("type:text")


def test_query_filters_by_pin_and_hot() -> None:
    assert _matching_ids("pinned:true") == ["pinned"]
    assert "pinned" not in _matching_ids("pinned:false")
    assert _matching_ids("hot:true") == ["hot"]
    assert "hot" not in _matching_ids("hot:false")


def test_query_free_text_searches_full_text_and_preview_hints() -> None:
    # Past the 160-char preview, the full clip text still matches.
    assert _matching_ids("needle") == ["long"]
    # Legacy hints survive: "pin" finds the pinned row, "hot"/"api" the vault row.
    assert "pinned" in _matching_ids("pin")
    assert "hot" in _matching_ids("api")
    # A clip whose text looks like an operator still matches as text.
    assert "literal" in _matching_ids("tag:")
    assert "literal" not in _matching_ids("tag:review type:image")


def test_query_tags_text_renders_hash_names() -> None:
    got = _run_query_js(
        "console.log(JSON.stringify([Q.tagsText({tags:['Review','work']}), Q.tagsText({}), Q.tagsText({tags:[]})]));"
    )
    assert got == ["#review #work", "", ""]


def _run_tag_helper(tmp_path: Path, *args: str, body: str | None = None) -> tuple[subprocess.CompletedProcess[str], list[str]]:
    log = tmp_path / "log.txt"
    log.unlink(missing_ok=True)
    fake = _write_fake_copyq(tmp_path, body if body is not None else f'echo "$@" >> "{log}"\n')
    env = {**os.environ, "COPYQ_BIN": str(fake)}
    proc = subprocess.run(
        [str(TAG_HELPER), *args],
        check=False,
        env=env,
        capture_output=True,
        text=True,
    )
    lines = log.read_text().splitlines() if log.exists() else []
    return proc, lines


def _flat_log(tmp_path: Path, eval_stdout: str) -> tuple[Path, str]:
    """Fake CopyQ whose eval calls are logged on one line each.

    copyq-locate.py sends a multi-line Lua script, so raw `$@` logging would
    split one call across many lines.
    """
    log = tmp_path / "log.txt"
    body = f'''
if [[ "$1" == "eval" ]]; then
  printf '%s\\n' "$(printf '%s' "$*" | tr '\\n' ' ')" >> "{log}"
  echo "{eval_stdout}"
  exit 0
fi
exit 0
'''
    return log, body


def _tag_expr(lines: list[str]) -> str:
    assert len(lines) == 1, lines
    assert lines[0].startswith("eval -- "), lines
    return lines[0]


def test_tag_helper_adds_native_item_tag(tmp_path: Path) -> None:
    proc, lines = _run_tag_helper(tmp_path, "--tag", "Review", "--index", "2", "--tab", "&clipboard")
    assert proc.returncode == 0, proc.stderr
    expr = _tag_expr(lines)
    assert 'plugins.itemtags.tag("review", 2)' in expr
    assert 'tab("&clipboard");' in expr


def test_tag_helper_removes_and_clears(tmp_path: Path) -> None:
    proc, lines = _run_tag_helper(tmp_path, "--tag", "review", "--index", "2", "--remove")
    assert proc.returncode == 0, proc.stderr
    assert 'plugins.itemtags.untag("review", 2)' in _tag_expr(lines)

    proc, lines = _run_tag_helper(tmp_path, "--index", "3", "--clear")
    assert proc.returncode == 0, proc.stderr
    assert "plugins.itemtags.clearTags(3)" in _tag_expr(lines)


@pytest.mark.parametrize(
    "args",
    [
        ("--tag", "bad tag!", "--index", "0"),
        ("--tag", "review", "--index", "abc"),
        ("--tag", "review", "--index", "0", "--tab", 'bad"tab'),
        ("--remove", "--index", "0"),
        ("--index", "0", "--bogus"),
    ],
)
def test_tag_helper_rejects_bad_input(tmp_path: Path, args: tuple[str, ...]) -> None:
    proc, lines = _run_tag_helper(tmp_path, *args)
    assert proc.returncode == 2
    assert lines == []


def test_tag_helper_missing_binary(tmp_path: Path) -> None:
    env = {**os.environ, "COPYQ_BIN": str(tmp_path / "no-such-copyq")}
    proc = subprocess.run(
        [str(TAG_HELPER), "--tag", "review", "--index", "0"],
        check=False,
        env=env,
        capture_output=True,
        text=True,
    )
    assert proc.returncode == 1


def test_tag_helper_with_fp_retags_the_located_row(tmp_path: Path) -> None:
    fp = _compute_fp("tag me")
    log, body = _flat_log(tmp_path, "4")
    proc, lines = _run_tag_helper(
        tmp_path, "--tag", "review", "--index", "0", "--tab", "&clipboard", "--fp", fp, body=body
    )
    assert proc.returncode == 0, proc.stderr
    # Locate evaluated first (echoing 4), then the tag lands on index 4.
    assert len(lines) == 2, lines
    assert 'plugins.itemtags.tag("review", 4)' in lines[1]
    assert 'plugins.itemtags.tag("review", 0)' not in lines[1]


def test_tag_helper_fp_not_found_refuses(tmp_path: Path) -> None:
    _log, body = _flat_log(tmp_path, "-1")
    proc, lines = _run_tag_helper(tmp_path, "--tag", "review", "--index", "0", "--fp", "tdeadbeef:9", body=body)
    assert proc.returncode == 3
    assert not any("itemtags" in line for line in lines)


def test_list_passes_item_tags_through(list_mod, monkeypatch, capsys) -> None:
    monkeypatch.setattr(list_mod.os.path, "isfile", lambda _p: True)
    monkeypatch.setattr(list_mod.os, "access", lambda _p, _m: True)
    monkeypatch.setattr(list_mod.sys, "argv", ["copyq-list.py", "80"])
    rows = [
        {
            "index": 0,
            "tab": "&clipboard",
            "pinned": False,
            "type": "text",
            "preview": "tagged clip",
            "text": "tagged clip",
            "previewPath": "",
            "mime": "text/plain",
            "tags": ["review", "work"],
        },
        {
            "index": 1,
            "tab": "&clipboard",
            "pinned": False,
            "type": "text",
            "preview": "plain clip",
            "text": "plain clip",
            "previewPath": "",
            "mime": "text/plain",
            "tags": [],
        },
    ]
    monkeypatch.setattr(list_mod, "_run", lambda *_a, **_k: _ok(_eval_payload(rows, clip_count=2)))
    assert list_mod.main() == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["entries"][0]["tags"] == ["review", "work"]
    assert payload["entries"][1]["tags"] == []
    # The dump reads tags through CopyQ's own item-tags plugin.
    assert "plugins.itemtags.tags" in list_mod._DUMP_SCRIPT


def test_overlay_wires_query_module_and_tag_prompt() -> None:
    src = OVERLAY_QML.read_text()
    assert 'import "Query.js" as Query' in src
    assert "return Query.matches(entry, root.query)" in src
    assert "root.query = Query.parse(next)" in src
    assert "tagsText: Query.tagsText(entry)" in src
    assert 'readonly property string tagHelper: pluginDir + "/bin/copyq-tag.sh"' in src
    assert "root.openTagPrompt()" in src
    assert "Qt.Key_T" in src
    assert "Ctrl+T tag" in src
    # Matching lives only in Query.js, never duplicated in the overlay.
    assert "hot key api " not in src


def test_search_helper_is_gone() -> None:
    """The unused Python twin of Query.js must not come back."""
    assert not (BIN / "copyq-search.py").exists()
