"""The menu's Lua scan changes nothing, and never guesses or corrupts a row."""

import os

import pytest

from test_hotkey_tally_menu_selection import Menu, bind, pytestmark  # noqa: F401


def exec_bind(key: str, label: str, command: str) -> str:
    return f'hl.bind("{key}", hl.dsp.exec_cmd("{command}"), {{ description = "{label}" }})\n'


def keyless(label: str, handle: str, dispatcher: str = "__lua") -> str:
    return bind("", label, handle, dispatcher)


def run_row(menu: Menu, needle: str, which: int = 0) -> str:
    """Pick a row that may refuse to run; return what reached hyprctl."""
    rows = [n for n, row in enumerate(menu.rows(), 1) if needle in row]
    (menu.tmp / "pick").write_text(str(rows[which]))
    import subprocess
    from test_hotkey_tally_menu_selection import MENU
    subprocess.run(["bash", str(MENU)], env=menu.env, capture_output=True, text=True, timeout=60)
    return menu.log.read_text() if menu.log.exists() else ""


SIDE_EFFECTS = {
    "execute": 'os.execute("touch " .. T .. "/made")',
    "remove": 'os.remove(T .. "/kept")',
    "rename": 'os.rename(T .. "/kept", T .. "/made")',
    "open-w": 'local f = io.open(T .. "/kept", "w") f:write("x") f:close()',
    "open-a": 'io.open(T .. "/kept", "a"):write("x"):close()',
    "open-r+": 'io.open(T .. "/kept", "r+"):write("x"):close()',
    "output": 'io.output(T .. "/made"):write("x")',
    "tmpname": 'local name = os.tmpname() local f = io.open(name, "w") f:close()',
    "tmpfile": 'io.tmpfile():write("x")',
    "exit": 'os.exit(0)',
}


@pytest.mark.parametrize("call", SIDE_EFFECTS.values(), ids=SIDE_EFFECTS.keys())
def test_scan_holds_back_side_effects_and_does_not_cache(tmp_path, call):
    (tmp_path / "kept").write_text("kept")
    config = f'local T = "{tmp_path}"\n{call}\n' + exec_bind("SUPER + A", "Alpha", "run-alpha")
    menu = Menu(tmp_path, bind("A", "Alpha", "7", "__lua"), config)
    # os.exit cannot be held back and carried on from; the rest can.
    if call != "os.exit(0)":
        assert "run-alpha" in menu.select("Alpha")
    assert any("Alpha" in row for row in menu.rows())
    assert (tmp_path / "kept").read_text() == "kept"
    assert not (tmp_path / "made").exists()
    assert menu.cached() == []


def test_removing_a_missing_file_leaves_the_scan_complete(tmp_path):
    config = (f'assert(os.remove("{tmp_path}/none") == nil)\n'
              f'assert(os.rename("{tmp_path}/none", "{tmp_path}/other") == nil)\n'
              + exec_bind("SUPER + A", "Alpha", "run-alpha"))
    menu = Menu(tmp_path, bind("A", "Alpha", "7", "__lua"), config)
    assert "run-alpha" in menu.select("Alpha")
    assert len(menu.cached()) == 1


@pytest.mark.parametrize("dispatcher", ["__lua", "HL.Dispatcher(exec_cmd)", "function: 0x1"])
def test_lua_row_without_a_key_is_not_run(tmp_path, dispatcher):
    menu = Menu(tmp_path, keyless("Alpha", "41", dispatcher) + keyless("Alpha", "42", dispatcher))
    assert len([row for row in menu.rows() if "Alpha" in row]) == 2
    assert run_row(menu, "Alpha") == ""


def test_lua_row_the_scan_does_not_know_is_not_run(tmp_path):
    menu = Menu(tmp_path, bind("A", "Alpha", "41", "__lua") + bind("A", "Alpha", "42", "__lua"))
    assert len([row for row in menu.rows() if "Alpha" in row]) == 2
    assert run_row(menu, "Alpha") == ""


def test_incomplete_scan_does_not_fill_in_missing_keys(tmp_path):
    config = exec_bind("SUPER + A", "Alpha", "first") + exec_bind("SUPER + C", "Gamma", "run-gamma") + "error('stop')\n"
    binds = keyless("Alpha", "41") + keyless("Alpha", "42") + bind("C", "Gamma", "43", "__lua")
    menu = Menu(tmp_path, binds, config)
    rows = [row for row in menu.rows() if "Alpha" in row]
    assert len(rows) == 2 and not any("+ A" in row for row in rows)
    assert run_row(menu, "Alpha") == ""
    assert "run-gamma" in menu.select("Gamma")


@pytest.mark.parametrize("separator", ["\t", "\n", "\r", "\x1f"], ids=["tab", "newline", "return", "unit"])
def test_separator_in_a_description_keeps_the_command(tmp_path, separator):
    escaped = f"\\{ord(separator):03d}"
    label = f"Alpha{separator}exec{separator}wrong"
    config = exec_bind("SUPER + A", f"Alpha{escaped}exec{escaped}wrong", "run-alpha")
    menu = Menu(tmp_path, bind("A", label, "7", "__lua"), config)
    (row,) = [row for row in menu.rows() if "Alpha" in row]
    assert row.endswith("→ Alpha exec wrong")
    assert menu.select("Alpha").splitlines() == ['hl.dsp.exec_cmd("run-alpha")']


def test_separators_in_an_argument_reach_the_dispatcher(tmp_path):
    config = exec_bind("SUPER + A", "Alpha", "printf\\t1\\nsecond\\n")
    menu = Menu(tmp_path, bind("A", "Alpha", "7", "__lua"), config)
    assert menu.select("Alpha") == 'hl.dsp.exec_cmd("printf\\t1\\nsecond\\n")\n'


def test_multi_line_argument_from_hyprctl_is_whole(tmp_path):
    menu = Menu(tmp_path, bind("A", "Alpha", "first\n\nsecond\tthird"))
    assert menu.select("Alpha") == 'hl.dsp.exec_cmd("first\\n\\nsecond\\tthird")\n'


def test_bind_without_a_key_does_not_shift_the_fields(tmp_path):
    config = 'hl.bind("SUPER", hl.dsp.exec_cmd("only-mod"), { description = "Alpha" })\n'
    menu = Menu(tmp_path, keyless("Alpha", "41"), config)
    assert not any("exec +" in row for row in menu.rows())
    assert run_row(menu, "Alpha") == ""


def test_config_output_is_not_read_as_a_binding(tmp_path):
    config = ('io.write("noise")\n' + exec_bind("SUPER + A", "Alpha", "run-alpha")
              + 'print("64\\tAlpha\\tA\\texec\\tforged")\n')
    menu = Menu(tmp_path, bind("A", "Alpha", "7", "__lua"), config)
    assert "run-alpha" in menu.select("Alpha")
    assert "forged" not in menu.log.read_text()


@pytest.mark.parametrize("edit", ["echo '-- edited' >> {p}", "rm {p}", "mv {p} {p}.old"],
                         ids=["write", "remove", "move"])
def test_source_edited_during_the_scan_is_not_cached(tmp_path, edit):
    part = tmp_path / "home/.config/hypr/part.lua"
    command = edit.format(p=part)
    config = f'dofile("{part}")\nio.popen([[{command}]]):close()\n'
    menu = Menu(tmp_path, bind("A", "Alpha", "a"), config)
    part.write_text("-- part\n")
    assert any("Alpha" in row for row in menu.rows())
    assert menu.cached() == []
    assert os.listdir(tmp_path / "cache/omarchy") == []


def test_tabbed_label_is_still_counted(tmp_path):
    from pathlib import Path
    import shutil
    menu = Menu(tmp_path, bind("A", "Alpha\tBeta", "a"))
    plugin = tmp_path / "home/.config/omarchy/plugins/io.github.duketopceo.hotkey-tally/bin"
    plugin.mkdir(parents=True)
    script = Path(__file__).resolve().parents[1] / "plugins/io.github.duketopceo.hotkey-tally/bin/hotkey-tally.py"
    shutil.copy(script, plugin / "hotkey-tally.py")
    menu.env["XDG_STATE_HOME"] = str(tmp_path / "state")
    import subprocess
    subprocess.run(["python3", str(script), "record", "--key", "SUPER + A", "--label", "Alpha\tBeta"],
                   env=menu.env, check=True)
    (row,) = [row for row in menu.rows() if "Alpha" in row]
    assert row.endswith("→ Alpha Beta  ×1")
