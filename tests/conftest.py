import socket
from datetime import UTC, datetime, timedelta

import pytest

from socialdebrief.platforms.linkedin import demo


@pytest.fixture(autouse=True)
def private_home(tmp_path_factory, monkeypatch):
    """Every test uses a throwaway folder, never the developer's own data."""
    home = tmp_path_factory.mktemp("home") / "socialdebrief"
    monkeypatch.setenv("SOCIALDEBRIEF_HOME", str(home))
    return home


@pytest.fixture(autouse=True)
def no_network(monkeypatch, request):
    """X1 and M6: any attempt to use the network fails the test.

    Tests of the page may listen on this computer, and on nothing else.
    """
    local = request.node.get_closest_marker("local_page") is not None

    def refuse(*args, **kwargs):
        raise AssertionError("SocialDebrief tried to use the network")

    def only_here(real):
        return lambda self, address, *rest: (
            real(self, address, *rest) if local and address[0] == "127.0.0.1" else refuse())
    for name in ("connect", "connect_ex", "bind"):
        monkeypatch.setattr(socket.socket, name, only_here(getattr(socket.socket, name)))
    monkeypatch.setattr(socket.socket, "sendto", refuse)
    find = socket.getaddrinfo
    monkeypatch.setattr(socket, "getaddrinfo",
                        lambda host, *a, **k: find(host, *a, **k) if local and host == "127.0.0.1" else refuse())
    for name in ("gethostbyaddr", "gethostbyname", "getfqdn"):
        monkeypatch.setattr(socket, name, refuse)


BASE = datetime(2026, 5, 20, 9, 30, tzinfo=UTC)


class Made:
    """Made-up posts, written out as LinkedIn's files."""

    def __init__(self, count=12, base=BASE):
        self.moments = [base - timedelta(days=3 * i) for i in range(count)]

    def activity(self, i, ms=-170):
        return f"urn:li:activity:{demo.make_id(self.moments[i] + timedelta(milliseconds=ms), i)}"

    def share(self, i, ms=0, kind="share"):
        return f"urn:li:{kind}:{demo.make_id(self.moments[i] + timedelta(milliseconds=ms), i + 1)}"

    def metric_rows(self, impressions=None, only=None, header=None):
        rows = [header or demo.PERFORMANCE_HEADER]
        for i in only if only is not None else range(len(self.moments)):
            day = self.moments[i]
            seen = impressions[i] if impressions else 1000 + 100 * i
            rows.append([f"https://www.linkedin.com/feed/update/{self.activity(i)}",
                         f"{day.month}/{day.day}/{day.year}", "Image", seen, 500, 1, 20, 4, 2, 3, 1])
        return rows

    def metrics(self, **options):
        return demo.workbook({"POST PERFORMANCE": self.metric_rows(**options)})

    def archive(self, only=None, text=None):
        return demo.archive_csv([
            (self.moments[i], self.share(i), text(i) if text else f"Post number {i}.\n\nA second line.")
            for i in (only if only is not None else range(len(self.moments)))])


@pytest.fixture
def made():
    return Made


@pytest.fixture
def run(capsys):
    """Run the command and return its exit code and parsed JSON."""
    import json

    from socialdebrief.cli import main

    def go(*args):
        code = main([*map(str, args), "--json"])
        return code, json.loads(capsys.readouterr().out)
    return go


@pytest.fixture
def library():
    from socialdebrief.core import store
    return lambda account="default": store.read("linkedin", account)
