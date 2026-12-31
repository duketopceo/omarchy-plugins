"""The keybindings menu end to end, against stubbed Hyprland and menu commands."""

import os
import shutil
import subprocess
from pathlib import Path

import pytest

MENU = Path(__file__).resolve().parents[1] / "machine/bin/omarchy-menu-keybindings"

pytestmark = pytest.mark.skipif(
    not all(shutil.which(tool) for tool in ("lua", "gawk", "jq")),
    reason="the menu needs lua, gawk and jq",
)


def bind(key: str, label: str, arg: str, dispatcher: str = "exec") -> str:
    return (f"bind\n\tmodmask: 64\n\tkey: {key}\n\tkeycode: 0\n"
            f"\tdescription: {label}\n\tdispatcher: {dispatcher}\n\targ: {arg}\n\n")


class Menu:
    def __init__(self, tmp: Path, binds: str, config: str = "") -> None:
        self.tmp = tmp
        self.log = tmp / "dispatched"
        (tmp / "binds").write_text(binds)
        bin_dir = tmp / "bin"
        bin_dir.mkdir()
        stubs = {
            "hyprctl": 'case $1 in binds) cat "$T/binds" ;; dispatch) printf "%s\\n" "${@:2}" >>"$T/dispatched"; echo ok ;; esac',
            "omarchy-menu-select": 'awk -v want="$(cat "$T/pick")" \'NR == want\'',
            "omarchy-cmd-present": '[[ $1 == lua && -e $T/no-lua ]] && exit 1; command -v "$1" >/dev/null',
            "xkbcli": "true",
        }
        for name, body in stubs.items():
            (bin_dir / name).write_text("#!/bin/bash\n" + body + "\n")
            (bin_dir / name).chmod(0o755)
        if config:
            hypr = tmp / "home/.config/hypr"
            hypr.mkdir(parents=True)
            (hypr / "hyprland.lua").write_text(config)
        self.env = {"PATH": f"{bin_dir}:{os.environ['PATH']}", "HOME": str(tmp / "home"),
                    "XDG_CACHE_HOME": str(tmp / "cache"), "T": str(tmp), "LANG": "C.UTF-8"}

    def run(self, *args: str) -> str:
        return subprocess.run(["bash", str(MENU), *args], env=self.env, check=True,
                              capture_output=True, text=True, timeout=60).stdout

    def rows(self) -> list[str]:
        return self.run("--print").splitlines()

    def select(self, needle: str, which: int = 0) -> str:
        matches = [n for n, row in enumerate(self.rows(), 1) if needle in row]
        (self.tmp / "pick").write_text(str(matches[which]))
        self.run()
        return self.log.read_text() if self.log.exists() else ""

    def cached(self) -> list[Path]:
        return list((self.tmp / "cache/omarchy").glob("*.records"))


def test_selected_command_keeps_its_path(tmp_path):
    command = "cat ~/.local/share/omarchy/bin/helper"
    menu = Menu(tmp_path, bind("H", "Helper", command))
    assert command in menu.select("Helper")


def test_unlabelled_row_still_shows_a_short_command(tmp_path):
    menu = Menu(tmp_path, bind("H", "", "~/.local/share/omarchy/bin/helper"))
    row = next(row for row in menu.rows() if "SUPER + H" in row)
    assert row.endswith("→ helper")


@pytest.mark.parametrize("args", [("--sort=used", "--print"), ("--print", "--sort=used")])
def test_sort_applies_on_either_side_of_print(tmp_path, args):
    menu = Menu(tmp_path, bind("A", "Alpha", "a") + bind("Z", "Zulu", "z"))
    tally = tmp_path / "home/.config/omarchy/plugins/io.github.duketopceo.hotkey-tally/bin"
    tally.mkdir(parents=True)
    (tally / "hotkey-tally.py").write_text(
        "import sys\nrows = sys.stdin.readlines()\n"
        "sys.stdout.writelines(sorted(rows, reverse=True) if sys.argv[-1] == 'used' else rows)\n")
    rows = menu.run(*args).splitlines()
    assert rows.index(next(r for r in rows if "Zulu" in r)) < rows.index(next(r for r in rows if "Alpha" in r))


def test_rows_that_translate_alike_keep_their_own_command(tmp_path):
    menu = Menu(tmp_path, bind("F10", "Screenshot", "shot-f10") + bind("XF86AudioMute", "Screenshot", "shot-mute"))
    rows = [row for row in menu.rows() if "Screenshot" in row]
    assert len(set(rows)) == 2
    first = menu.select("Screenshot", 0)
    menu.log.unlink()
    second = menu.select("Screenshot", 1)
    assert {"shot-f10" in first, "shot-mute" in first} == {True, False}
    assert ("shot-f10" in second) != ("shot-f10" in first)


def test_backslashes_in_a_label_still_dispatch(tmp_path):
    menu = Menu(tmp_path, bind("P", r"Path C:\temp", "open-temp"))
    assert "open-temp" in menu.select("Path C:")


@pytest.mark.parametrize("config", ["error('not ready')", "while true do end"], ids=["error", "runaway"])
def test_unfinished_lua_scan_is_shown_but_not_cached(tmp_path, config):
    menu = Menu(tmp_path, bind("A", "Alpha", "a"), config)
    assert any("Alpha" in row for row in menu.rows())
    assert menu.cached() == []


def test_finished_lua_scan_is_cached(tmp_path):
    menu = Menu(tmp_path, bind("A", "Alpha", "a"), "for _, m in ipairs(hl.get_monitors()) do end")
    assert any("Alpha" in row for row in menu.rows())
    assert len(menu.cached()) == 1


def test_missing_lua_is_shown_but_not_cached_until_it_is_installed(tmp_path):
    config = 'hl.bind("SUPER + A", hl.dsp.exec_cmd("run-alpha"), { description = "Alpha" })'
    menu = Menu(tmp_path, bind("A", "Alpha", "7", "__lua"), config)
    (tmp_path / "no-lua").touch()
    assert any("Alpha" in row for row in menu.rows())
    assert menu.cached() == []
    (tmp_path / "no-lua").unlink()
    assert "run-alpha" in menu.select("Alpha")
    assert len(menu.cached()) == 1


def test_records_mode_goes_to_the_packaged_script():
    text = MENU.read_text()
    assert 'if [[ ${1:-} == --records ]]; then\n  exec /usr/bin/omarchy-menu-keybindings "$@"' in text
