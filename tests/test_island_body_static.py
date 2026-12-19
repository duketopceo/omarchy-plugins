"""Island 0.7.0 U3: static checks that the body, card and bubble use the Motion-driven morphing shape."""
import re
from pathlib import Path

PLUGIN = Path(__file__).resolve().parents[1] / "plugins/io.github.duketopceo.island"


def qml(name: str) -> str:
    return (PLUGIN / name).read_text()


def test_window_body_size_and_radius_go_through_motion_not_behaviors():
    text = qml("IslandWindow.qml")
    assert not re.search(r"Behavior\s+on\s+(width|height|radius)\b", text)
    assert not re.search(r"NumberAnimation[^}]*property:\s*[\"'](width|height|radius)[\"']", text)
    assert 'import "Motion.js" as Motion' in text
    assert "Motion.step(" in text and "Motion.retarget(" in text and "Motion.nearSettled(" in text


def test_frame_animation_runs_only_while_unsettled():
    text = qml("IslandWindow.qml")
    m = re.search(r"FrameAnimation\s*\{(.*?)\n\s*\}", text, re.DOTALL)
    assert m, "IslandWindow.qml has no FrameAnimation"
    assert re.search(r"running:\s*win\.unsettled\b", m.group(1))


def test_body_is_one_curve_rendered_shape_built_by_shape_js():
    text = qml("IslandWindow.qml")
    assert 'import "Shape.js" as Outline' in text
    assert "Shape.CurveRenderer" in text and "PathSvg" in text and "Outline.build(" in text
    # the old clipped rounded rectangle is gone
    assert "clip: true" not in text.split("id: body", 1)[1].split("ArtTint", 1)[0]


def test_content_slots_take_opacity_from_the_settle_gate():
    text = qml("IslandWindow.qml")
    for slot in ('win.slot === "card" && win.contentOn', 'win.slot === "alert" && win.contentOn'):
        assert slot in text
    assert "Motion.preset(" in text


def test_pure_black_notch_surfaces_stay_pure_black():
    assert "Qt.rgba(0, 0, 0, 1)" in qml("IslandWindow.qml")
    assert "Qt.rgba(0, 0, 0, 1)" in qml("Bubble.qml")


def test_card_keeps_every_page_and_never_toggles_visible_on_the_current_page():
    text = qml("Card.qml")
    assert not re.search(r"visible:\s*card\.page\s*===", text)
    assert len(re.findall(r"opacity:\s*card\.shownPage\s*===", text)) == 11
    assert len(re.findall(r"Behavior on opacity", text)) >= 11


def test_bubble_uses_the_shape_builder_at_circle_size():
    text = qml("Bubble.qml")
    assert 'import "Shape.js" as Outline' in text
    assert "ShapePath" in text and "Outline.build(" in text
    assert "radius: bubble.width / 2" not in text
