"""Island 0.8.0 U4: static checks for the shared album-art wash (ArtWash.qml) on the Home media hero."""
import re
from pathlib import Path

PLUGIN = Path(__file__).resolve().parents[1] / "plugins/io.github.duketopceo.island"


def qml(name: str) -> str:
    return (PLUGIN / name).read_text()


def test_wash_reads_the_art_picks_the_tint_and_dims_it():
    text = qml("ArtWash.qml")
    assert "ArtTint {" in text
    assert "Tint.pick(" in text
    assert "Tint.washDimStops(" in text


def test_no_art_colours_means_no_wash():
    text = qml("ArtWash.qml")
    assert re.search(r"opacity:\s*wash\.shown && wash\.artColors\.length > 0 && wash\.dim >= 0 \? 1 : 0", text)
    assert re.search(r"visible:\s*opacity > 0\.01", text)


def test_home_media_hero_has_one_wash_under_its_content():
    text = qml("HomePage.qml")
    assert text.count("ArtWash {") == 1
    block = text.split("ArtWash {", 1)[1].split("HoverButton {", 1)[0]
    assert 'page.composed.hero.kind === "media"' in block


def test_the_window_uses_the_shared_wash_and_has_no_inline_gradient():
    text = qml("IslandWindow.qml")
    assert "ArtWash {" in text and "LinearGradient" not in text


def test_dim_measures_the_composited_body_and_the_caption_ink():
    text = qml("ArtWash.qml")
    assert "Tokens.captionColor(" in text
    assert "Tint.behind(" in text and "wash.surfaceAlpha" in text
    assert re.search(r"Tint\.washDimStops\([^;]*?\[ink, \{ r: c\.r", text)
    assert "surfaceAlpha: win.surfaceAlpha" in qml("IslandWindow.qml")
