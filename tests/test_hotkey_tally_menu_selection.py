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
    assert "shot-f10" in first and "shot-mute" not in first
    assert "shot-mute" in second and "shot-f10" not in second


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


def shared(key: str, command: str) -> str:
    return f'hl.bind("{key}", hl.dsp.exec_cmd("{command}"), {{ description = "Shared" }})\n'


def test_keyless_binds_that_share_a_label_are_listed_but_run_nothing(tmp_path):
    config = shared("SUPER + B", "run-browser") + shared("SUPER + T", "run-terminal")
    menu = Menu(tmp_path, bind("", "Shared", "101", "__lua") + bind("", "Shared", "102", "__lua"), config)
    rows = [row for row in menu.rows() if "Shared" in row]
    assert len(rows) == 2
    for which in (0, 1):
        matches = [n for n, row in enumerate(menu.rows(), 1) if "Shared" in row]
        (tmp_path / "pick").write_text(str(matches[which]))
        result = subprocess.run(["bash", str(MENU)], env=menu.env, capture_output=True, timeout=60)
        assert result.returncode == 1
    assert not menu.log.exists()


def test_reported_keys_still_tell_shared_labels_apart(tmp_path):
    config = shared("SUPER + B", "run-browser") + shared("SUPER + T", "run-terminal")
    menu = Menu(tmp_path, bind("B", "Shared", "101", "__lua") + bind("T", "Shared", "102", "__lua"), config)
    assert "run-terminal" in menu.select("SUPER + T")


@pytest.mark.parametrize("config, target", [
    ("{bind}", ".config/hypr/hyprland.lua"),
    ('dofile(os.getenv("HOME") .. "/extra.lua")', "extra.lua"),
    ('package.path = os.getenv("HOME") .. "/?.lua;" .. package.path\nrequire("extra")', "extra.lua"),
    ('assert(loadfile(os.getenv("HOME") .. "/extra.lua"))()', "extra.lua"),
    ('local home = os.getenv("HOME")\nlocal command = io.open(home .. "/command"):read("l")\n'
     'hl.bind("SUPER + A", hl.dsp.exec_cmd(command), {{ description = "Alpha" }})', "command"),
], ids=["config", "dofile", "require", "loadfile", "data-file"])
def test_changing_only_a_source_command_drops_the_cache(tmp_path, config, target):
    line = 'hl.bind("SUPER + A", hl.dsp.exec_cmd("{}"), {{ description = "Alpha" }})'
    text = config.format(bind=line.format("old-command"))
    home = tmp_path / "home"
    home.mkdir()
    (home / "extra.lua").write_text(line.format("old-command"))
    (home / "command").write_text("old-command\n")
    menu = Menu(tmp_path, bind("A", "Alpha", "7", "__lua"), text)
    assert "old-command" in menu.select("Alpha")
    menu.log.unlink()
    source = home / target
    source.write_text(source.read_text().replace("old-command", "new-command"))
    assert "new-command" in menu.select("Alpha")
    assert len(menu.cached()) == 1


def test_a_source_file_that_appears_drops_the_cache(tmp_path):
    config = ('hl.bind("SUPER + A", hl.dsp.exec_cmd("run-early"), { description = "Alpha" })\n'
              'package.path = os.getenv("HOME") .. "/?.lua;" .. package.path\n'
              'if package.searchpath("later", package.path) then require("later") end')
    menu = Menu(tmp_path, bind("A", "Alpha", "7", "__lua"), config)
    assert "run-early" in menu.select("Alpha")
    menu.log.unlink()
    (tmp_path / "home/later.lua").write_text(
        'hl.bind("SUPER + A", hl.dsp.exec_cmd("run-later"), { description = "Alpha" })')
    assert "run-later" in menu.select("Alpha")


def test_unchanged_sources_are_served_from_the_cache(tmp_path):
    menu = Menu(tmp_path, bind("A", "Alpha", "7", "__lua"),
                'hl.bind("SUPER + A", hl.dsp.exec_cmd("run"), { description = "Alpha" })')
    menu.rows()
    records = menu.cached()[0]
    records.write_text(records.read_text().replace("Alpha", "Cached"))
    assert any("Cached" in row for row in menu.rows())


@pytest.mark.parametrize("key_up_fails", [False, True])
def test_a_shortcut_is_pressed_and_released_in_one_request(tmp_path, key_up_fails):
    menu = Menu(tmp_path, bind("W", "Close", "CTRL,W,", "sendshortcut"))
    if key_up_fails:
        # A stand-in compositor that refuses any request that only releases.
        (tmp_path / "bin/hyprctl").write_text(
            '#!/bin/bash\ncase $1 in binds) cat "$T/binds" ;; dispatch) printf "%s\\n" "${@:2}" >>"$T/dispatched"\n'
            'if [[ $2 == hl.dsp.send_key_state* && $2 == *\'state = "up"\'* ]]; then exit 1; fi; echo ok ;; esac\n')
    requests = menu.select("Close").splitlines()
    assert len(requests) == 1
    assert 'state = "down"' in requests[0] and 'state = "up"' in requests[0]
    assert "hl.timer(" in requests[0]


def test_records_mode_goes_to_the_packaged_script():
    text = MENU.read_text()
    assert 'if [[ ${1:-} == --records ]]; then\n  exec /usr/bin/omarchy-menu-keybindings "$@"' in text
