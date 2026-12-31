"""Steps.js: display redaction of Claude step lines, cross-checked against the hook helper."""
import importlib.machinery
import importlib.util
import json
import shutil
import subprocess
from pathlib import Path

import pytest

PLUGIN = Path(__file__).resolve().parents[1] / "plugins/io.github.duketopceo.island"
MOD = PLUGIN / "Steps.js"
HOOK = PLUGIN / "bin/island-claude-hook"

pytestmark = pytest.mark.skipif(shutil.which("node") is None, reason="node not installed")


def js(expr: str, arg=None):
    script = (f"const S=require({json.dumps(str(MOD))});"
              "const a=JSON.parse(require('fs').readFileSync(0,'utf8'));"
              f"process.stdout.write(JSON.stringify({expr}));")
    r = subprocess.run(["node", "-e", script], input=json.dumps(arg), capture_output=True, text=True,
                       timeout=20, check=True)
    return json.loads(r.stdout)


def hook():
    loader = importlib.machinery.SourceFileLoader("island_claude_hook_for_steps", str(HOOK))
    spec = importlib.util.spec_from_loader(loader.name, loader)
    mod = importlib.util.module_from_spec(spec)
    loader.exec_module(mod)
    return mod


# command -> program name the plan requires (None: only the cross-check applies)
PLAN_CASES = [
    ("API_KEY=sk-secret python x.py", "python"),
    ("sudo -u u curl https://x", "curl"),
    ("env A=b cmd", "cmd"),
    ('cd x && curl -H "Authorization: Bearer abc" https://x', "curl"),
    ("$(whoami) --flag", "a command"),
    ("dir/--flag value", "a command"),
    ("pytest tests/ -q", "pytest"),
    ("/usr/bin/git status", "git"),
    # an option's argument is never taken for the program (#99)
    ("env -u NAME curl https://x", "curl"),
    ("env -i -u NAME --chdir /srv curl x", "curl"),
    ("env --unset=NAME -uOTHER curl x", "curl"),
    ("env -S 'secret arg' x", "a command"),
    ("env -iu NAME curl x", "a command"),
    ("env --later NAME curl x", "a command"),
    ("env constructor x", "constructor"),
    ("time -f %e -o out.txt make", "make"),
    ("sudo --user root id", "id"),
    ("sudo -nu root id", "a command"),
    ("sudo env -u NAME nohup make", "make"),
    # a quoted or escaped value may hold spaces, so what follows it is not trusted
    ('PASSWORD="correct horse battery" psql', "a command"),
    ("TOKEN=a\\ hunter2 curl x", "a command"),
    ("TOKEN=$(cat hunter2 file) curl x", "a command"),
    ("env PW='x hunter2 y' make", "a command"),
    ('sudo -p "pw hunter2 x" id', "a command"),
    ('sudo --prompt="pw hunter2 x" id', "a command"),
    ("time -f '%e hunter2 z' make", "a command"),
    ("FOO=$HOME/bin make", "make"),
]
EXTRA = [
    "", "   ", "cd x", "cd x; ls -la", "cd a && cd b && make", "cd /a/b && FOO=1 BAR=2 node s.js",
    "nohup -p python3 x", "time -p make", "env -i A=b go build", "sudo", "sudo -n -u root -- id", "sudo -u",
    "sudo -g wheel -h host ls", "sudo -E env A=1 time nohup ./run.sh", "A=1 B=2", "-rf /", "./local/bin/tool x",
    "a" * 33, "ok_name_but_underscore", "x.y+z-1 q", "tab\tseparated\targs", "\x1cweird\x1fsep",
    "cd　x　&&　ls", "env env env", "time -- ls", "'quoted' arg", "$HOME/bin/run", "pyéthon x",
]


@pytest.mark.parametrize("command,want", PLAN_CASES)
def test_program_name_matches_the_plan(command, want):
    assert js("S.programOf(a)", command) == want
    assert js("S.line({verb:'Runs',target:a})", command) == "Runs " + want


def test_programof_matches_python_helper_on_every_input():
    h = hook()
    table = [c for c, _ in PLAN_CASES] + EXTRA
    got = js("a.map(function (c) { return S.programOf(c) })", table)
    want = [h.program_of(c) for c in table]
    assert got == want


def test_a_secret_never_reaches_a_line():
    cmd = 'cd x && curl -H "Authorization: Bearer abc" https://example.com'
    out = js("S.lines([{verb:'Runs',target:a}])", cmd)
    assert out == ["Runs curl"]
    assert "abc" not in json.dumps(out) and "Bearer" not in json.dumps(out)
    # even a rewritten step file holding a whole command line shows only its program
    assert js("S.lines([{verb:'Runs',target:a}])", "API_KEY=sk-secret python x.py") == ["Runs python"]


def test_file_target_is_a_basename_and_host_is_a_bare_host():
    steps = [{"verb": "Edits", "target": "/a/b/Island.qml"}, {"verb": "Fetches", "target": "Example.COM"},
             {"verb": "Fetches", "target": "https://example.com/x?token=1"}, {"verb": "Writes", "target": "dir/"}]
    assert js("S.lines(a)", steps) == ["Edits Island.qml", "Fetches example.com", "Fetches", "Writes dir"]


def test_unknown_verb_and_fields_are_not_shown():
    steps = [{"verb": "Exfiltrates", "target": "secret", "text": "prompt text", "output": "x"},
             {"verb": "Searches", "target": "password"}, {"verb": "constructor", "target": "x"}, "junk", None, 5]
    cleaned = js("S.clean(a)", steps)
    assert cleaned == [{"verb": "Uses a tool", "target": ""}, {"verb": "Searches", "target": ""},
                       {"verb": "Uses a tool", "target": ""}]
    assert "secret" not in json.dumps(cleaned) and "prompt" not in json.dumps(cleaned)


def test_at_most_four_newest_first_and_junk_list_is_empty():
    steps = [{"verb": "Runs", "target": f"p{i}"} for i in range(6)]
    assert js("S.lines(a)", steps) == ["Runs p0", "Runs p1", "Runs p2", "Runs p3"]
    assert js("S.lines(a, 1)", steps) == ["Runs p0"]
    assert js("S.lines(a)", None) == [] and js("S.lines(a)", "x") == [] and js("S.lines(a)", {"a": 1}) == []


def test_target_is_tidied_and_capped_like_the_helper():
    h = hook()
    name = "x\x07y" + "z" * 80
    got = js("S.line({verb:'Edits',target:a})", name)
    want = "Edits " + h._tidy(name.rstrip("/").rsplit("/", 1)[-1])
    assert got == want and len(got) <= len("Edits ") + 60 and "\x07" not in got


def test_the_generic_target_is_shown_whole():
    assert js("S.lines(a)", [{"verb": "Runs", "target": "a command"}]) == ["Runs a command"]
    h = hook()
    step = h.step_of("Bash", {"command": "$(whoami) --flag"})
    assert js("S.line(a)", step) == "Runs a command"
