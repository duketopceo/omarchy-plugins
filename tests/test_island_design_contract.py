"""Island DESIGN.md coverage: every page id and named surface has a section (U1, KTD1)."""

import json
import os
import re
import shutil
import subprocess
from pathlib import Path

PLUGIN = Path(__file__).resolve().parents[1] / "plugins/io.github.duketopceo.island"
DESIGN = PLUGIN / "DESIGN.md"
NODE = shutil.which("node")

SURFACES = [
    "compact",
    "two-slot",
    "media pill",
    "alert",
    "permission card",
    "home busy",
    "home idle",
    "settings",
]
PRESETS = ["open", "resize", "close", "snap"]
PAGE_STATES = ["empty state", "source unavailable"]


def page_ids():
    """PAGE_IDS from Pages.js, read through node when available, else by regex."""
    if NODE:
        script = f"console.log(JSON.stringify(require({json.dumps(str(PLUGIN / 'Pages.js'))}).PAGE_IDS));"
        r = subprocess.run(
            [NODE, "-e", script],
            capture_output=True,
            text=True,
            timeout=20,
            check=True,
            env={**os.environ},
        )
        return json.loads(r.stdout)
    src = (PLUGIN / "Pages.js").read_text()
    body = re.search(r"var PAGE_IDS = \[(.*?)\]", src, re.DOTALL).group(1)
    return re.findall(r'"([^"]+)"', body)


def sections(doc):
    """[(level, heading text lowercased, body text)] in document order."""
    out = []
    cur = None
    for line in doc.splitlines():
        m = re.match(r"^(#{2,3}) (.+?)\s*$", line)
        if m:
            cur = [len(m.group(1)), m.group(2).strip().lower(), []]
            out.append(cur)
        elif cur is not None:
            cur[2].append(line)
    return [(lvl, head, "\n".join(body)) for lvl, head, body in out]


def check_coverage(doc, ids):
    """List of problems; empty means the document covers every page, surface and preset."""
    problems = []
    secs = sections(doc)
    heads = [h for _, h, _ in secs]

    for pid in ids:
        want = f"page: {pid.lower()}"
        if want not in heads:
            problems.append(f"missing heading '## Page: {pid}'")
            continue
        i = heads.index(want)
        subs = []
        for lvl, head, _ in secs[i + 1 :]:
            if lvl == 2:
                break
            subs.append(head)
        for st in PAGE_STATES:
            if st not in subs:
                problems.append(f"page '{pid}' has no '### {st.title()}' subsection")

    plain = [re.sub(r"^(surface|page):\s*", "", h) for h in heads]
    for s in SURFACES:
        if s not in plain:
            problems.append(f"missing surface heading '{s}'")

    motion = [b for _, h, b in secs if h == "motion"]
    if not motion:
        problems.append("missing '## Motion' section")
    else:
        rows = [
            r.split("|")[1].strip().lower()
            for r in motion[0].splitlines()
            if r.startswith("|") and len(r.split("|")) > 2
        ]
        for p in PRESETS:
            if p not in rows:
                problems.append(f"motion table has no '{p}' row")
        if "120" not in motion[0]:
            problems.append("motion section does not state the 120 ms reveal")
    return problems


def good_doc(ids):
    parts = []
    for pid in ids:
        parts.append(f"## Page: {pid}\n### Empty state\nx\n### Source unavailable\nx\n")
    for s in SURFACES:
        parts.append(f"## Surface: {s.title()}\nx\n")
    parts.append(
        "## Motion\n| Preset | Duration | Bounce |\n|---|---|---|\n"
        + "".join(f"| {p} | 0.4 s | 0 |\n" for p in PRESETS)
        + "reveal 120 ms\n"
    )
    return "\n".join(parts)


# ---- the checker itself, on synthetic documents ----


def test_checker_accepts_a_complete_synthetic_doc():
    ids = ["home", "music"]
    assert check_coverage(good_doc(ids), ids) == []


def test_checker_fails_on_a_fake_missing_page_id():
    ids = ["home", "music"]
    problems = check_coverage(good_doc(ids), ids + ["fake_page"])
    assert any("fake_page" in p for p in problems)


def test_checker_fails_when_a_page_lacks_empty_state():
    ids = ["home"]
    doc = good_doc(ids).replace("### Empty state\nx\n", "")
    assert any("Empty State" in p for p in check_coverage(doc, ids))


def test_checker_fails_when_a_preset_or_surface_is_missing():
    ids = ["home"]
    doc = (
        good_doc(ids)
        .replace("| snap | 0.4 s | 0 |\n", "")
        .replace("## Surface: Alert\nx\n", "")
    )
    problems = check_coverage(doc, ids)
    assert any("'snap'" in p for p in problems)
    assert any("'alert'" in p for p in problems)


# ---- the real document ----


def test_design_md_covers_every_page_surface_and_preset():
    assert DESIGN.exists(), "plugins/io.github.duketopceo.island/DESIGN.md is missing"
    assert check_coverage(DESIGN.read_text(), page_ids()) == []


def test_design_md_is_ascii_or_box_drawing_only():
    text = DESIGN.read_text()
    bad = sorted(
        {
            c
            for c in text
            if ord(c) > 127
            and not (0x2500 <= ord(c) <= 0x257F)
            and not (0x2580 <= ord(c) <= 0x259F)
        }
    )
    assert bad == [], f"non-ASCII characters outside box drawing: {bad}"


def test_design_md_records_approval_status_near_the_top():
    head = "\n".join(DESIGN.read_text().splitlines()[:12])
    assert re.search(r"^Approval: ", head, re.MULTILINE)
