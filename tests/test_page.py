"""PRD sections 8.6 and 13."""

import http.client
import json
import re
import threading
from pathlib import Path
from urllib.parse import urlsplit

import pytest
from helpers import history, linked

from signalpost import server
from signalpost.core import analysis, page, playbook, store
from signalpost.platforms import PLATFORMS

LINKEDIN = PLATFORMS["linkedin"]
WEB = Path(server.__file__).parent / "web"
pytestmark = pytest.mark.local_page
EVIL = "<script>alert(1)</script><img src=x onerror=alert(1)>"


@pytest.fixture
def site():
    library = history(40, text=linked)
    running = server.PageServer("/linkedin/default", page.VIEWS, lambda: b"same", lambda _: page.build(library, LINKEDIN))
    thread = threading.Thread(target=running.serve_forever, kwargs={"poll_interval": 0.01}, daemon=True)
    thread.start()

    def get(path, cookie=None, host=None, method="GET"):
        connection = http.client.HTTPConnection("127.0.0.1", running.port, timeout=5)
        headers = {"Host": host or f"127.0.0.1:{running.port}"} | ({"Cookie": cookie} if cookie else {})
        connection.request(method, path, headers=headers)
        response = connection.getresponse()
        body = response.read()
        connection.close()
        return response, body
    get.server = running
    yield get
    running.shutdown()
    running.server_close()


def sign_in(site, view="overview", query=None):
    parts = urlsplit(site.server.address(view, query or {}))
    response, _ = site(f"{parts.path}?{parts.query}")
    return response, response.getheader("Set-Cookie").split(";")[0]


def test_x2_only_this_computer(site):
    assert site.server.server_address[0] == "127.0.0.1"
    _, cookie = sign_in(site)
    for host in ("evil.example", f"evil.example:{site.server.port}", "127.0.0.1", ""):
        assert site("/linkedin/default/data.json", cookie, host or " ")[0].status == 403


def test_x2_the_token_works_once(site):
    address = urlsplit(site.server.address("overview", {}))
    path = f"{address.path}?{address.query}"
    first, _ = site(path)
    assert first.status == 303 and "token" not in first.getheader("Location")
    assert "HttpOnly" in first.getheader("Set-Cookie")
    assert site(path)[0].status == 403
    for path in ("/", "/linkedin/default/data.json", "/linkedin/default/posts", "/assets/app.js"):
        assert site(path)[0].status == 403
        assert site(path, f"signalpost_{site.server.port}=wrong")[0].status == 403


def test_a_token_never_redirects_elsewhere(site):
    response, _ = site(f"//evil.example/?token={site.server.token}")
    assert response.getheader("Location") == "/linkedin/default/overview"


def test_x2_only_reading_is_possible(site):
    _, cookie = sign_in(site)
    for method in ("POST", "PUT", "DELETE"):
        assert site("/linkedin/default/data.json", cookie, method=method)[0].status == 501


def test_x3_headers_and_no_inline_code(site):
    _, cookie = sign_in(site)
    response, _ = site("/linkedin/default/overview", cookie)
    policy = response.getheader("Content-Security-Policy")
    assert "default-src 'none'" in policy and "unsafe" not in policy and "http" not in policy
    assert response.getheader("X-Content-Type-Options") == "nosniff" and response.getheader("Cache-Control") == "no-store"
    script = (WEB / "app.js").read_text(encoding="utf-8")
    assert not re.search(r"innerHTML|outerHTML|insertAdjacentHTML|document\.write|\beval\(|new Function", script)
    assert not re.search(r"<script(?! src)|<style| on\w+=| style=", (WEB / "index.html").read_text(encoding="utf-8"))


def test_x3_post_text_is_sent_as_data(site):
    library = history(20, text=lambda i: EVIL)
    assert page.build(library, LINKEDIN)["posts"][0]["text"] == EVIL
    _, cookie = sign_in(site)
    assert site("/linkedin/default/data.json", cookie)[0].getheader("Content-Type").startswith("application/json")


def test_p3_nothing_comes_from_the_internet():
    for file in WEB.iterdir():
        text = file.read_text(encoding="utf-8").replace("http://www.w3.org/2000/svg", "")
        assert not re.search(r"(src|href)=\"(https?:)?//|url\(|@import|https?://(?!\")", text), file.name


def test_p5_links_open_the_right_view(site):
    response, cookie = sign_in(site, "posts", {"posts": "12,40"})
    assert response.getheader("Location") == "/linkedin/default/posts?posts=12%2C40"
    assert site("/linkedin/default/posts?posts=12%2C40", cookie)[0].status == 200
    assert site("/linkedin/default/nowhere", cookie)[0].status == 404
    assert site("/assets/../server.py", cookie)[0].status == 404


def test_the_page_and_the_ai_get_the_same_numbers(run):
    library = history(90, text=linked, boost=lambda i: 2.5 if i % 3 == 0 else 1)
    store.write(library)
    shown = json.loads(json.dumps(page.build(library, LINKEDIN)))
    told = run("findings")[1]["report"]
    for a, b in zip(shown["report"]["patterns"], told["patterns"], strict=True):
        assert (a["key"], a["label"], a["effect"], a["low"], a["high"]) == (b["key"], b["label"], b["effect"], b["low"], b["high"])


def test_p1_missing_numbers_stay_missing():
    library = history(20)
    del library["posts"]["linkedin:post:000003"]["snapshots"][0]["metrics"]["impressions"]
    post = page.build(library, LINKEDIN)["posts"][2]
    assert post["impressions"] is None and post["value"] is None and post["measured"]


def test_p6_demo_data_is_marked(run, library):
    run("demo")
    shown = page.build(library("demo"), LINKEDIN)
    assert shown["demo"] and all(p["link"] is None for p in shown["posts"])
    assert not page.build(history(20), LINKEDIN)["demo"]


def test_p8_the_page_matches_the_file():
    library = history(90, text=linked, boost=lambda i: 2.5 if i % 3 == 0 else 1)
    store.write(library)
    report = analysis.report(library, LINKEDIN)
    for suggestion in playbook.suggestions(library, report, "2026-01-01"):
        playbook.accept(library, suggestion)
    text = playbook.path(library).read_text(encoding="utf-8")
    for entry in page.build(library, LINKEDIN)["playbook"]:
        assert f"## {entry['title']}" in text
        assert all(f"- **{k}:** {v}\n" in text for k, v in entry["lines"].items())


def test_the_server_stops_when_unused(site):
    idle = server.PageServer("/x/y", page.VIEWS, lambda: b"", lambda _: {})
    idle.last_used -= 100
    idle.run(idle=50)
    idle.server_close()


def dashboard(library):
    return page.build(library, LINKEDIN)


def test_every_tile_leads_to_its_evidence():
    shown = dashboard(history(90, text=linked, boost=lambda i: 2.5 if i % 3 == 0 else 1,
                              kind=lambda i: ("text", "image", "video")[i % 3]))
    tiles = {t["key"]: t for t in shown["tiles"]}
    assert {"impressions", "working", "best", "discussed", "formats", "playbook"} <= set(tiles)
    assert all(t["view"] in page.VIEWS and t["value"] and t["note"] for t in tiles.values())
    top = next(p for p in shown["report"]["patterns"] if p["key"] == tiles["working"]["query"]["pattern"])
    assert tiles["working"]["value"] == top["effect_text"] and top["effect_text"] in top["sentence"]
    best = f"linkedin:post:{int(tiles['best']['query']['posts']):06d}"
    assert best == shown["rankings"]["best"][0]["id"]
    assert tiles["impressions"]["value"] == f"{sum(p['impressions'] for p in shown['posts']):,}"


def test_tiles_cope_with_very_little_data():
    library = history(2)
    for post in library["posts"].values():
        post["text"], post["snapshots"][0]["metrics"] = None, {"impressions": 10}
    tiles = {t["key"]: t for t in dashboard(library)["tiles"]}
    assert "followers" not in tiles and "discussed" not in tiles  # missing, so not shown as zero
    assert dashboard(store.empty("linkedin", "default"))["tiles"][0]["value"] == "Nothing clear yet"


def test_months_without_posts_are_listed_as_empty():
    library = history(4, every=40)
    months = dashboard(library)["months"]
    assert [m["month"] for m in months] == ["2025-01", "2025-02", "2025-03", "2025-04", "2025-05"]
    empty = months[3]
    assert empty["posts"] == 0 and empty["typical_impressions"] is None


def test_the_page_never_rounds_a_result_itself():
    script = (WEB / "app.js").read_text(encoding="utf-8")
    assert "toFixed" not in script and "toPrecision" not in script
