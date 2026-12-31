"""Keep tests that run the keybindings menu script away from the live desktop."""

from pathlib import Path

import pytest

# Anything that could put a menu on screen or talk to the compositor.
MENU_COMMANDS = ("omarchy-menu-select", "omarchy-menu", "omarchy-shell", "walker", "hyprctl")


@pytest.fixture(autouse=True)
def _menu_sandbox(request, monkeypatch, tmp_path_factory):
    if "omarchy-menu-keybindings" not in Path(request.node.fspath).read_text():
        return
    sandbox = tmp_path_factory.mktemp("menu-sandbox")
    bin_dir = sandbox / "bin"
    bin_dir.mkdir()
    for name in MENU_COMMANDS:
        (bin_dir / name).write_text("#!/bin/sh\nexit 0\n")
        (bin_dir / name).chmod(0o755)
    monkeypatch.setenv("PATH", str(bin_dir), prepend=":")
    for variable, folder in (("HOME", "home"), ("XDG_CACHE_HOME", "cache"),
                             ("XDG_CONFIG_HOME", "config"), ("XDG_STATE_HOME", "state"),
                             ("XDG_RUNTIME_DIR", "run")):
        monkeypatch.setenv(variable, str(sandbox / folder))
    for variable in ("WAYLAND_DISPLAY", "DISPLAY", "HYPRLAND_INSTANCE_SIGNATURE"):
        monkeypatch.delenv(variable, raising=False)
