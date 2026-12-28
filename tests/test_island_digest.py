"""Island 0.8.0 U7: opt-in AI digest through OpenRouter, with a hard daily spend cap.

No test makes a paid call: a local HTTP server stands in for OpenRouter and a
fake omaseal on PATH returns a sentinel key.
"""
import datetime
import importlib.util
import io
import json
import os
import shutil
import subprocess
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from importlib.machinery import SourceFileLoader
from pathlib import Path

import pytest

PLUGIN = Path(__file__).resolve().parents[1] / "plugins/io.github.duketopceo.island"
HELPER = PLUGIN / "bin/island-digest"
NODE = shutil.which("node")
SENTINEL = "sk-or-SENTINEL-KEY-000"


def fake(*parts):
    """A token-shaped test string built from fragments, so the source holds no
    literal token for secret scanners to flag. Every value here is fake."""
    return "".join(parts)


class Fake:
    """A stand-in OpenRouter: /models pricing and /chat/completions."""

    def __init__(self, cost=0.002, fail=False, price=(0.000001, 0.000002), garbled=False,
                 pricing=None, redirect=None, on_post=None):
        self.requests = []
        self.gets = []
        self.cost, self.fail, self.price, self.garbled = cost, fail, price, garbled
        fake = self

        class H(BaseHTTPRequestHandler):
            def log_message(self, *a):
                pass

            def do_GET(self):
                fake.gets.append(self.headers.get("Authorization"))
                listed = {"prompt": str(fake.price[0]), "completion": str(fake.price[1]), **(pricing or {})}
                self._send(200, {"data": [{"id": "cheap/model", "pricing": listed}]})

            def do_POST(self):
                raw = self.rfile.read(int(self.headers.get("Content-Length", 0)))
                fake.requests.append({"auth": self.headers.get("Authorization"), "body": json.loads(raw)})
                if on_post:
                    on_post()
                if redirect:
                    self.send_response(redirect[0])
                    self.send_header("Location", redirect[1])
                    self.send_header("Content-Length", "0")
                    self.end_headers()
                    return
                if fake.fail:
                    self._send(500, {"error": "boom"})
                    return
                if fake.garbled:
                    self._send(200, {"unexpected": True})
                    return
                usage = {"cost": fake.cost} if fake.cost is not None else {}
                self._send(200, {"choices": [{"message": {"content": "- Two meetings today"}}], "usage": usage})

            def _send(self, code, obj):
                data = json.dumps(obj).encode()
                self.send_response(code)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(data)))
                self.end_headers()
                self.wfile.write(data)

        self.server = ThreadingHTTPServer(("127.0.0.1", 0), H)
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        self.base = f"http://127.0.0.1:{self.server.server_port}/api/v1"

    def close(self):
        self.server.shutdown()


@pytest.fixture
def env(tmp_path):
    bindir = tmp_path / "bin"
    bindir.mkdir()
    (bindir / "omaseal").write_text(f"#!/bin/sh\n[ \"$1\" = get ] && printf '%s' '{SENTINEL}'\n")
    (bindir / "omaseal").chmod(0o755)
    e = dict(os.environ, PATH=f"{bindir}:{os.environ['PATH']}")
    return e


def run(env, tmp_path, fake, payload, cap=0.05):
    args = [str(HELPER), "run", "--root", str(tmp_path / "state"), "--endpoint", fake.base]
    full = {"settings": {"cap": cap, "model": "cheap/model", "account": "island", "excludeApps": ["1Password"]}}
    full.update(payload)
    r = subprocess.run(args, input=json.dumps(full), capture_output=True, text=True, timeout=30, env=env, check=False)
    return json.loads(r.stdout), r


def spend_file(tmp_path):
    return tmp_path / "state/omarchy/island/digest-spend.json"


def seed_spend(tmp_path, amount):
    f = spend_file(tmp_path)
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(json.dumps({"date": datetime.date.today().isoformat(), "spent": amount}))


INBOX = [{"app": "Mail", "summary": "Dana", "body": "Lunch at noon?"}]


def test_call_allowed_when_worst_case_fits_the_cap(env, tmp_path):
    fake = Fake()
    try:
        seed_spend(tmp_path, 0.02)
        out, _ = run(env, tmp_path, fake, {"inbox": INBOX, "agenda": []})
        assert out["ok"] is True and out["text"] == "- Two meetings today"
        assert json.loads(spend_file(tmp_path).read_text())["spent"] == pytest.approx(0.022)
    finally:
        fake.close()


def test_call_refused_when_worst_case_would_pass_the_cap(env, tmp_path):
    # Expensive model: 300 output tokens alone cost $0.03, and $0.02 is spent of $0.05.
    fake = Fake(price=(0.00001, 0.0001))
    try:
        seed_spend(tmp_path, 0.02)
        out, _ = run(env, tmp_path, fake, {"inbox": INBOX, "agenda": []})
        assert out == {"ok": False, "reason": "cap"}
        assert fake.requests == []
    finally:
        fake.close()


def test_missing_usage_cost_records_the_full_cap(env, tmp_path):
    fake = Fake(cost=None)
    try:
        out, _ = run(env, tmp_path, fake, {"inbox": INBOX, "agenda": []})
        assert out["ok"] is True
        assert json.loads(spend_file(tmp_path).read_text())["spent"] == pytest.approx(0.05)
        out2, _ = run(env, tmp_path, fake, {"inbox": INBOX, "agenda": []})
        assert out2 == {"ok": False, "reason": "cap"}
    finally:
        fake.close()


def test_spend_resets_on_a_new_day(env, tmp_path):
    fake = Fake()
    try:
        f = spend_file(tmp_path)
        f.parent.mkdir(parents=True)
        f.write_text(json.dumps({"date": "2000-01-01", "spent": 9.0}))
        out, _ = run(env, tmp_path, fake, {"inbox": INBOX, "agenda": []})
        assert out["ok"] is True
    finally:
        fake.close()


def test_codes_links_and_keys_are_scrubbed_before_sending(env, tmp_path):
    fake = Fake()
    try:
        body = "Your code is 482913, reset at https://x.example/r?t=abc and key sk-or-v1-abcdef0123456789abcdef"
        run(env, tmp_path, fake, {"inbox": [{"app": "Mail", "summary": "Bank", "body": body}], "agenda": []})
        sent = json.dumps(fake.requests[0]["body"])
        assert "482913" not in sent and "https://" not in sent and "sk-or-v1" not in sent
        assert "[code]" in sent and "[link]" in sent
    finally:
        fake.close()


def test_bodies_are_cut_to_eighty_characters(env, tmp_path):
    fake = Fake()
    try:
        body = "word " * 100   # spaced, so the long-token scrub does not apply
        run(env, tmp_path, fake, {"inbox": [{"app": "Mail", "summary": "S", "body": body}], "agenda": []})
        sent = json.dumps(fake.requests[0]["body"])
        assert body[:80].strip() in sent and body[:85] not in sent
    finally:
        fake.close()


def test_excluded_apps_and_old_items_are_left_out(env, tmp_path):
    fake = Fake()
    try:
        items = [{"app": "Chat", "summary": f"m{i}", "body": f"note{i}"} for i in range(50)]
        items.insert(0, {"app": "1Password", "summary": "vault", "body": "unlock code"})
        run(env, tmp_path, fake, {"inbox": items, "agenda": []})
        sent = json.dumps(fake.requests[0]["body"])
        assert "vault" not in sent
        assert "note29" in sent and "note30" not in sent
    finally:
        fake.close()


def test_nothing_to_summarise_makes_no_call(env, tmp_path):
    fake = Fake()
    try:
        out, _ = run(env, tmp_path, fake, {"inbox": [], "agenda": []})
        assert out == {"ok": False, "reason": "empty"}
        assert fake.requests == []
    finally:
        fake.close()


def test_key_goes_only_in_the_auth_header(env, tmp_path):
    fake = Fake()
    try:
        _, r = run(env, tmp_path, fake, {"inbox": INBOX, "agenda": []})
        assert fake.requests[0]["auth"] == f"Bearer {SENTINEL}"
        assert SENTINEL not in r.stdout and SENTINEL not in r.stderr
        assert SENTINEL not in spend_file(tmp_path).read_text()
    finally:
        fake.close()


def test_key_unavailable_makes_no_call(tmp_path):
    bindir = tmp_path / "bin"
    bindir.mkdir()
    (bindir / "omaseal").write_text("#!/bin/sh\nexit 1\n")
    (bindir / "omaseal").chmod(0o755)
    env = dict(os.environ, PATH=f"{bindir}:{os.environ['PATH']}")
    fake = Fake()
    try:
        out, _ = run(env, tmp_path, fake, {"inbox": INBOX, "agenda": []})
        assert out == {"ok": False, "reason": "key"}
        assert fake.requests == []
    finally:
        fake.close()


def test_provider_error_records_no_spend(env, tmp_path):
    fake = Fake(fail=True)
    try:
        out, _ = run(env, tmp_path, fake, {"inbox": INBOX, "agenda": []})
        assert out == {"ok": False, "reason": "failed"}
        assert not spend_file(tmp_path).exists() or json.loads(spend_file(tmp_path).read_text())["spent"] == 0
    finally:
        fake.close()


def test_request_bounds_output_tokens(env, tmp_path):
    fake = Fake()
    try:
        run(env, tmp_path, fake, {"inbox": INBOX, "agenda": []})
        assert fake.requests[0]["body"]["max_tokens"] == 300
        assert fake.requests[0]["body"]["usage"] == {"include": True}
    finally:
        fake.close()


def js(expr):
    if NODE is None:
        pytest.skip("node not installed")
    prog = f"const D = require({json.dumps(str(PLUGIN / 'Digest.js'))}); console.log(JSON.stringify({expr}))"
    return json.loads(subprocess.run([NODE, "-e", prog], capture_output=True, text=True, check=True, timeout=20).stdout)


def test_schedule_below_one_hour_is_rejected():
    assert js('D.scheduleHours("every_hours", 0.5)') is None
    assert js('D.scheduleHours("every_hours", 0)') is None
    assert js('D.scheduleHours("every_hours", 3)') == 3
    assert js('D.scheduleHours("manual", 3)') is None


def test_due_only_after_the_schedule_interval():
    hour = 3600000
    assert js(f"D.due(0, 'every_hours', 2, {2 * hour})") is True
    assert js(f"D.due({hour}, 'every_hours', 2, {2 * hour})") is False
    assert js(f"D.due(0, 'manual', 2, {9 * hour})") is False


def test_states_from_helper_replies():
    assert js("D.state(null, false)") == "never"
    assert js("D.state(null, true)") == "generating"
    assert js('D.state({ok: false, reason: "cap"}, false)') == "cap"
    assert js('D.state({ok: false, reason: "key"}, false)') == "key"
    assert js('D.state({ok: false, reason: "empty"}, false)') == "empty"
    assert js('D.state({ok: false, reason: "failed"}, false)') == "failed"
    assert js('D.state({ok: true, text: "x"}, false)') == "ready"


def test_config_defaults_when_unset():
    cfg = js('D.config(JSON.stringify({plugins: [{id: "io.github.duketopceo.island"}]}), "io.github.duketopceo.island")')
    assert cfg == {"cap": 0.05, "model": "google/gemini-2.5-flash-lite", "account": "island",
                   "schedule": "manual", "everyHours": 6, "excludeApps": []}


def test_config_reads_and_validates_the_digest_object():
    entry = {"id": "i", "digest": {"cap": 5, "model": "x/y", "account": "bad name!", "schedule": "every_hours",
                                   "everyHours": 0.2, "excludeApps": ["1Password", 3]}}
    cfg = js(f'D.config({json.dumps(json.dumps({"plugins": [entry]}))}, "i")')
    assert cfg["cap"] == 1          # capped at $1/day
    assert cfg["model"] == "x/y"
    assert cfg["account"] == "island"   # an account name outside [A-Za-z0-9._-] falls back
    assert cfg["everyHours"] == 1       # the 1 hour floor
    assert cfg["excludeApps"] == ["1Password"]


def test_digests_default_off():
    assert "digests: false" in (PLUGIN / "Settings.js").read_text()


def test_service_sends_the_payload_over_stdin_and_never_touches_the_key():
    src = (PLUGIN / "Island.qml").read_text()
    block = src.split("id: digestProc", 1)[1].split("onExited", 1)[0]
    assert 'command: ["/usr/bin/python3", root.helperDir + "/island-digest", "run"]' in block
    assert "digestProc.write(digestProc.payload)" in block
    import re as _re
    code = "\n".join(_re.sub(r"//.*", "", line) for line in src.splitlines())
    assert "omaseal" not in code


def test_digest_page_is_listed_only_while_digests_are_on():
    src = (PLUGIN / "Island.qml").read_text()
    assert "digest: root.digestsOn" in src
    assert "digest: root.digestUnread" in src



def test_negative_router_price_is_refused(env, tmp_path):
    # OpenRouter lists router models (openrouter/auto) at price -1; that must not open the gate.
    fake = Fake(price=(-1, -1))
    try:
        out, _ = run(env, tmp_path, fake, {"inbox": INBOX, "agenda": []})
        assert out == {"ok": False, "reason": "cap"}
        assert fake.requests == []
    finally:
        fake.close()


def test_billed_reply_that_cannot_be_read_keeps_the_reservation(env, tmp_path):
    fake = Fake(garbled=True)
    try:
        out, _ = run(env, tmp_path, fake, {"inbox": INBOX, "agenda": []})
        assert out == {"ok": False, "reason": "failed"}
        assert json.loads(spend_file(tmp_path).read_text())["spent"] > 0
    finally:
        fake.close()


def test_unwritable_spend_state_fails_closed(env, tmp_path):
    fake = Fake()
    try:
        (tmp_path / "state").mkdir()
        (tmp_path / "state/omarchy").write_text("not a directory")
        out, _ = run(env, tmp_path, fake, {"inbox": INBOX, "agenda": []})
        assert out == {"ok": False, "reason": "failed"}
        assert fake.requests == []
    finally:
        fake.close()


@pytest.mark.parametrize("token", [
    fake("ey", "JhbGciOiJIUzI1NiJ9", ".", "eyJzdWIiOiIxMjM0In0", ".", "c2lnbmF0dXJlLXZhbHVl"),
    fake("gl", "pat-", "AbCdEfGhIjKlMnOpQrSt"),
    fake("github", "_pat_", "11ABCDEFG0123456789_abcdefghijklmnop"),
    fake("gh", "s_", "AbCdEfGhIjKlMnOpQrStUvWx0123"),
    "0123456789abcdef0123456789abcdef0123456789abcdef",
])
def test_more_token_shapes_are_scrubbed(env, tmp_path, token):
    fake = Fake()
    try:
        run(env, tmp_path, fake, {"inbox": [{"app": "Mail", "summary": "Ops", "body": "use " + token}], "agenda": []})
        sent = json.dumps(fake.requests[0]["body"])
        assert token not in sent and token[:14] not in sent
    finally:
        fake.close()


def test_failed_scheduled_runs_wait_the_interval():
    src = (PLUGIN / "Island.qml").read_text()
    assert "root.digestTriedAt = Date.now()" in src
    assert "Digest.due(Math.max(root.digestAt, root.digestTriedAt)" in src


@pytest.mark.parametrize("content", [
    "{not json", "[]", '{"spent": 0.01}', '{"date": "2000-01-01"}', '{"date": "2000-01-01", "spent": "x"}',
    '{"date": "2000-01-01", "spent": NaN}', '{"date": "2000-01-01", "spent": -1}', "",
])
def test_corrupt_ledger_fails_closed_and_is_left_alone(env, tmp_path, content):
    server = Fake()
    try:
        f = spend_file(tmp_path)
        f.parent.mkdir(parents=True)
        f.write_text(content)
        out, _ = run(env, tmp_path, server, {"inbox": INBOX, "agenda": []})
        assert out == {"ok": False, "reason": "failed"}
        assert server.requests == [] and f.read_text() == content
    finally:
        server.close()


def test_unreadable_ledger_fails_closed(env, tmp_path):
    server = Fake()
    try:
        spend_file(tmp_path).mkdir(parents=True)  # reading it raises, but not "missing"
        out, _ = run(env, tmp_path, server, {"inbox": INBOX, "agenda": []})
        assert out == {"ok": False, "reason": "failed"}
        assert server.requests == []
    finally:
        server.close()


def load_helper():
    loader = SourceFileLoader("island_digest", str(HELPER))
    module = importlib.util.module_from_spec(importlib.util.spec_from_loader(loader.name, loader))
    loader.exec_module(module)
    return module


def test_a_call_crossing_midnight_settles_on_its_own_date(env, tmp_path, monkeypatch, capsys):
    server = Fake(cost=0.01)
    try:
        module = load_helper()
        days = iter(["2000-01-01"])
        monkeypatch.setattr(module, "today", lambda: next(days, "2000-01-02"))
        monkeypatch.setenv("PATH", env["PATH"])
        f = spend_file(tmp_path)
        f.parent.mkdir(parents=True)
        f.write_text(json.dumps({"date": "2000-01-01", "spent": 0.02}))
        payload = {"inbox": INBOX, "settings": {"cap": 0.05, "model": "cheap/model"}}
        monkeypatch.setattr("sys.stdin", io.TextIOWrapper(io.BytesIO(json.dumps(payload).encode())))
        module.main(["island-digest", "run", "--root", str(tmp_path / "state"), "--endpoint", server.base])
        assert json.loads(capsys.readouterr().out)["ok"] is True
        assert json.loads(f.read_text()) == {"date": "2000-01-01", "spent": pytest.approx(0.03)}
    finally:
        server.close()


LONG_TOKEN = fake("Ab" * 13, "Cd" * 13)


@pytest.mark.parametrize("payload", [
    {"inbox": [{"app": "Mail", "summary": "S", "body": " " * 41 + LONG_TOKEN}]},
    {"inbox": [{"app": "Mail", "summary": "t " * 20 + LONG_TOKEN, "body": "b"}]},
    {"agenda": [{"title": "t " * 20 + LONG_TOKEN, "time": "12:00"}]},
])
def test_secrets_are_scrubbed_before_fields_are_cut(env, tmp_path, payload):
    server = Fake()
    try:
        run(env, tmp_path, server, payload)
        assert LONG_TOKEN[:12] not in json.dumps(server.requests[0]["body"])
    finally:
        server.close()


@pytest.mark.parametrize("code", [301, 302, 303, 307, 308])
def test_authenticated_post_follows_no_redirect(env, tmp_path, code):
    target = Fake()
    server = Fake(redirect=(code, target.base + "/chat/completions"))
    try:
        out, _ = run(env, tmp_path, server, {"inbox": INBOX, "agenda": []})
        assert out == {"ok": False, "reason": "failed"}
        assert server.requests[0]["auth"] == f"Bearer {SENTINEL}"
        assert target.requests == [] and target.gets == []
        assert json.loads(spend_file(tmp_path).read_text())["spent"] > 0  # reservation kept
    finally:
        server.close()
        target.close()


@pytest.mark.parametrize("pricing", [
    {"request": "0.10"},
    {"request": "free"},
    {"request": "-1"},
    {"web_search": None},
    {"a_new_charge": "0.001"},
    {"overrides": [{"min_prompt_tokens": 1, "request": "0.10"}]},
    {"overrides": "unknown"},
])
def test_charges_that_pass_the_cap_or_cannot_be_bounded_are_refused(env, tmp_path, pricing):
    server = Fake(price=(0, 0), pricing=pricing)
    try:
        out, _ = run(env, tmp_path, server, {"inbox": INBOX, "agenda": []})
        assert out == {"ok": False, "reason": "cap"}
        assert server.requests == []
    finally:
        server.close()


def test_per_request_charge_is_reserved(env, tmp_path):
    server = Fake(price=(0, 0), pricing={"request": "0.01"}, garbled=True)
    try:
        run(env, tmp_path, server, {"inbox": INBOX, "agenda": []})
        assert json.loads(spend_file(tmp_path).read_text())["spent"] == pytest.approx(0.01)
    finally:
        server.close()


def test_input_reservation_counts_utf8_bytes(env, tmp_path):
    server = Fake(price=(0.000001, 0), garbled=True)
    try:
        run(env, tmp_path, server, {"inbox": [{"app": "Mail", "summary": "S", "body": "\u6f22" * 80}]})
        assert json.loads(spend_file(tmp_path).read_text())["spent"] >= (80 * 3 + 64) * 0.000001
    finally:
        server.close()


def test_two_runs_at_once_cannot_both_pass_the_cap(env, tmp_path):
    # Each call may cost $0.03 of a $0.05 cap; the reply is slow so the runs overlap.
    server = Fake(cost=0.03, price=(0, 0.0001), on_post=lambda: time.sleep(1))
    try:
        results = []
        threads = [threading.Thread(target=lambda: results.append(
            run(env, tmp_path, server, {"inbox": INBOX, "agenda": []})[0])) for _ in range(2)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()
        assert sorted(r["ok"] for r in results) == [False, True]
        assert len(server.requests) == 1
        assert json.loads(spend_file(tmp_path).read_text())["spent"] == pytest.approx(0.03)
    finally:
        server.close()


@pytest.mark.skipif(os.geteuid() == 0, reason="root ignores directory permissions")
def test_unsaved_settlement_keeps_the_reservation_and_reports_failure(env, tmp_path):
    state = spend_file(tmp_path).parent
    server = Fake(cost=None, on_post=lambda: state.chmod(0o500))
    try:
        out, _ = run(env, tmp_path, server, {"inbox": INBOX, "agenda": []})
        assert out == {"ok": False, "reason": "failed"}
        assert 0 < json.loads(spend_file(tmp_path).read_text())["spent"] < 0.05
    finally:
        state.chmod(0o700)
        server.close()
