"""Transfer activity only reports observable local signals."""
import importlib.machinery
import importlib.util
import os
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "plugins/io.github.duketopceo.island/bin/island-transfers"
loader = importlib.machinery.SourceFileLoader("island_transfers", str(SCRIPT))
spec = importlib.util.spec_from_loader(loader.name, loader)
transfers = importlib.util.module_from_spec(spec)
loader.exec_module(transfers)


def test_only_recent_regular_partial_files_count(tmp_path):
    active = tmp_path / "active.crdownload"
    active.write_bytes(b"123")
    old = tmp_path / "old.part"
    old.write_bytes(b"1234")
    os.utime(old, (100, 100))
    (tmp_path / "complete.zip").write_bytes(b"ignored")
    (tmp_path / "link.part").symlink_to(active)
    assert transfers.downloads(tmp_path, active.stat().st_mtime + 2) == {"count": 1, "bytes": 3}


def test_update_requires_exact_script_argument(tmp_path):
    proc = tmp_path / "proc"
    (proc / "42").mkdir(parents=True)
    (proc / "42/cmdline").write_bytes(b"/bin/bash\0/usr/share/omarchy/bin/omarchy-update\0-y\0")
    assert transfers.update_running(proc) is True
    (proc / "42/cmdline").write_bytes(b"/bin/bash\0/tmp/not-omarchy-update\0")
    assert transfers.update_running(proc) is False
