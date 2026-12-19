"""Reminder.js: the omarchy-reminder countdown activity for the Island (node)."""
import json
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
MOD = ROOT / "plugins/io.github.duketopceo.island/Reminder.js"
FIX = ROOT / "tests/fixtures/island/reminder-show.json"
NODE = shutil.which("node")
pytestmark = pytest.mark.skipif(NODE is None, reason="node not installed")

# `omarchy-reminder show --json` as printed on Omarchy 4.5; `at` is epoch SECONDS.
SAMPLE = FIX.read_text()
EARLY_AT = 1794826309
NOW = (EARLY_AT - 299) * 1000


def js(expr: str):
    script = f"const R=require({json.dumps(str(MOD))});console.log(JSON.stringify({expr}));"
    r = subprocess.run([NODE, "-e", script], capture_output=True, text=True, timeout=20, check=True)
    return json.loads(r.stdout)


def activity(text, now=NOW):
    return js(f"R.activity(R.parse({json.dumps(text)}), {now})")


def test_two_reminders_pick_the_earlier_one():
    a = activity(SAMPLE)
    assert a["active"] is True and a["id"] == "reminder" and a["priority"] == 60
    assert a["text"] == "4:59"
    assert a["card"] == "5 min · 9:51"
    assert a["until"] == EARLY_AT * 1000 + 1000


def test_pick_ignores_input_order():
    data = json.loads(SAMPLE)
    data["reminders"].reverse()
    assert activity(json.dumps(data))["text"] == "4:59"


def test_ear_text_pins_and_boundaries():
    cases = {0: "0:00", 1: "0:01", 59: "0:59", 60: "1:00", 299: "4:59", 599: "9:59",
             600: "10m", 719: "11m", 720: "12m", 3599: "59m", 3600: "1h",
             3660: "1h 1m", 5400: "1h 30m", 7199: "1h 59m", 7200: "2h"}
    for seconds, want in cases.items():
        assert js(f"R.fmt({seconds})") == want, seconds


def test_empty_or_malformed_input_gives_no_activity():
    for text in ['{"count":0,"active":false,"tooltip":"Set Reminder","reminders":[]}', "not json", "", "null",
                 '{"reminders":"x"}', '{"reminders":[{"label":"x"}]}']:
        a = activity(text)
        assert a["active"] is False and a["text"] == "", text


def test_past_reminder_is_ended():
    a = activity(SAMPLE, EARLY_AT * 1000 + 1)
    # the other reminder is still pending, so it takes over
    assert a["active"] is True and a["card"].startswith("Check the oven")
    only = json.dumps({"reminders": [json.loads(SAMPLE)["reminders"][1]]})
    ended = activity(only, EARLY_AT * 1000)
    assert ended["active"] is False and ended["text"] == ""


def test_empty_label_falls_back_to_default_text():
    one = json.dumps({"reminders": [{"label": "", "message": "", "at": EARLY_AT, "atTime": "9:51"}]})
    assert activity(one)["card"] == "Reminder · 9:51"


def test_next_poll_is_just_after_the_next_at():
    assert js(f"R.nextPollMs(R.parse({json.dumps(SAMPLE)}), {NOW})") == 299 * 1000 + 500
    assert js(f"R.nextPollMs(null, {NOW})") == 0
