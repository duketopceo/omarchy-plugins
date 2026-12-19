"""Shelf.js: in-memory file shelf (URI parsing, dedupe, cap, expiry) and its Alert/Activity glue (node)."""

from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path

import pytest

ISLAND = Path(__file__).resolve().parents[1] / "plugins/io.github.duketopceo.island"
pytestmark = pytest.mark.skipif(shutil.which("node") is None, reason="node not installed")

HOUR = 3600 * 1000


def js(module: str, expr: str):
    script = f"""
    const M = require({json.dumps(str(ISLAND / module))});
    process.stdout.write(JSON.stringify(({expr})));
    """
    out = subprocess.run(["node", "-e", script], capture_output=True, text=True, timeout=20, check=True).stdout
    return json.loads(out)


def shelf(expr: str):
    return js("Shelf.js", expr)


def test_percent_encoded_uri_decodes_to_a_path():
    assert shelf("M.parseUri('file:///home/u/My%20File.pdf')") == "/home/u/My File.pdf"


def test_localhost_host_form_parses():
    assert shelf("M.parseUri('file://localhost/home/u/a.txt')") == "/home/u/a.txt"


def test_other_host_form_is_rejected():
    assert shelf("M.parseUri('file://otherbox/home/u/a.txt')") == ""


@pytest.mark.parametrize("uri", ["https://example.com/a.pdf", "/home/u/a.pdf", "a.pdf", "", "file:relative/a", "file:///a%ZZb"])
def test_non_file_and_malformed_uris_are_rejected(uri):
    assert shelf(f"M.parseUri({json.dumps(uri)})") == ""


def test_add_keeps_one_item_for_the_same_file_dropped_twice():
    r = shelf("(function(){var a=M.add(M.initial(),['file:///a/x.txt'],1000);"
              "var b=M.add(a.model,['file:///a/x.txt'],2000);return M.rows(b.model,2000)})()")
    assert [row["path"] for row in r] == ["/a/x.txt"]


def test_add_reports_accepted_and_rejected_counts():
    r = shelf("M.add(M.initial(),['file:///a/x.txt','https://e.com/y','file:///a/z.txt'],1000)")
    assert (r["accepted"], r["rejected"]) == (2, 1)


def test_rows_are_newest_first_with_name_and_folder():
    r = shelf("(function(){var a=M.add(M.initial(),['file:///a/b/one.txt'],1000);"
              "var b=M.add(a.model,['file:///c/two.txt'],2000);return M.rows(b.model,2000)})()")
    assert [(x["name"], x["dir"]) for x in r] == [("two.txt", "/c"), ("one.txt", "/a/b")]


def test_root_level_file_has_root_as_its_folder():
    assert shelf("M.rows(M.add(M.initial(),['file:///top.txt'],1).model,1)[0].dir") == "/"


def test_thirty_first_item_evicts_the_oldest():
    r = shelf("(function(){var m=M.initial();for(var i=0;i<31;i++)"
              "m=M.add(m,['file:///d/f'+i],1000+i).model;return M.rows(m,2000).map(function(x){return x.name})})()")
    assert len(r) == 30
    assert "f0" not in r and r[0] == "f30" and r[-1] == "f1"


def test_item_older_than_one_hour_is_pruned_on_the_next_tick():
    r = shelf(f"(function(){{var m=M.add(M.initial(),['file:///d/old'],0).model;"
              f"m=M.add(m,['file:///d/new'],{HOUR - 1}).model;"
              f"return M.prune(m,{HOUR}).items.map(function(x){{return x.path}})}})()")
    assert r == ["/d/new"]


def test_re_dropping_a_file_restarts_its_hour():
    r = shelf(f"(function(){{var m=M.add(M.initial(),['file:///d/f'],0).model;"
              f"m=M.add(m,['file:///d/f'],{HOUR - 1}).model;return M.prune(m,{HOUR + 5}).items.length}})()")
    assert r == 1


def test_remove_drops_only_that_path():
    r = shelf("(function(){var m=M.add(M.initial(),['file:///a/x','file:///a/y'],1).model;"
              "return M.rows(M.remove(m,'/a/x'),1).map(function(x){return x.path})})()")
    assert r == ["/a/y"]


def test_next_expiry_is_the_earliest_item_and_zero_when_empty():
    assert shelf("M.nextExpiryMs(M.initial(),5)") == 0
    assert shelf(f"M.nextExpiryMs(M.add(M.add(M.initial(),['file:///a'],1000).model,['file:///b'],9000).model,2000)") == HOUR - 1000


def test_live_only_while_items_exist():
    assert shelf("M.live(M.initial())") is False
    assert shelf("M.live(M.add(M.initial(),['file:///a'],1).model)") is True


def test_shelf_activity_is_card_only_and_absent_when_empty():
    assert shelf("M.activity(M.initial())") is None
    a = shelf("M.activity(M.add(M.initial(),['file:///a','file:///b'],1).model)")
    assert a["id"] == "shelf" and a["cardOnly"] is True and a["active"] is True
    assert a["text"] == "2 on shelf"


def test_shelf_activity_never_takes_a_pill_slot():
    r = js("Activity.js", "(function(){var s=require(%s);"
           "var shelf=s.activity(s.add(s.initial(),['file:///a'],1).model);"
           "var t={id:'timer',active:true,priority:70,text:'5:00',glyph:'x',card:'5:00'};"
           "return {only:M.layout([shelf],[],false,0),open:M.layout([shelf],[],true,0),"
           "both:M.layout([t,shelf],[],false,0)}})()" % json.dumps(str(ISLAND / "Shelf.js")))
    assert r["only"]["top"] is None and r["only"]["second"] is None
    assert r["open"]["top"] is None and [x["id"] for x in r["open"]["rows"]] == ["shelf"]
    assert r["both"]["top"]["id"] == "timer" and r["both"]["second"] is None


def test_successful_drop_alert_says_added_to_shelf():
    a = js("Alert.js", "M.shelfAdded()")
    assert a["kind"] == "shelf" and a["title"] == "Added to shelf"


def test_drop_without_file_uris_alert_says_files_only():
    a = js("Alert.js", "M.filesOnly()")
    assert a["kind"] == "shelf" and a["title"] == "Files only"
