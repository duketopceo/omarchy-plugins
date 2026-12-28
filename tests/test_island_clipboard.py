"""Island 0.8.0 U5: the Clipboard section reads the owner's CopyQ plugin (lukedaduke.copyq), never CopyQ directly."""
import json
import os
import shutil
import subprocess
import textwrap
from pathlib import Path

import pytest

PLUGIN = Path(__file__).resolve().parents[1] / "plugins/io.github.duketopceo.island"
HELPER = PLUGIN / "bin/island-clipboard"
NODE = shutil.which("node")


def fake(*parts):
    """A token-shaped test string built from fragments, so the source holds no
    literal token for secret scanners to flag. Every value here is fake."""
    return "".join(parts)


def fake_copyq(tmp_path, entries):
    """A stand-in copyq for the helper's hidden-format read: it answers the
    indices of the wanted rows that are still there and not marked hidden."""
    there = [[e["index"], e["fp"]] for e in entries if e.get("tab") == "&clipboard" and not e.get("hidden")]
    path = tmp_path / "copyq"
    path.write_text(textwrap.dedent(f"""\
        #!/usr/bin/env python3
        import json, re, sys
        want = json.loads(re.search(r"var want = (.*);", sys.argv[-1]).group(1))
        print(json.dumps([n for n, fp in want if [n, fp] in {there!r}]))
    """))
    path.chmod(0o755)


def fake_home(tmp_path, entries, activate_exit=0, pins=0):
    """A HOME with a stand-in lukedaduke.copyq plugin whose helpers record their argv."""
    bindir = tmp_path / ".config/omarchy/plugins/lukedaduke.copyq/bin"
    bindir.mkdir(parents=True)
    log = tmp_path / "calls.log"
    (bindir / "copyq-list.py").write_text(textwrap.dedent(f"""\
        #!/usr/bin/env python3
        import json, sys
        open({str(log)!r}, "a").write("list " + " ".join(sys.argv[1:]) + "\\n")
        entries = json.loads({json.dumps(json.dumps(entries))})
        if {pins}:
            # Like the real helper: pins use the limit first, history keeps at least one row.
            limit = int(sys.argv[1])
            pinned = [e for e in entries if e.get("pinned")][:limit]
            entries = pinned + [e for e in entries if not e.get("pinned")][:max(1, limit - len(pinned))]
        print(json.dumps({{"ok": True, "pinCount": {pins}, "entries": entries}}))
    """))
    (bindir / "copyq-activate.sh").write_text(textwrap.dedent(f"""\
        #!/bin/bash
        echo "activate $*" >> {str(log)!r}
        exit {activate_exit}
    """))
    for f in bindir.iterdir():
        f.chmod(0o755)
    fake_copyq(tmp_path, entries)
    return log


def run(tmp_path, *args):
    env = dict(os.environ, HOME=str(tmp_path), COPYQ_BIN=str(tmp_path / "copyq"))
    r = subprocess.run([str(HELPER), *args], check=False, capture_output=True, text=True, timeout=20, env=env)
    return r.returncode, json.loads(r.stdout)


def text(i, t, **kw):
    row = {"index": i, "tab": "&clipboard", "type": "text", "mime": "text/plain", "fp": f"t{i:x}:{len(t)}", "text": t}
    row.update(kw)
    return row


def test_three_newest_text_rows(tmp_path):
    fake_home(tmp_path, [text(0, "alpha"), text(1, "beta"), text(2, "gamma"), text(3, "delta")])
    code, out = run(tmp_path, "list")
    assert code == 0 and out["ok"] is True
    assert [r["text"] for r in out["rows"]] == ["alpha", "beta", "gamma"]
    assert out["rows"][0] == {"index": 0, "fp": "t0:5", "text": "alpha"}


def test_secret_moved_to_the_hot_vault_never_reaches_the_section(tmp_path):
    # The CopyQ plugin's classify_secret moved an sk-or- key into its hot tab with empty text.
    hot = {"index": -1, "tab": "hot", "type": "text", "fp": "", "text": "", "hot": False}
    fake_home(tmp_path, [hot, text(1, "one"), text(2, "two"), text(3, "three")])
    _, out = run(tmp_path, "list")
    assert [r["text"] for r in out["rows"]] == ["one", "two", "three"]


def test_hidden_row_is_dropped_and_the_next_fills_in(tmp_path):
    # copyq-list.py reports a hidden clip as plain text; only CopyQ knows it is hidden.
    fake_home(tmp_path, [text(0, "a"), text(1, "pw", hidden=True), text(2, "b"), text(3, "c")])
    _, out = run(tmp_path, "list")
    assert [r["text"] for r in out["rows"]] == ["a", "b", "c"]


def test_nothing_is_listed_when_hidden_cannot_be_checked(tmp_path):
    fake_home(tmp_path, [text(0, "a")])
    (tmp_path / "copyq").write_text("#!/bin/sh\nexit 1\n")
    _, out = run(tmp_path, "list")
    assert out == {"ok": False, "rows": []}


def test_pins_do_not_use_up_the_history_budget(tmp_path):
    pinned = [text(i, f"pin {i}", tab="Pins", pinned=True) for i in range(10)]
    log = fake_home(tmp_path, pinned + [text(0, "one"), text(1, "two"), text(2, "three")], pins=10)
    _, out = run(tmp_path, "list")
    assert [r["text"] for r in out["rows"]] == ["one", "two", "three"]
    assert log.read_text().splitlines() == ["list 10", "list 20"]


FAKE_COPYQ_JS = """
const items = ITEMS;
let cur = "";
const args = process.argv.slice(2);
if (args[0] !== "eval") process.exit(1);
const tab = n => { cur = n };
const list = () => items[cur] || [];
const count = () => list().length;
const read = (a, b) => a === "?" ? list()[b].formats.join("\\n") + "\\n" : list()[a].text;
const str = String;
const print = s => process.stdout.write(s);
eval(args[args.length - 1]);
"""


def test_real_producer_contract_drops_a_hidden_clip(tmp_path):
    """The owner's real copyq-list.py, with a fake CopyQ that runs both eval scripts."""
    if NODE is None:
        pytest.skip("node not installed")
    pytest.importorskip("cryptography")   # copyq-list.py imports it
    plain = ["text/plain"]
    items = {"&clipboard": [
        {"text": "first", "formats": plain},
        {"text": "do not show", "formats": plain + ["application/x-copyq-hidden"]},
        {"text": "second", "formats": plain},
    ]}
    bindir = tmp_path / ".config/omarchy/plugins/lukedaduke.copyq/bin"
    shutil.copytree(PLUGIN.parent / "lukedaduke.copyq/bin", bindir, ignore=shutil.ignore_patterns("__pycache__"))
    copyq = tmp_path / "copyq"
    copyq.write_text(f"#!{NODE}\n" + FAKE_COPYQ_JS.replace("ITEMS", json.dumps(items)))
    copyq.chmod(0o755)
    env = dict(os.environ, HOME=str(tmp_path), COPYQ_BIN=str(copyq),
               XDG_CONFIG_HOME=str(tmp_path / "config"), XDG_RUNTIME_DIR=str(tmp_path))
    r = subprocess.run([str(HELPER), "list"], check=True, capture_output=True, text=True, timeout=20, env=env)
    assert [row["text"] for row in json.loads(r.stdout)["rows"]] == ["first", "second"]


def test_image_row_is_skipped(tmp_path):
    img = {"index": 0, "tab": "&clipboard", "type": "image", "mime": "image/png", "fp": "i1:2", "text": ""}
    fake_home(tmp_path, [img, text(1, "x"), text(2, "y"), text(3, "z")])
    _, out = run(tmp_path, "list")
    assert [r["text"] for r in out["rows"]] == ["x", "y", "z"]


def test_missing_copyq_plugin_reports_not_ok(tmp_path):
    code, out = run(tmp_path, "list")
    assert code == 0 and out == {"ok": False, "rows": []}


def test_copy_back_uses_the_fingerprint_checked_activate(tmp_path):
    log = fake_home(tmp_path, [])
    code, out = run(tmp_path, "copy", "2", "t2:5")
    assert code == 0 and out == {"ok": True}
    assert "activate --copy-only --index 2 --fp t2:5" in log.read_text()


def test_copy_back_with_a_stale_fingerprint_copies_nothing(tmp_path):
    fake_home(tmp_path, [], activate_exit=3)
    _, out = run(tmp_path, "copy", "2", "t2:5")
    assert out == {"ok": False, "stale": True}


@pytest.mark.parametrize("args", [("copy", "2;rm", "t2:5"), ("copy", "-1", "t2:5"), ("copy", "2", "$(x)")])
def test_copy_back_refuses_malformed_arguments(tmp_path, args):
    log = fake_home(tmp_path, [])
    _, out = run(tmp_path, *args)
    assert out["ok"] is False
    assert not log.exists() or "activate" not in log.read_text()


def js(expr):
    if NODE is None:
        pytest.skip("node not installed")
    prog = f"const C = require({json.dumps(str(PLUGIN / 'Clipboard.js'))}); console.log(JSON.stringify({expr}))"
    return json.loads(subprocess.run([NODE, "-e", prog], capture_output=True, text=True, check=True, timeout=20).stdout)


def test_rows_collapse_to_one_line():
    rows = js('C.rows({ok: true, rows: [{index: 0, fp: "t0:9", text: "a\\n  b\\tc  "}]})')
    assert rows == [{"index": 0, "fp": "t0:9", "label": "a b c"}]


def test_rows_from_a_failed_read_are_empty():
    assert js("C.rows({ok: false, rows: []})") == []
    assert js("C.rows(null)") == []


def _code(name):
    import re as _re
    return "\n".join(_re.sub(r"//.*", "", line) for line in (PLUGIN / name).read_text().splitlines())


def test_service_reads_the_clipboard_on_demand_only():
    # Home commits its rows when the card opens, so a background poll would read
    # data nothing shows: reads happen at load, on open and close, and after a copy.
    src = _code("Island.qml")
    block = src.split("id: clipboardSrc", 1)[1].split("}", 1)[0]
    assert "interval:" not in block and "active:" not in block
    assert '"omarchy-shell", "shell", "toggle", "lukedaduke.copyq"' in src


def test_home_commits_the_clipboard_section_with_the_card_height():
    src = _code("HomePage.qml")
    assert "page.clipRows = page.island && page.island.clipboardRows" in src
    assert "page.clipHeight(page.clipRows)" in src
    assert "visible: page.clipRows.length > 0" in src
    assert "page.clipCap = page.clipRows.length" in src


def test_clipboard_setting_defaults_on_and_is_listed():
    assert "clipboard: true" in _code("Settings.js")
    assert '{ key: "clipboard", label: "Clipboard" }' in _code("SettingsGroups.js")


def test_clips_are_prefetched_so_the_first_open_counts_them():
    src = _code("Island.qml")
    assert "if (!root.opened) { root.refreshClipboard(); return }" in src
    assert "running: true; onTriggered: root.refreshClipboard()" in src


@pytest.mark.parametrize("secret", [
    fake("ey", "JhbGciOiJIUzI1NiJ9", ".", "eyJzdWIiOiIxMjM0NTY3ODkwIn0", ".", "dozjgNryP4J3jVmNHl0w5N_XgL0n3I9PlFUP0THsR8U"),
    fake("sk-", "ant-api03-", "AbCdEfGhIjKlMnOpQrStUvWx"),
    fake("gh", "p_", "AbCdEfGhIjKlMnOpQrStUvWxYz0123456789"),
    "0123456789abcdef0123456789abcdef0123456789abcdef0123456789abcdef",
    "dGhpcyBpcyBhIGxvbmcgYmFzZTY0IGVuY29kZWQgdG9rZW4gdmFsdWU=",
    fake("ey", "JzdWIiOiJ0ZXN0LXVzZXIiLCJhdWQiOiJ0ZXN0In0x"),   # a JWT cut before its first dot
])
def test_token_shaped_clips_never_reach_the_section(tmp_path, secret):
    fake_home(tmp_path, [text(0, secret), text(1, "one"), text(2, "two"), text(3, "three")])
    _, out = run(tmp_path, "list")
    assert [r["text"] for r in out["rows"]] == ["one", "two", "three"]


def test_ordinary_text_and_links_still_show(tmp_path):
    rows = ["gh pr merge 96 --merge", "https://x.com/a/status/1000000000000000001", "Meeting notes for Friday"]
    fake_home(tmp_path, [text(i, t) for i, t in enumerate(rows)])
    _, out = run(tmp_path, "list")
    assert [r["text"] for r in out["rows"]] == rows


def test_pinned_rows_are_skipped_so_copy_back_targets_history(tmp_path):
    pin = text(0, "pinned note", tab="&pins", pinned=True)
    fake_home(tmp_path, [pin, text(0, "one"), text(1, "two"), text(2, "three")])
    _, out = run(tmp_path, "list")
    assert [r["text"] for r in out["rows"]] == ["one", "two", "three"]


def test_copied_label_follows_the_helpers_answer():
    island = _code("Island.qml")
    assert "ok: !!reply && reply.ok === true" in island
    assert "Quickshell.execDetached([\"/usr/bin/python3\"].concat(argv))" not in island
    home = _code("HomePage.qml")
    assert 'c.ok === true ? "Copied" : (c.stale === true ? "Changed, not copied" : "Couldn\'t copy")' in home


def test_copy_feedback_follows_the_clip_not_the_index():
    island, home = _code("Island.qml"), _code("HomePage.qml")
    assert "fp: copyProc.fp" in island
    assert "stale: !!reply && reply.stale === true" in island
    assert "page.copiedFp === modelData.fp" in home
    assert "copiedIndex" not in home


def test_removed_clips_leave_the_open_card():
    # Fewer rows (or none) replace the committed ones; only growth waits.
    home = _code("HomePage.qml")
    assert "page.clipRows = rows.slice(0, page.clipCap)" in home
