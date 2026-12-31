"""Island Digest page: the committed height and the calendar part of the payload."""
import json
import os
import shutil
import subprocess
from pathlib import Path

import pytest

PLUGIN = Path(__file__).resolve().parents[1] / "plugins/io.github.duketopceo.island"
NODE = shutil.which("node")


def test_digest_takes_only_todays_events():
    if NODE is None:
        pytest.skip("node not installed")
    prog = f"""
    const D = require({json.dumps(str(PLUGIN / 'Digest.js'))});
    const at = (day, h) => new Date(2026, 2, day, h, 0).getTime();
    const ev = (title, s, e) => ({{ title, start: s, end: e }});
    const list = [ev("overnight", at(9, 23), at(10, 1)), ev("yesterday", at(9, 9), at(9, 10)),
                  ev("tonight", at(10, 22), at(10, 23)), ev("tomorrow", at(11, 9), at(11, 10))];
    console.log(JSON.stringify(D.today(list, at(10, 20)).map(e => e.title).concat(D.today(null, 0))));
    """
    out = subprocess.run([NODE, "-e", prog], capture_output=True, text=True, check=True, timeout=20,
                         env=dict(os.environ, TZ="UTC")).stdout
    assert json.loads(out) == ["overnight", "tonight"]


def test_payload_uses_the_agendas_own_time_field():
    src = (PLUGIN / "Island.qml").read_text()
    assert "Calendar.agenda(Digest.today(calendar.events, at), at, 10, true)" in src
    assert "agenda.push({ title: ev[j].title, time: ev[j].time })" in src
    assert "ev[j].start" not in src


def test_status_caption_is_inside_the_committed_height():
    src = (PLUGIN / "DigestPage.qml").read_text()
    assert "Tokens.tileHeight(4) + page.gap + page.statusH" in src
    assert "height: page.statusH" in src
