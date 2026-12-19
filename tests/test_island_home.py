"""0.7.0 live-first Home: Home.compose ranking, tiles and actions (node)."""
import json
import os
import shutil
import subprocess
from pathlib import Path

import pytest

PLUGIN = Path(__file__).resolve().parents[1] / "plugins/io.github.duketopceo.island"
NODE = shutil.which("node")
pytestmark = pytest.mark.skipif(NODE is None, reason="node not installed")

NOW = 1_000_000


def js(expr: str):
    path = PLUGIN / "Home.js"
    script = f"const M=require({json.dumps(str(path))});console.log(JSON.stringify({expr}));"
    r = subprocess.run([NODE, "-e", script], capture_output=True, text=True, timeout=20, check=True,
                       env={**os.environ})
    return json.loads(r.stdout)


def compose(**kw):
    """Home.compose over Activity.layout(list, [], false, now): plain priority, no held slots."""
    acts = kw.pop("activities", None)
    inp = dict(kw)
    expr = f"(function(){{var A=require({json.dumps(str(PLUGIN / 'Activity.js'))});var i={json.dumps(inp)};"
    expr += f"i.layout=A.layout({json.dumps(acts)},[],false,{NOW});return M.compose(i)}})()"
    return js(expr)


def act(id, priority, text="x", **kw):
    return {"id": id, "active": True, "priority": priority, "text": text, "glyph": "g", "card": text, **kw}


ATTN = act("agent-attention", 70, "3 need you", card="3 agents need you")
MEDIA = act("media", 50, "Weightless", card="Weightless")
AGENTS = {"needs": 3, "working": 2, "done": 0, "idle": 0, "text": "3 needs you · 2 working"}
EVENT = [{"title": "Design review", "time": "14:00", "live": False, "url": ""}]
GLANCE = [{"id": "battery", "label": "Battery", "value": "82%", "level": 0.82}]


def kinds(tiles):
    return [t["kind"] for t in tiles]


def test_busy_hero_is_agents_unread_is_a_tile_no_media_or_agenda():
    out = compose(activities=[ATTN], agents=AGENTS, unread=8)
    assert out["hero"]["kind"] == "agents" and out["hero"]["action"] == "agents"
    assert "unread" in kinds(out["tiles"])
    assert "media" not in kinds(out["tiles"]) and "agenda" not in kinds(out["tiles"])
    assert out["idle"] is False


def test_higher_priority_activity_is_hero_and_agents_take_first_tile():
    perm = act("permission", 90, "Allow?", card="Allow Bash?")
    out = compose(activities=[ATTN, perm, MEDIA], agents=AGENTS, unread=2, agenda=EVENT)
    assert out["hero"]["id"] == "permission"
    assert out["tiles"][0]["kind"] == "agents"


def test_media_hero_then_attention_live_switches_hero_next_compose():
    first = compose(activities=[MEDIA], agenda=EVENT)
    assert first["hero"]["kind"] == "media"
    second = compose(activities=[MEDIA, ATTN], agents=AGENTS, agenda=EVENT)
    assert second["hero"]["kind"] == "agents"
    assert second["tiles"][0]["kind"] == "media"


def test_each_item_carries_its_action():
    out = compose(activities=[ATTN, MEDIA], agents=AGENTS, unread=4, agenda=EVENT, glance=GLANCE, dayflow=True)
    by = {t["kind"]: t["action"] for t in out["tiles"]}
    assert out["hero"]["action"] == "agents"
    assert by["media"] == "music" and by["unread"] == "inbox"
    full = compose(activities=[ATTN], agents=AGENTS, unread=4, agenda=EVENT, glance=GLANCE, dayflow=True)
    assert {t["kind"]: t["action"] for t in full["tiles"]} == {"unread": "inbox", "agenda": "dayflow", "glance": ""}
    off = compose(activities=[MEDIA], agenda=EVENT, dayflow=False)
    assert [t["action"] for t in off["tiles"] if t["kind"] == "agenda"] == [""]
    unread_hero = compose(unread=3)
    assert unread_hero["hero"]["kind"] == "unread" and unread_hero["hero"]["action"] == "inbox"
    assert compose(activities=[MEDIA])["hero"]["action"] == "music"


def test_media_and_one_event_gives_media_hero_and_agenda_card():
    out = compose(activities=[MEDIA], agenda=EVENT)
    assert out["hero"]["kind"] == "media"
    assert kinds(out["tiles"]) == ["agenda"]


def test_nothing_live_is_idle_summary_without_tiles():
    out = compose(activities=[], agents={"needs": 0, "working": 0, "done": 0, "idle": 0, "text": ""}, unread=0,
                  agenda=[], glance=[])
    assert out["idle"] is True and out["hero"]["kind"] == "idle"
    assert out["tiles"] == []
    assert "Nothing playing" not in json.dumps(out)


def test_idle_summary_carries_next_event_and_status():
    out = compose(agenda=EVENT, glance=GLANCE, dayflow=True)
    assert out["hero"]["kind"] == "idle"
    assert out["hero"]["next"]["title"] == "Design review" and out["hero"]["action"] == "dayflow"
    assert out["hero"]["glance"][0]["id"] == "battery"
    assert out["tiles"] == []


def test_unread_summary_is_hero_when_nothing_live():
    out = compose(unread=5, agenda=EVENT)
    assert out["hero"]["kind"] == "unread" and out["idle"] is False
    assert kinds(out["tiles"]) == ["agenda"]


def test_null_and_undefined_inputs_return_idle_without_throwing():
    assert js("M.compose()")["hero"]["kind"] == "idle"
    assert js("M.compose(null)")["idle"] is True
    out = js("M.compose({activities:null,agents:null,unread:null,agenda:undefined,glance:null,now:null})")
    assert out["hero"]["kind"] == "idle" and out["tiles"] == []


def test_never_more_than_three_tiles_and_stable_order():
    kw = dict(activities=[ATTN, MEDIA], agents=AGENTS, unread=3, agenda=EVENT, glance=GLANCE)
    a = compose(**kw)
    b = compose(**kw)
    assert len(a["tiles"]) <= 3
    assert a == b
    perm = act("permission", 90)
    c = compose(activities=[perm, ATTN, MEDIA], agents=AGENTS, unread=3, agenda=EVENT, glance=GLANCE)
    assert len(c["tiles"]) == 3
    equal = [act("timer", 50), act("charging", 50)]
    assert compose(activities=equal)["hero"]["id"] == "timer"


def test_other_live_activities_are_compact_rows():
    timer = act("timer", 40)
    out = compose(activities=[ATTN, timer, MEDIA], agents=AGENTS)
    assert [r["id"] for r in out["rows"]] == ["timer"]
    assert out["quick"] == ["dnd", "mic", "timer"]


# ---- HomePage.qml static checks ----

HOME_QML = (PLUGIN / "HomePage.qml").read_text()


def test_homepage_renders_from_compose_and_has_no_empty_tiles():
    assert 'import "Home.js" as Home' in HOME_QML and "Home.compose(" in HOME_QML
    assert "Activity.layout(" in HOME_QML and ", [], false," in HOME_QML
    for phrase in ("Nothing playing", "Calendar is off", "Reading system state", "Nothing in the next"):
        assert phrase not in HOME_QML


def test_homepage_hero_crossfades_under_snap_preset_and_never_answers_permissions():
    assert "Motion.SNAP_MS" in HOME_QML
    assert "permission.answer" not in HOME_QML and "permissionAnswer" not in HOME_QML


def test_island_passes_unread_and_agent_counts():
    island = (PLUGIN / "Island.qml").read_text()
    assert "readonly property int unreadCount" in island and "readonly property var agentCounts" in island
    assert "island.unreadCount" in HOME_QML and "island.agentCounts" in HOME_QML


def test_action_labels_name_the_page():
    assert [js(f'M.openLabel("{a}")') for a in ("agents", "inbox", "music", "dayflow", "")] == [
        "Agents", "Inbox", "Music", "Dayflow", ""]


def test_tile_band_waits_for_a_committed_height():
    src = (PLUGIN / "HomePage.qml").read_text()
    assert "page.bandCommitted = page.composed.tiles.length > 0" in src
    assert "visible: page.bandCommitted && page.tileKeys.length > 0" in src


def test_idle_hero_does_not_repeat_the_header_clock():
    src = (PLUGIN / "HomePage.qml").read_text()
    idle = src.split("// ---- idle:", 1)[1].split("Column {", 2)[1]
    assert "formatTime" not in idle
    assert "page.island.weather" in idle
