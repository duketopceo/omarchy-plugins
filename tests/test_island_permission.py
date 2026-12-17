"""Permission.js: permission-request queue, summaries and replies (node)."""

from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path

import pytest

PLUGIN = Path(__file__).resolve().parents[1] / "plugins/io.github.duketopceo.island"
MOD = PLUGIN / "Permission.js"
pytestmark = pytest.mark.skipif(shutil.which("node") is None, reason="node not installed")


def js(fn: str, *args):
    script = f"""
    const M = require({json.dumps(str(MOD))});
    const a = JSON.parse(require("fs").readFileSync(0, "utf8"));
    const v = typeof M[a.fn] === "function" ? M[a.fn].apply(null, a.args) : M[a.fn];
    process.stdout.write(JSON.stringify(v === undefined ? null : v));
    """
    out = subprocess.run(["node", "-e", script], input=json.dumps({"fn": fn, "args": list(args)}),
                         capture_output=True, text=True, timeout=20, check=True).stdout
    return json.loads(out)


def req(rid="aaaaaaaa", tool="Bash", **kw):
    d = {"type": "request", "id": rid, "tool": tool, "cwd": "/home/u/code/island"}
    d.update(kw)
    return json.dumps(d)


def feed(model, line, conn="c1", hidden=False, now=1000):
    return js("handleLine", model, line, {"conn": conn, "hidden": hidden, "now": now})


def queue_of(*ids):
    m = js("initial")
    for i, rid in enumerate(ids):
        m = feed(m, req(rid, command="ls"), conn="c" + str(i), now=1000 + i)["model"]
    return m


def test_valid_request_queues_with_tool_summary_and_id():
    r = feed(js("initial"), req("abcd1234", command="rm -rf build/"))
    assert r["reply"] == "" and r["close"] is False
    e = r["model"]["queue"][0]
    assert (e["id"], e["tool"], e["summary"], e["conn"]) == ("abcd1234", "Bash", "rm -rf build/", "c1")


def test_bash_summary_is_full_command_and_session_folder():
    e = feed(js("initial"), req(command="rm -rf build/", cwd="/home/u/code/island/"))["model"]["queue"][0]
    assert e["summary"] == "rm -rf build/" and e["folder"] == "island"


def test_file_tool_summary_is_the_path():
    e = feed(js("initial"), req(tool="Edit", path="/home/u/a/Island.qml"))["model"]["queue"][0]
    assert e["tool"] == "Edit" and e["summary"] == "/home/u/a/Island.qml"


def test_control_chars_stripped_and_long_command_capped():
    e = feed(js("initial"), req(command="echo a\nrm\u0007 b‮ c"))["model"]["queue"][0]
    assert e["summary"] == "echo a rm b c"
    long = "x" * 1000
    s = feed(js("initial"), req(command=long))["model"]["queue"][0]["summary"]
    assert s.endswith("…") and 295 <= len(s) <= 301 and set(s[:-1]) == {"x"}


def test_malformed_requests_are_ignored_and_closed():
    for line in ["", "garbage{", "[1]", json.dumps({"type": "request"}),
                 req("bad id!", command="ls"), req("aaaaaaaa", tool="", command="ls"),
                 req("aaaaaaaa", tool="Bash"), json.dumps({"type": "nope"})]:
        r = feed(js("initial"), line)
        assert r["model"]["queue"] == [] and r["close"] is True and r["reply"] == "", line


def test_duplicate_id_is_ignored():
    m = queue_of("aaaaaaaa")
    r = feed(m, req("aaaaaaaa", command="other"), conn="c9")
    assert len(r["model"]["queue"]) == 1 and r["model"]["queue"][0]["conn"] == "c0" and r["close"] is True


def test_hello_reports_hidden_or_ready():
    m = js("initial")
    ready = feed(m, json.dumps({"type": "hello"}), hidden=False)
    hidden = feed(m, json.dumps({"type": "hello"}), hidden=True)
    assert json.loads(ready["reply"]) == {"type": "hello", "state": "ready"} and ready["close"] is False
    assert json.loads(hidden["reply"]) == {"type": "hello", "state": "hidden"}
    assert ready["model"] == m


def test_request_while_hidden_is_not_queued():
    r = feed(js("initial"), req(command="ls"), hidden=True)
    assert r["model"]["queue"] == [] and r["close"] is True


def test_three_requests_queue_oldest_first_and_answer_removes_only_head():
    m = queue_of("aaaaaaaa", "bbbbbbbb", "cccccccc")
    assert js("count", m) == 3 and js("head", m)["id"] == "aaaaaaaa"
    r = js("respond", m, "aaaaaaaa", "allow")
    assert r["ok"] is True and r["conn"] == "c0"
    assert json.loads(r["line"]) == {"type": "reply", "id": "aaaaaaaa", "behavior": "allow"}
    assert [e["id"] for e in r["model"]["queue"]] == ["bbbbbbbb", "cccccccc"]


def test_bad_behavior_and_unknown_or_non_head_id_rejected():
    m = queue_of("aaaaaaaa", "bbbbbbbb")
    for rid, beh in [("aaaaaaaa", "maybe"), ("aaaaaaaa", ""), ("aaaaaaaa", None), ("zzzzzzzz", "allow"),
                     ("bbbbbbbb", "allow"), ("bbbbbbbb", "deny")]:
        r = js("respond", m, rid, beh)
        assert r["ok"] is False and r["model"] == m and r["line"] == "", (rid, beh)
    assert js("respond", js("initial"), "aaaaaaaa", "deny")["ok"] is False


def test_deny_reply_line():
    r = js("respond", queue_of("aaaaaaaa"), "aaaaaaaa", "deny")
    assert json.loads(r["line"])["behavior"] == "deny" and r["model"]["queue"] == []


def test_closed_connection_removes_its_request_only():
    m = queue_of("aaaaaaaa", "bbbbbbbb", "cccccccc")
    m2 = js("dropConn", m, "c1")
    assert [e["id"] for e in m2["queue"]] == ["aaaaaaaa", "cccccccc"]
    assert js("dropConn", m, "nope") == m


def test_expired_requests_are_pruned_with_their_connections():
    m = queue_of("aaaaaaaa", "bbbbbbbb")          # queued at now=1000 and 1001
    ttl = js("TTL_MS")
    assert js("prune", m, 1000 + ttl - 1)["conns"] == []
    r = js("prune", m, 1000 + ttl)
    assert r["conns"] == ["c0"] and [e["id"] for e in r["model"]["queue"]] == ["bbbbbbbb"]
    assert js("prune", m, 1001 + ttl)["model"]["queue"] == []
