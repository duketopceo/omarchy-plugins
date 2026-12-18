"""Island 0.7.0 U6: static checks that the pages sit on the shared grid, atoms and glyph table."""
import re
from pathlib import Path

PLUGIN = Path(__file__).resolve().parents[1] / "plugins/io.github.duketopceo.island"
PAGES = ["MusicPage", "AgentsPage", "SystemPage", "MorePage", "ShotsPage", "MessagesPage",
         "ShelfPage", "InboxPage", "DayflowPage", "PermissionView"]


def code(name):
    """Source without // comments, so prose in a header does not trip a check."""
    text = (PLUGIN / f"{name}.qml").read_text()
    return "\n".join(re.sub(r"//.*", "", line) for line in text.splitlines())


def test_no_unicode_arrows_in_pages_or_the_transfer_glyphs():
    for name in PAGES:
        assert not re.search("[↑↓→←]", code(name)), name
    more = re.sub(r"//.*", "", (PLUGIN / "More.js").read_text())
    assert not re.search("[↑↓→←]", more)


def test_tile_heights_come_from_the_tokens_grid():
    pat = re.compile(r"readonly property int (tileH|rowH|heroH|statH|ringTileH|headH)\s*:\s*(.+)")
    seen = 0
    for name in PAGES:
        for key, value in pat.findall(code(name)):
            seen += 1
            assert "Style.space(" not in value, (name, key, value)
            assert "Tokens." in value or "spacing.controlHeight" in value, (name, key, value)
    assert seen >= 9


def test_pages_that_use_the_grid_import_tokens():
    for name in PAGES:
        if re.search(r"Tokens\.", code(name)):
            assert 'import "Tokens.js" as Tokens' in code(name), name


def test_no_square_outlined_buttons():
    for name in PAGES:
        assert not re.search(r"outlined:\s*true", code(name)), name


def test_no_dimmed_foreground_opacity():
    # R12: muted text is Color.muted (Txt `muted` / caption), never an opacity-dimmed foreground.
    for name in PAGES:
        bad = re.findall(r"\bopacity:[^\n]*0\.[3-8]\d?\b", code(name))
        assert not bad, (name, bad)


def _states():
    """{(page, 'Empty state'|'Source unavailable'): (title, hint)} from DESIGN.md's boxes."""
    text = (PLUGIN / "DESIGN.md").read_text()
    out = {}
    for page, body in re.findall(r"^## Page: (\w+)\n(.*?)(?=^## |\Z)", text, re.M | re.S):
        for state in ("Empty state", "Source unavailable"):
            sec = re.search(rf"^### {state}\n(.*?)(?=^### |\Z)", body, re.M | re.S)
            if not sec:
                continue
            lines = [m.strip() for m in re.findall(r"│([^│\n]*)│", sec.group(1))]
            lines = [l for l in lines if l and l != "[g]"]
            if len(lines) == 2:
                out[(page, state)] = tuple(lines)
    return out


# Each state a page builds today. A source-unavailable state needs a signal the page already has:
# the other pages are hidden by Pages.exists while their source is off, so they only build Empty.
BUILT = {
    "music": "Empty state", "agents": "Empty state", "system": "Empty state", "shots": "Empty state",
    "messages": "Empty state", "shelf": "Empty state", "inbox": "Empty state",
    "dayflow": "Source unavailable",
}
PAGE_FILE = {p: p.capitalize() + "Page" for p in BUILT}


def test_design_md_states_parse():
    st = _states()
    assert st[("music", "Empty state")] == ("Nothing playing", "Start a player and it appears here")


def test_empty_and_unavailable_states_match_design_md():
    st = _states()
    for page, state in BUILT.items():
        title, hint = st[(page, state)]
        src = code(PAGE_FILE[page])
        assert f'"{title}"' in src, (page, title)
        assert f'"{hint}"' in src, (page, hint)
        assert re.search(r"EmptyNote\s*\{[^}]*glyph:\s*Glyphs\.", src, re.S), page


def test_empty_note_draws_glyph_title_and_hint():
    note = code("EmptyNote")
    assert "property string glyph" in note and "property string hint" in note
