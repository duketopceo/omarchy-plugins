"""Island 0.7.0 U4: static checks on the shared atoms (shape family, state fills, type roles)."""
import re
from pathlib import Path

PLUGIN = Path(__file__).resolve().parents[1] / "plugins/io.github.duketopceo.island"
ATOMS = ["Plate", "GlyphButton", "HoverButton", "Tag", "Txt", "Face", "ActivityButton", "ActivityRow",
         "HintBubble", "AlertView", "EmptyNote", "HeaderRow", "CountBadge", "Icon"]


def src(name):
    return (PLUGIN / f"{name}.qml").read_text()


def code(name):
    """Source without // comments, so prose in a header does not trip a check."""
    return "\n".join(re.sub(r"//.*", "", line) for line in src(name).splitlines())


def test_no_numeric_literal_alpha_in_atoms():
    pat = re.compile(r"Qt\.alpha\([^()]*(?:\([^()]*\)[^()]*)*,\s*[0-9.]+\s*\)")
    bad = {n: pat.findall(code(n)) for n in ATOMS if pat.search(code(n))}
    assert not bad, bad


def test_no_literal_radius_number_in_atoms():
    bad = {n: re.findall(r"\bradius:\s*\d[\w.]*", code(n)) for n in ATOMS if re.search(r"\bradius:\s*\d", code(n))}
    assert not bad, bad


def test_no_dimmed_text_opacity():
    bad = {n: re.findall(r"opacity:\s*[^\n]*0\.(?:65|45)\b", code(n)) for n in ATOMS
           if re.search(r"opacity:\s*[^\n]*0\.(?:65|45)\b", code(n))}
    assert not bad, bad


def test_txt_has_the_type_roles_from_tokens():
    t = code("Txt")
    assert "Tokens.typeRoles" in t and "Tokens.captionColor" in t


def test_activity_button_is_a_filled_chip_not_an_outline():
    a = code("ActivityButton")
    assert "Tokens.radius(" in a
    assert "border.width" not in a and not re.search(r"outlined:\s*true", a)


def test_hover_button_keeps_press_scale_and_instant_hover():
    h = code("HoverButton")
    assert "Controls.look" in h and "look.scale" in h
    assert "Behavior on color" not in h and "Behavior on opacity" not in h
    assert "Style.hoverFillAlpha" in h and "Style.pressedFillAlpha" in h and "Style.selectedFillAlpha" in h
    assert "Tokens.radius(" in h


def test_plate_uses_normal_fill_and_plate_radius():
    p = code("Plate")
    assert "Style.normalFillAlpha" in p and "Tokens.plateRadius(" in p


def test_hint_bubble_fades_in_with_snap_preset():
    h = code("HintBubble")
    assert "Motion.SNAP_MS" in h and "opacity" in h
