"""Island 0.8.0 U3: two live activities show as two capsules drawn as one liquid body (R11, R12)."""
import hashlib
import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

PLUGIN = Path(__file__).resolve().parents[1] / "plugins/io.github.duketopceo.island"
NODE = shutil.which("node")


def run(expr):
    if NODE is None:
        pytest.skip("node not installed")
    pre = "".join(f"const {n}=require({json.dumps(str(PLUGIN / (n + '.js')))});" for n in ("Activity", "Presentation"))
    out = subprocess.run([NODE, "-e", f"{pre}console.log(JSON.stringify({expr}));"],
                         capture_output=True, text=True, check=True, timeout=20)
    return json.loads(out.stdout)


def code(name):
    """Source without // comments."""
    return "\n".join(re.sub(r"//.*", "", line) for line in (PLUGIN / name).read_text().splitlines())


def act(id, priority):
    return f"{{id:'{id}',active:true,priority:{priority},text:'{id}'}}"


def slots(*activities):
    s = run(f"Presentation.split(Activity.layout([{','.join(activities)}],[],false,0))")
    return [a and a["id"] for a in (s["main"], s["second"])]


def test_no_activity_has_no_slots():
    assert slots() == [None, None]
    assert run("Presentation.split(null)") == {"main": None, "second": None}


def test_one_activity_is_one_capsule():
    assert slots(act("media", 50)) == ["media", None]


def test_media_plus_timer_puts_the_higher_priority_in_the_main_capsule():
    assert slots(act("media", 50), act("timer", 70)) == ["timer", "media"]


def test_three_activities_keep_the_top_two():
    assert slots(act("charging", 30), act("media", 50), act("timer", 70)) == ["timer", "media"]


@pytest.mark.parametrize("id,page", [
    ("media", "music"), ("notification", "inbox"), ("agent-attention", "agents"),
    ("timer", "home"), ("charging", "home"),
])
def test_tap_target(id, page):
    assert run(f"Presentation.splitTarget({{id:'{id}'}})") == page


def test_bar_draws_the_split_pill_from_the_layout_and_maps_the_second_tap():
    src = code("IslandBar.qml")
    assert "SplitPill {" in src and "Presentation.split(" in src
    assert "Presentation.splitTarget(" in src
    assert "w.win.hold.ids = [String(" in src and "w.win.clickOpening(" in src
    assert re.search(r"implicitWidth:\s*\w+\.extent", src)


def test_split_pill_is_one_shader_body_that_animates_only_while_unsettled():
    src = code("SplitPill.qml")
    assert src.count("ShaderEffect {") == 1 and "shaders/merge.frag.qsb" in src
    assert "Motion.step(" in src and "Motion.retarget(" in src and "Motion.settled(" in src
    assert re.search(r"FrameAnimation\s*\{[^}]*running:\s*split\.unsettled", src)


def test_reduce_motion_crossfades_without_shader_animation():
    src = code("SplitPill.qml")
    assert "Commons.Style.duration(1) === 0" in src
    assert re.search(r"ShaderEffect\s*\{[^}]*visible:\s*!split\.reduceMotion", src)
    # the spring never starts under reduce-motion
    body = src.split("function aim()", 1)[1].split("\n  }", 1)[0]
    assert re.search(r"if \(split\.reduceMotion\)[^\n]*return", body)
    assert re.search(r"Behavior on opacity\s*\{[^{}]*NumberAnimation\s*\{\s*duration:\s*Motion\.SNAP_MS", src)


def test_compiled_shader_was_built_from_this_source():
    # The sidecar binds each .qsb to the source it was built from; after a
    # recompile (in shaders/): sha256sum merge.frag merge.frag.qsb > merge.frag.sha256
    shaders = PLUGIN / "shaders"
    recorded = dict(line.split()[::-1] for line in (shaders / "merge.frag.sha256").read_text().splitlines())
    assert set(recorded) == {"merge.frag", "merge.frag.qsb"}
    for name, digest in recorded.items():
        assert digest == hashlib.sha256((shaders / name).read_bytes()).hexdigest(), name


def test_the_bubble_is_gone():
    assert not (PLUGIN / "Bubble.qml").exists()
    for path in PLUGIN.rglob("*"):
        if path.suffix in (".qml", ".js", ".md"):
            text = path.read_text()
            assert not re.search(r"Bubble\.qml|(?<![A-Za-z])Bubble \{|bubbleVisible", text), path.name
