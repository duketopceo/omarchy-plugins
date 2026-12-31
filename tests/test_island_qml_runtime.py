"""The Island's real QML components, run headless.

Each test loads components into an offscreen Quickshell with its own D-Bus
session, home and runtime directory, so the desktop's shell, notifications and
files are never touched. Skipped where Quickshell or Omarchy's shell is missing.
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
from pathlib import Path

import pytest

PLUGIN = Path(__file__).resolve().parents[1] / "plugins/io.github.duketopceo.island"
SHELL = Path("/usr/share/omarchy/shell")
pytestmark = pytest.mark.skipif(
    shutil.which("quickshell") is None or shutil.which("dbus-run-session") is None or not (SHELL / "Commons").is_dir(),
    reason="needs Quickshell, dbus-run-session and the Omarchy shell")


class Box:
    def __init__(self, root: Path) -> None:
        self.root = root
        self.inbox = root / "home/.local/state/omarchy/island/inbox.json"
        for d in ("home", "run", "cfg", "bin"):
            (root / d).mkdir(mode=0o700)
        for name in ("Commons", "Ui"):
            (root / "cfg" / name).symlink_to(SHELL / name)
        (root / "cfg/island").symlink_to(PLUGIN)
        self.helpers = PLUGIN / "bin"

    def expose(self, name: str, timer: str) -> None:
        """Loads a copy of the plugin whose component `name` also publishes one of its timers as `timer`."""
        link = self.root / "cfg/island"
        link.unlink()
        shutil.copytree(PLUGIN, link)
        text = (link / name).read_text()
        assert text.count("  id: src\n") == 1
        (link / name).write_text(text.replace("  id: src\n", f"  id: src\n  property alias timer: {timer}\n"))

    def run(self, body: str, script: str):
        """Loads `body`, runs `script` (an async-style list of [delayMs, code]) and returns what it put in `out`."""
        qml = """import QtQuick
import QtQuick.Window
import Quickshell
import Quickshell.Io
import QtTest
import "island" as I
ShellRoot {
  id: t
  property var out: ({})
  property int at: 0
  readonly property var steps: [%s]
  %s
  Timer {
    id: tick
    interval: t.steps[0][0]
    running: true
    onTriggered: {
      try { t.steps[t.at][1]() } catch (e) { t.out.error = String(e); t.at = t.steps.length }
      t.at++
      if (t.at < t.steps.length) { tick.interval = t.steps[t.at][0]; tick.restart(); return }
      console.log("RESULT" + JSON.stringify(t.out))
      Qt.quit()
    }
  }
}
""" % (script, body.replace("HELPERS", str(self.helpers)))
        (self.root / "cfg/shell.qml").write_text(qml)
        env = {k: v for k, v in os.environ.items()
               if k not in ("WAYLAND_DISPLAY", "DISPLAY", "HYPRLAND_INSTANCE_SIGNATURE", "DBUS_SESSION_BUS_ADDRESS")}
        home = str(self.root / "home")
        env.update(HOME=home, XDG_RUNTIME_DIR=str(self.root / "run"), XDG_STATE_HOME=home + "/.local/state",
                   XDG_CONFIG_HOME=home + "/.config", XDG_CACHE_HOME=home + "/.cache", XDG_DATA_HOME=home + "/.local/share",
                   QT_QPA_PLATFORM="offscreen", LC_ALL="C.UTF-8", NO_COLOR="1")
        r = subprocess.run(["dbus-run-session", "--", "quickshell", "-p", str(self.root / "cfg")],
                           env=env, capture_output=True, text=True, timeout=40, check=False)
        log = r.stdout + r.stderr
        assert "RESULT" in log, log[-3000:]
        out = json.loads(log.split("RESULT", 1)[1].splitlines()[0])
        assert "error" not in out, out["error"]
        return out, log

    def store(self, doc: dict) -> str:
        self.inbox.parent.mkdir(parents=True, exist_ok=True)
        text = json.dumps(doc)
        self.inbox.write_text(text)
        return text


@pytest.fixture
def box(tmp_path):
    return Box(tmp_path)


def stored(i: int, title: str) -> dict:
    return {"id": str(i), "appName": "App", "title": title, "body": "", "urgency": "normal", "at": 1, "read": False}


NOTIFS = 'I.NotifServer { id: n; gate: true; helperDir: "HELPERS" }'
ADD = 'n.model = ({ items: [{ id: "9", appName: "A", title: "fresh", body: "", urgency: "normal", at: 2, read: false, hasDefault: false }].concat(n.model.items), held: n.model.held, quiet: n.model.quiet, focus: n.model.focus })'


# ---- the permission card ----

VIEW = """Item { id: host; width: 500; height: 300
    I.PermissionView { id: v; width: 500; height: 300; request: ({ id: "aaaaaaaa", tool: "Bash", summary: "ls", folder: "" })
      onDecide: function (id, behavior) { t.out.decided = (t.out.decided || []).concat([id + ":" + behavior]) } } }
  function button(item, hint) {
    if (item.hint === hint) return item
    for (var i = 0; i < item.children.length; i++) { var b = t.button(item.children[i], hint); if (b) return b }
    return null
  }
  function press(b) { if (b.pressStarted) b.pressStarted() }
  readonly property var other: ({ id: "bbbbbbbb", tool: "Bash", summary: "rm -rf x", folder: "" })"""
ALLOW = 't.button(v, "Allow this request")'


def test_a_request_swapped_in_while_allow_is_held_is_not_approved(box):
    out, _ = box.run(VIEW, f"""
      [600, () => {{ t.press({ALLOW}); v.request = t.other }}],
      [600, () => {{ {ALLOW}.clicked() }}]""")
    assert "decided" not in out


def test_press_and_release_on_one_request_approves_it_once(box):
    out, _ = box.run(VIEW, f"""
      [600, () => {{ {ALLOW}.pressStarted(); {ALLOW}.clicked(); {ALLOW}.clicked() }}],
      [50, () => {{ {ALLOW}.pressStarted(); {ALLOW}.pressCanceled(); {ALLOW}.clicked() }}]""")
    assert out["decided"] == ["aaaaaaaa:allow"]


# ---- inbox storage ----

def test_a_missing_inbox_file_starts_empty_and_saves(box):
    box.run(NOTIFS, f"[500, () => {{ {ADD} }}], [1200, () => {{}}]")
    assert [e["title"] for e in json.loads(box.inbox.read_text())["items"]] == ["fresh"]


def test_a_failed_read_never_overwrites_the_stored_inbox(box):
    text = box.store({"v": 1, "items": [stored(1, "old")]})
    box.inbox.chmod(0)
    if os.access(box.inbox, os.R_OK):
        pytest.skip("running as a user who can read everything")
    out, _ = box.run(NOTIFS, f"[500, () => {{ t.out.ready = n.ready; {ADD} }}], [1200, () => {{ t.out.rows = n.rows.length }}]")
    box.inbox.chmod(0o600)
    assert box.inbox.read_text() == text
    assert out == {"ready": True, "rows": 1}  # still shows what arrives


def test_a_change_inside_the_save_delay_survives_the_gate_closing(box):
    box.store({"v": 1, "items": [stored(1, "old")]})
    out, _ = box.run(NOTIFS, f"[500, () => {{ {ADD}; n.gate = false }}], [900, () => {{ t.out.rows = n.rows.length }}]")
    assert out["rows"] == 0
    assert [e["title"] for e in json.loads(box.inbox.read_text())["items"]] == ["fresh", "old"]


def test_a_failed_save_is_retried_with_the_same_snapshot(box):
    marker = box.root / "failed-once"
    fake = box.root / "bin/island-inbox"
    fake.write_text("import os, runpy, sys\n"
                    f"if not os.path.exists({str(marker)!r}):\n    open({str(marker)!r}, 'w').close()\n    sys.exit(1)\n"
                    f"runpy.run_path({str(PLUGIN / 'bin/island-inbox')!r}, run_name='__main__')\n")
    box.helpers = fake.parent
    out, _ = box.run(NOTIFS, f"[500, () => {{ {ADD} }}], [900, () => {{ t.out.pending = n.unsaved !== '' }}],"
                             " [1600, () => { t.out.done = n.unsaved === '' }]")
    assert marker.exists() and out == {"pending": True, "done": True}
    assert [e["title"] for e in json.loads(box.inbox.read_text())["items"]] == ["fresh"]


def saver(box, before: str) -> None:
    """Puts `before` in front of the real save helper."""
    fake = box.root / "bin/island-inbox"
    fake.write_text(f"import os, runpy, sys, time\n{before}\n"
                    f"runpy.run_path({str(PLUGIN / 'bin/island-inbox')!r}, run_name='__main__')\n")
    box.helpers = fake.parent


ADDER = NOTIFS + """
  function add(id) { n.model = { items: [{ id: id, appName: "A", title: "t" + id, body: "", urgency: "normal", at: 2, read: false, hasDefault: false }].concat(n.model.items),
                                 held: n.model.held, quiet: n.model.quiet, focus: n.model.focus } }
  function titles() { return n.rows.map(function (e) { return e.title }) }"""


def titles(box) -> list[str]:
    return [e["title"] for e in json.loads(box.inbox.read_text())["items"]]


def test_a_change_made_during_a_slow_save_is_written_after_it(box):
    saver(box, "time.sleep(1)")
    box.run(ADDER, "[500, () => t.add('1')], [600, () => t.add('2')], [2900, () => {}]")
    assert titles(box) == ["t2", "t1"]


def test_reopening_the_gate_during_a_slow_save_keeps_the_newer_entries(box):
    box.store({"v": 1, "items": [stored(1, "old")]})
    saver(box, "time.sleep(1)")
    out, _ = box.run(ADDER, """[500, () => t.add('1')], [600, () => { t.add('2'); n.gate = false }], [50, () => { n.gate = true }],
      [250, () => { t.out.titles = t.titles() }], [2900, () => {}]""")
    assert out["titles"] == ["t2", "t1", "old"] and titles(box) == ["t2", "t1", "old"]


def test_failing_saves_are_retried_ever_more_slowly(box):
    count = box.root / "tries"
    saver(box, f"open({str(count)!r}, 'a').write('x'); sys.exit(1)")
    out, _ = box.run(ADDER, "[500, () => t.add('1')], [3600, () => { t.out.kept = n.unsaved !== '' }]")
    assert out["kept"] is True and count.read_text() == "xx"  # at once and after 1 s; the next waits 5 s


def test_a_corrupt_inbox_is_left_alone_until_it_can_be_read(box):
    box.store({})
    box.inbox.write_text('{"v": 1, "items": [{"id"')
    fixed = json.dumps({"v": 1, "items": [stored(1, "old")]})
    out, _ = box.run(ADDER + f"""
  FileView {{ id: fix; path: n.inboxPath; preload: false; blockLoading: true }}
  function repair() {{ fix.setText({json.dumps(fixed)}) }}""", """[500, () => t.add('1')], [900, () => { t.out.live = t.titles(); t.out.text = fix.text(); n.gate = false; t.repair() }],
      [400, () => { n.gate = true }], [400, () => t.add('2')], [900, () => {}]""")
    assert out["live"] == ["t1"] and out["text"] == '{"v": 1, "items": [{"id"'
    assert titles(box) == ["t2", "old"]  # saving resumes once the file is readable again


def test_held_entries_released_at_load_are_stored_as_released(box):
    box.store({"v": 1, "quiet": False, "items": [], "held": [stored(1, "waiting")]})
    box.run(NOTIFS, "[1500, () => {}]")
    doc = json.loads(box.inbox.read_text())
    assert doc["held"] == [] and doc["items"][0]["digest"] is True


# ---- pages ----

def test_an_empty_inbox_keeps_room_for_the_first_arrival_and_clear_all_counts_held(box):
    out, _ = box.run("""property var isl: ({ notifRows: [], notifHeld: 2, notifFocus: true })
      Item { I.InboxPage { id: p; width: 500; height: 300; island: t.isl } }
      function clearButton(item) {
        if (item.hint === "Clear all") return item
        for (var i = 0; i < item.children.length; i++) { var b = t.clearButton(item.children[i]); if (b) return b }
        return null
      }""", """[100, () => { t.out.rows = p.count(); t.out.fits = p.heightFor(1) === p.heightFor(0); t.out.held = t.clearButton(p).enabled
        t.isl = { notifRows: [], notifHeld: 0, notifFocus: false }; t.out.none = t.clearButton(p).enabled }]""")
    assert out == {"rows": 1, "fits": True, "held": True, "none": False}


SHELF = """property var isl: ({ shelfRows: [] })
  function files(n) { var o = []; for (var i = 0; i < n; i++) o.push({ path: "/a/f" + i, name: "f" + i, dir: "/a" }); return { shelfRows: o } }
  function find(item, test) {
    if (test(item)) return item
    for (var i = 0; i < item.children.length; i++) { var b = t.find(item.children[i], test); if (b) return b }
    return null
  }
  function label(text) { return t.find(p, function (x) { return x.text === text }) }
  function flick() { return t.find(p, function (x) { return x.contentY !== undefined && x.flickableDirection !== undefined }) }
  // In a window: rows are only positioned in one.
  Window { width: 500; height: 400; visible: true
    I.ShelfPage { id: p; width: 500; island: t.isl; maxRows: 1; height: 100 } }"""


def test_a_file_dropped_on_the_open_empty_shelf_is_visible(box):
    out, _ = box.run(SHELF, """[100, () => { t.out.rows = p.count(); p.height = p.heightFor(p.count()); t.isl = t.files(1) }],
      [200, () => { var l = t.label("f0"); t.out.shown = l !== null && l.visible
                    t.out.inside = l.mapToItem(p, 0, l.height).y <= p.height }]""")
    assert out == {"rows": 1, "shown": True, "inside": True}


def test_every_shelf_file_can_be_scrolled_into_view(box):
    out, _ = box.run(SHELF, """[100, () => { t.isl = t.files(6); p.maxRows = p.count(); p.height = p.heightFor(p.count()) }],
      [200, () => { var l = t.label("f5"); t.out.rows = p.count(); t.out.below = l.mapToItem(p, 0, 0).y > p.height
                    t.flick().contentY = p.maxScroll
                    t.out.above = l.mapToItem(p, 0, 0).y >= 0; t.out.inside = l.mapToItem(p, 0, l.height).y <= p.height }],
      [50, () => { t.isl = t.files(4) }], [100, () => { t.out.top = t.flick().contentY }]""")
    assert out == {"rows": 4, "below": True, "above": True, "inside": True, "top": 0}


def test_a_high_resolution_wheel_moves_one_row_per_notch(box):
    out, _ = box.run(SHELF + "\n  TestEvent { id: ev }", """[100, () => { t.isl = t.files(6); p.height = p.heightFor(p.count()) }],
      [200, () => { for (var i = 0; i < 4; i++) ev.mouseWheel(p, 50, 50, Qt.NoButton, Qt.NoModifier, 0, -15, -1) }],
      [300, () => { t.out.half = t.flick().contentY; for (var i = 0; i < 4; i++) ev.mouseWheel(p, 50, 50, Qt.NoButton, Qt.NoModifier, 0, -15, -1) }],
      [400, () => { t.out.notch = t.flick().contentY === p.rowStep }]""")
    assert out == {"half": 0, "notch": True}


def test_steps_that_arrive_later_have_room_on_the_agents_page(box):
    row = '{ key: "claude:1", source: "claude", app: "Claude", appKey: "claude", host: "", title: "x", status: "working", statusLabel: "working", focusable: false, steps: [] }'
    out, _ = box.run("property var isl: ({ agentRows: [%s], settings: { steps: true } })\n" % row +
                     "Item { I.AgentsPage { id: p; width: 600; height: 300; maxRows: 6; island: t.isl } }",
                     """[100, () => { t.out.before = p.heightFor(1); var r = JSON.parse(JSON.stringify(t.isl.agentRows[0]))
        r.steps = [{ verb: "Runs", target: "a" }, { verb: "Runs", target: "b" }]; t.isl = { agentRows: [r], settings: { steps: true } } }],
      [50, () => { t.out.after = p.heightFor(1); t.isl = { agentRows: [], settings: { steps: false } } }]""")
    assert out["before"] == out["after"]


def test_a_section_rules_between_shown_rows_and_a_chip_draws_its_icon_beside_its_words(box):
    out, _ = box.run("""Window { width: 300; height: 300; visible: true
        Column { width: 300
          I.Section { id: s; width: 300
            Item { width: parent.width; height: 20 }
            Item { id: mid; width: parent.width; height: 20 }
            Item { width: parent.width; height: 20 } }
          I.ActivityButton { id: plain; label: "Do Not Disturb" }
          I.ActivityButton { id: chip; glyph: String.fromCharCode(0xDB80, 0xDC9B); label: "Do Not Disturb" } } }""",
        """[100, () => { t.out.all = s.breaks; t.out.h = s.implicitHeight; t.out.wider = chip.implicitWidth > plain.implicitWidth
                    mid.visible = false }], [50, () => { t.out.two = s.breaks; t.out.shorter = s.implicitHeight }]""")
    assert out == {"all": [20, 40], "h": 60, "wider": True, "two": [20], "shorter": 40}


# ---- timers ----

def test_the_shelf_expiry_rearms_when_nothing_had_expired(box):
    box.expose("ShelfSource.qml", "expiry")
    out, _ = box.run("I.ShelfSource { id: s; enabled: true }",
                     """[50, () => { s.drop(["file:///a/b"]); var x = s.timer; x.stop(); x.triggered(); t.out.running = x.running
                       t.out.rows = s.rows.length }]""")
    assert out == {"running": True, "rows": 1}


def test_reminders_are_not_polled_after_they_are_turned_off(box):
    box.expose("ReminderSource.qml", "after")
    out, _ = box.run("I.ReminderSource { id: s; enabled: true }",
                     """[50, () => { var x = s.timer; x.interval = 60000; x.start()
                       s.enabled = false; t.out.running = x.running }]""")
    assert out == {"running": False}
