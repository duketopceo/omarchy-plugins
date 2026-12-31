"""Notifs.js and bin/island-inbox: the opt-in notification inbox (node, python)."""

from __future__ import annotations

import json
import os
import shutil
import stat
import subprocess
import sys
from pathlib import Path

import pytest

ISLAND = Path(__file__).resolve().parents[1] / "plugins/io.github.duketopceo.island"
SAVE = ISLAND / "bin/island-inbox"
needs_node = pytest.mark.skipif(shutil.which("node") is None, reason="node not installed")


def js(expr: str):
    script = f"""
    const N = require({json.dumps(str(ISLAND / "Notifs.js"))});
    const Alert = require({json.dumps(str(ISLAND / "Alert.js"))});
    const Activity = require({json.dumps(str(ISLAND / "Activity.js"))});
    process.stdout.write(JSON.stringify(({expr})));
    """
    out = subprocess.run(["node", "-e", script], capture_output=True, text=True, timeout=20, check=True).stdout
    return json.loads(out)


def feed(payloads: list[dict], focus: bool = False) -> dict:
    """Receives each payload in order (focus on or off) and returns the model."""
    return js(f"""(function () {{
      var m = N.initial();
      if ({json.dumps(focus)}) m = N.setFocus(m, true, false, 1000);
      var ps = {json.dumps(payloads)};
      for (var i = 0; i < ps.length; i++) m = N.receive(m, ps[i], 1000 + i).model;
      return m;
    }})()""")


def note(i: int, **kw) -> dict:
    return {"id": i, "appName": "App", "summary": f"title {i}", "body": "", "urgency": 1, **kw}


# ---- ownership (the four states, and the gate) ----

@needs_node
def test_ae4_inbox_on_with_omarchy_enabled_waits_and_keeps_the_gate_closed():
    r = js("N.ownership(true, false)")
    assert r["state"] == "waiting" and r["gateOpen"] is False
    assert r["command"] == "omarchy plugin disable omarchy.notifications"


@needs_node
def test_inbox_on_with_omarchy_disabled_opens_the_gate():
    r = js("N.ownership(true, true)")
    assert r["state"] == "island" and r["gateOpen"] is True


@needs_node
def test_inbox_off_with_omarchy_disabled_is_nobody_with_a_warning_and_closed_gate():
    r = js("N.ownership(false, true)")
    assert r["state"] == "nobody" and r["gateOpen"] is False
    assert r["warning"] is True
    assert r["command"] == "omarchy plugin enable omarchy.notifications"


@needs_node
def test_inbox_off_with_omarchy_enabled_is_omarchy_owns_and_needs_no_command():
    r = js("N.ownership(false, false)")
    assert r["state"] == "omarchy" and r["gateOpen"] is False and r["warning"] is False
    assert r["command"] == ""


@needs_node
def test_every_state_has_text_for_the_settings_page():
    for inbox in (True, False):
        for off in (True, False):
            assert js(f"N.ownership({json.dumps(inbox)}, {json.dumps(off)}).text").strip() != ""


# ---- normalize ----

@needs_node
def test_html_markup_is_stripped_to_plain_text():
    e = js("""N.normalize({id: 1, appName: "Mail", summary: "<b>Hi</b> there",
              body: "Tom &amp; Jerry<br/>see <a href=\\"http://x\\">this</a> &lt;3 <script>alert(1)</script>"}, 5)""")
    assert e["title"] == "Hi there"
    assert "<" not in e["body"].replace("<3", "") and "&amp;" not in e["body"]
    assert e["body"].startswith("Tom & Jerry")
    assert "<3" in e["body"]


@needs_node
def test_normalize_maps_urgency_and_defaults_and_bounds_text():
    assert js("N.normalize({id: 1, urgency: 2, summary: 'x'}, 5).urgency") == "critical"
    assert js("N.normalize({id: 1, urgency: 0, summary: 'x'}, 5).urgency") == "low"
    assert js("N.normalize({id: 1, urgency: 'critical', summary: 'x'}, 5).urgency") == "critical"
    assert js("N.normalize({id: 1, summary: 'x'}, 5).urgency") == "normal"
    assert js("N.normalize({id: 1, summary: 'x'}, 5).appName") == "Notification"
    assert len(js("N.normalize({id: 1, summary: new Array(5000).join('a')}, 5)['title']")) <= 200
    assert js("N.normalize(null, 5)") is None


@needs_node
def test_default_action_is_recorded_only_when_declared():
    assert js("N.normalize({id: 1, summary: 'x', hasDefault: true}, 5).hasDefault") is True
    assert js("N.normalize({id: 1, summary: 'x'}, 5).hasDefault") is False
    assert js("N.normalize({id: 1, summary: 'x', hasDefault: 'yes'}, 5).hasDefault") is False


# ---- dedupe and cap ----

@needs_node
def test_same_id_updates_in_place_and_does_not_duplicate():
    m = feed([note(1, summary="first"), note(2), note(1, summary="edited")])
    assert [(i["id"], i["title"]) for i in m["items"]] == [("2", "title 2"), ("1", "edited")]


@needs_node
def test_replaces_id_replaces_the_old_entry_in_place():
    m = feed([note(1), note(2), note(7, replacesId=1, summary="new")])
    assert [(i["id"], i["title"]) for i in m["items"]] == [("2", "title 2"), ("7", "new")]


@needs_node
def test_the_101st_notification_evicts_the_oldest():
    m = feed([note(i) for i in range(1, 102)])
    ids = [i["id"] for i in m["items"]]
    assert len(ids) == 100 and ids[0] == "101" and "1" not in ids and ids[-1] == "2"


@needs_node
def test_newest_first_and_unread_until_marked():
    m = feed([note(1), note(2)])
    assert [i["id"] for i in m["items"]] == ["2", "1"]
    assert js(f"N.unreadCount({json.dumps(m)})") == 2 and js(f"N.live({json.dumps(m)})") is True
    seen = js(f"N.markRead({json.dumps(m)})")
    assert js(f"N.unreadCount({json.dumps(seen)})") == 0 and js(f"N.live({json.dumps(seen)})") is False


@needs_node
def test_dismiss_and_clear_all():
    m = feed([note(1), note(2), note(3)])
    assert [i["id"] for i in js(f"N.dismiss({json.dumps(m)}, '2')")["items"]] == ["3", "1"]
    assert js(f"N.clearAll({json.dumps(m)})")["items"] == []


# ---- focus gate and digest ----

@needs_node
def test_focus_holds_normal_notifications_and_lets_urgent_pass():
    m = feed([note(1), note(2, urgency=2, summary="fire")], focus=True)
    assert [i["title"] for i in m["items"]] == ["fire"]
    assert [h["id"] for h in m["held"]] == ["1"]


@needs_node
def test_receive_reports_whether_it_was_held():
    assert js("N.receive(N.setFocus(N.initial(), true, false, 1), {id: 1, summary: 'x'}, 2).held") is True
    assert js("N.receive(N.initial(), {id: 1, summary: 'x'}, 2).held") is False


@needs_node
def test_three_held_reads_as_three_held():
    m = feed([note(1), note(2), note(3)], focus=True)
    assert js(f"N.heldCount({json.dumps(m)})") == 3 and js(f"N.unreadCount({json.dumps(m)})") == 0


@needs_node
def test_ending_focus_releases_one_digest_per_app_with_count_and_up_to_three_titles():
    ps = [note(i, appName="Chat", summary=f"msg {i}") for i in range(1, 5)] + [note(9, appName="Mail", summary="inbox")]
    m = feed(ps, focus=True)
    out = js(f"N.setFocus({json.dumps(m)}, false, false, 9000)")
    assert out["held"] == [] and out["focus"] is False
    by_app = {i["appName"]: i for i in out["items"]}
    assert set(by_app) == {"Chat", "Mail"} and len(out["items"]) == 2
    chat = by_app["Chat"]
    assert chat["count"] == 4 and chat["digest"] is True and chat["read"] is False
    assert chat["body"] == "msg 1, msg 2, msg 3"
    assert by_app["Mail"]["count"] == 1 and by_app["Mail"]["body"] == "inbox"


@needs_node
def test_focus_is_the_manual_flag_or_an_auto_condition_and_releases_only_when_both_are_off():
    m = js("N.setFocus(N.initial(), false, true, 1)")
    assert m["focus"] is True and m["quiet"] is False
    m = js(f"N.receive({json.dumps(m)}, {{id: 1, summary: 'held'}}, 2).model")
    still = js(f"N.setFocus({json.dumps(m)}, true, false, 3)")
    assert still["focus"] is True and len(still["held"]) == 1 and still["quiet"] is True
    done = js(f"N.setFocus({json.dumps(still)}, false, false, 4)")
    assert done["focus"] is False and done["held"] == [] and len(done["items"]) == 1


# ---- banner activity ----

@needs_node
def test_banner_is_priority_85_for_the_alert_duration_and_ranks_below_permission_and_dictation():
    e = js("N.normalize({id: 1, appName: 'Chat', summary: 'Ping'}, 5)")
    a = js(f"N.banner({json.dumps(e)}, 1000, Alert.ALERT_MS)")
    assert a["priority"] == 85 and a["active"] is True and a["id"] == "notification"
    assert a["until"] == 1000 + js("Alert.ALERT_MS") and a["text"] == "Ping"
    lay = js(f"""Activity.layout([{json.dumps(a)},
        {{id: "dictation", active: true, priority: 90, text: "d"}},
        {{id: "permission", active: true, priority: 95, text: "p"}}], [], false, 1500)""")
    assert [lay["top"]["id"], lay["second"]["id"]] == ["permission", "dictation"]
    assert [r["id"] for r in lay["rows"]][:2] == ["dictation", "notification"]


@needs_node
def test_banner_loses_to_nothing_below_it():
    a = js("N.banner(N.normalize({id: 1, summary: 'Ping'}, 5), 0, 3000)")
    lay = js(f"""Activity.layout([{json.dumps(a)},
        {{id: "agent", active: true, priority: 70, text: "x"}}], [], false, 10)""")
    assert lay["top"]["id"] == "notification"


@needs_node
def test_banner_is_expired_once_its_time_is_up():
    a = js("N.banner(N.normalize({id: 1, summary: 'Ping'}, 5), 0, 3000)")
    assert js(f"Activity.isLive({json.dumps(a)}, 3001)") is False


# ---- persistence format ----

@needs_node
def test_serialize_parse_round_trip_keeps_items_held_and_quiet():
    m = js("""(function () { var m = N.setFocus(N.initial(), true, false, 1);
      m = N.receive(m, {id: 1, summary: 'held'}, 2).model;
      m = N.receive(m, {id: 2, summary: 'urgent', urgency: 2}, 3).model; return m; })()""")
    back = js(f"N.parse(N.serialize({json.dumps(m)}))")
    assert [i["title"] for i in back["items"]] == ["urgent"] and [h["title"] for h in back["held"]] == ["held"]
    assert back["quiet"] is True


@needs_node
def test_restored_entry_is_not_overwritten_by_a_reused_live_id():
    # After a restart the server numbers notifications from 1 again: a new id 5 is a different
    # notification from the stored entry 5, so both stay, the new one first.
    stored = json.dumps({"v": 1, "items": [{"id": "5", "appName": "old", "title": "yesterday", "body": "",
                                            "urgency": "normal", "at": 1, "read": True}]})
    m = js(f"""(function () {{ var m = N.parse({json.dumps(stored)});
      return N.receive(m, {{id: 5, appName: 'new', summary: 'today'}}, 2).model; }})()""")
    assert [i["title"] for i in m["items"]] == ["today", "yesterday"]
    # Saving and reloading again does not stack prefixes.
    again = js(f"N.parse(N.serialize(N.parse({json.dumps(stored)}))).items[0].id")
    assert again == js(f"N.parse({json.dumps(stored)}).items[0].id")


@needs_node
def test_parse_is_defensive_and_caps_to_100():
    assert js("N.parse('garbage{')") == js("N.initial()")
    assert js("N.parse('[1]')") == js("N.initial()")
    big = json.dumps({"v": 1, "items": [{"id": str(i), "appName": "a", "title": "t", "body": "", "urgency": "normal",
                                         "at": i, "read": True} for i in range(150)]})
    assert len(js(f"N.parse({json.dumps(big)}).items")) == 100


# ---- bin/island-inbox save ----

def save(root: Path, payload: str):
    return subprocess.run([sys.executable, str(SAVE), "--root", str(root), "save"], input=payload,
                          capture_output=True, text=True, timeout=20, check=False)


def doc(n: int) -> str:
    items = [{"id": str(i), "appName": "a", "title": "t", "body": "", "urgency": "normal", "at": i, "read": False}
             for i in range(n)]
    return json.dumps({"v": 1, "quiet": False, "items": items, "held": []})


def test_save_writes_the_file_0600_in_a_0700_directory(tmp_path):
    r = save(tmp_path, doc(2))
    assert r.returncode == 0, r.stderr
    d = tmp_path / "omarchy/island"
    f = d / "inbox.json"
    assert stat.S_IMODE(f.stat().st_mode) == 0o600
    assert stat.S_IMODE(d.stat().st_mode) == 0o700
    assert len(json.loads(f.read_text())["items"]) == 2
    assert sorted(p.name for p in d.iterdir()) == ["inbox.json"]


def test_save_replaces_in_place_without_leaving_temp_files(tmp_path):
    save(tmp_path, doc(1))
    save(tmp_path, doc(3))
    d = tmp_path / "omarchy/island"
    assert len(json.loads((d / "inbox.json").read_text())["items"]) == 3
    assert [p.name for p in d.iterdir()] == ["inbox.json"]


def test_save_caps_the_inbox_at_100(tmp_path):
    assert save(tmp_path, doc(130)).returncode == 0
    assert len(json.loads((tmp_path / "omarchy/island/inbox.json").read_text())["items"]) == 100


def test_save_refuses_garbage_and_leaves_the_old_file(tmp_path):
    save(tmp_path, doc(2))
    for bad in ("not json", "[1]", ""):
        assert save(tmp_path, bad).returncode == 1
    assert len(json.loads((tmp_path / "omarchy/island/inbox.json").read_text())["items"]) == 2


def test_save_tightens_a_loose_directory_and_refuses_a_symlink(tmp_path):
    d = tmp_path / "omarchy/island"
    d.mkdir(parents=True, mode=0o755)
    os.chmod(d, 0o755)
    assert save(tmp_path, doc(1)).returncode == 0
    assert stat.S_IMODE(d.stat().st_mode) == 0o700
    target = tmp_path / "elsewhere"
    target.write_text("keep")
    (d / "inbox.json").unlink()
    (d / "inbox.json").symlink_to(target)
    assert save(tmp_path, doc(1)).returncode == 0
    assert target.read_text() == "keep" and not (d / "inbox.json").is_symlink()


# ---- review findings (#98) ----

@needs_node
def test_clear_all_also_clears_held_notifications():
    m = feed([note(1), note(2)], focus=True)
    assert len(m["held"]) == 2 and m["items"] == []
    m = js(f"N.clearAll({json.dumps(m)})")
    assert m["held"] == [] and m["items"] == []


@needs_node
def test_held_entries_restored_with_focus_off_are_released():
    stored = json.dumps({"v": 1, "quiet": False, "items": [], "held": [{"id": "3", "appName": "Mail", "title": "Hi"}]})
    m = js(f"N.setFocus(N.parse({json.dumps(stored)}), false, false, 50)")
    assert m["held"] == [] and [e["title"] for e in m["items"]] == ["Mail"]
    still = js(f"N.setFocus(N.parse({json.dumps(stored)}), false, true, 50)")
    assert len(still["held"]) == 1 and still["items"] == []


@needs_node
def test_restored_ids_stay_unique_over_several_restarts():
    out = js("""(function () {
      var m = N.initial()
      for (var run = 0; run < 4; run++) {
        m = N.parse(N.serialize(m))
        m = N.receive(m, {id: 5, appName: "A", summary: "run " + run}, run).model
      }
      return N.parse(N.serialize(m)).items
    })()""")
    assert [e["title"] for e in out] == ["run 3", "run 2", "run 1", "run 0"]
    assert len({e["id"] for e in out}) == 4 and all(e["id"].startswith("r:") for e in out)


@needs_node
def test_prototype_names_are_ordinary_text():
    names = ["constructor", "__proto__", "toString"]
    m = feed([note(i + 1, appName=n) for i, n in enumerate(names)], focus=True)
    m = js(f"N.setFocus({json.dumps(m)}, false, false, 99)")
    assert [e["appName"] for e in m["items"]] == names
    assert js("N.plain('a &constructor; b', 80)") == "a &constructor; b"


@needs_node
def test_a_digest_never_holds_a_body():
    m = feed([note(1, summary="", body="code 123456"), note(2)], focus=True)
    m = js(f"N.setFocus({json.dumps(m)}, false, false, 99)")
    assert "123456" not in json.dumps(m)
    assert m["items"][0]["body"] == "title 2" and m["items"][0]["count"] == 2


@needs_node
def test_save_retries_are_limited():
    waits = js("[0, 1, 2, 3, 4, 99].map(N.saveRetryMs)")
    assert waits[0] == 0 and all(w > 0 for w in waits[1:4]) and waits[4:] == [0, 0]
