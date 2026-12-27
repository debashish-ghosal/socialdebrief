"""Made-up LinkedIn exports, for the demo and the tests. No real person's data is used."""

from __future__ import annotations

import csv
import io
import random
import zipfile
from datetime import UTC, datetime, timedelta
from xml.sax.saxutils import escape

DEMO_EXPORTED = datetime(2026, 6, 30, tzinfo=UTC)
PERFORMANCE_HEADER = [
    "Post URL", "Post Publish Date", "Post type", "Impressions", "Members reached", "Followers gained",
    "Reactions", "Comments", "Reposts", "Saves", "Sends"]
_OPENINGS = [
    "The outage started with a one line change", "We cut our build time in half",
    "I was wrong about code review", "Three questions I ask before every launch",
    "Nobody read our runbook", "A small habit that saved our on-call week",
    "What our interns taught us about docs", "The meeting that should have been a test",
    "I deleted 4,000 lines and nothing broke", "Our best engineer writes the least code",
    "The bug was in the comment", "Why I stopped estimating in hours",
    "We said no to our biggest customer", "The alert everyone had learned to ignore",
    "My first month as a manager went badly", "How we onboard someone in three days",
    "The feature nobody asked for became our best one", "I asked ten teams how they deploy",
    "Our postmortems got better when we removed names", "What I got wrong about microservices",
    "The five minute test that would have caught it", "We stopped doing standups for a month",
    "A junior developer taught me this", "The migration that took three years",
]
_ENDINGS = ["Here is what we changed.", "What would you have done?", "The fix took ten minutes.",
            "I'd do it again.", "Has this happened to you?"]


def make_id(moment: datetime, extra: int = 0) -> int:
    return (int(moment.timestamp() * 1000) << 22) | extra


def workbook(sheets: dict[str, list[list]], created: str | None = None) -> bytes:
    """A small Excel file. Text goes in as text and numbers as numbers."""
    def column(index: int) -> str:
        name = ""
        index += 1
        while index:
            index, rest = divmod(index - 1, 26)
            name = chr(65 + rest) + name
        return name

    def as_xml(row: int, at: int, value) -> str:
        if value is None:
            return ""
        place = f'r="{column(at)}{row}"'
        if isinstance(value, (int, float)):
            return f"<c {place}><v>{value}</v></c>"
        return f'<c {place} t="inlineStr"><is><t xml:space="preserve">{escape(value)}</t></is></c>'

    main = 'xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"'
    office = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as archive:
        def add(name: str, body: str) -> None:
            info = zipfile.ZipInfo(name, (2026, 1, 1, 0, 0, 0))  # fixed, so files are repeatable
            archive.writestr(info, '<?xml version="1.0" encoding="UTF-8"?>' + body)

        add("xl/workbook.xml", f'<workbook {main} xmlns:r="{office}"><sheets>' + "".join(
            f'<sheet name="{escape(n)}" sheetId="{i}" r:id="rId{i}"/>' for i, n in enumerate(sheets, 1))
            + "</sheets></workbook>")
        add("xl/_rels/workbook.xml.rels",
            '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">' + "".join(
                f'<Relationship Id="rId{i}" Type="{office}/worksheet" Target="worksheets/sheet{i}.xml"/>'
                for i in range(1, len(sheets) + 1)) + "</Relationships>")
        for i, rows in enumerate(sheets.values(), 1):
            add(f"xl/worksheets/sheet{i}.xml", f"<worksheet {main}><sheetData>" + "".join(
                f'<row r="{r}">' + "".join(as_xml(r, c, v) for c, v in enumerate(row)) + "</row>"
                for r, row in enumerate(rows, 1)) + "</sheetData></worksheet>")
        if created:
            add("docProps/core.xml", '<p:coreProperties xmlns:p="http://schemas.openxmlformats.org/'
                'package/2006/metadata/core-properties" xmlns:t="http://purl.org/dc/terms/">'
                f"<t:created>{created}</t:created></p:coreProperties>")
    return out.getvalue()


def archive_csv(rows: list[tuple[datetime, str, str]]) -> bytes:
    """Shares.csv, including the extra quote marks LinkedIn puts around each paragraph."""
    out = io.StringIO(newline="")
    writer = csv.writer(out, lineterminator="\n")
    writer.writerow(["Date", "ShareLink", "ShareCommentary", "SharedUrl", "MediaUrl", "Visibility"])
    for moment, urn, text in rows:
        wrapped = text.replace('"', '""').replace("\n", '"\n"') if "\n" in text else text
        link = f"https://www.linkedin.com/feed/update/{urn.replace(':', '%3A')}"
        writer.writerow([moment.strftime("%Y-%m-%d %H:%M:%S"), link, wrapped, "", "", "MEMBER_NETWORK"])
    return out.getvalue().encode()


def files(posts: int = 72, seed: int = 7) -> dict[str, bytes]:
    pick = random.Random(seed)
    metrics, texts = [PERFORMANCE_HEADER], []
    for number in range(posts):
        moment = DEMO_EXPORTED - timedelta(days=3 + number * 4, hours=pick.randint(1, 12),
                                           seconds=pick.randint(0, 3000))
        story = pick.random() < 0.3
        ending = pick.choice(_ENDINGS)
        text = f"{_OPENINGS[pick.randrange(8) + 8 * (number % 3)]}.\n\nDemo post {posts - number}.\n\n{ending}"
        impressions = round(900 * pick.lognormvariate(0, 0.8) * (1.8 if story else 1))
        # A pattern to find: made-up posts that end with a question get more reactions.
        asks = 1.9 if ending.endswith("?") else 1
        reactions = round(impressions * 0.02 * asks * pick.lognormvariate(0, 0.5))
        activity = make_id(moment - timedelta(milliseconds=170), number)
        metrics.append([
            f"https://www.linkedin.com/feed/update/urn:li:activity:{activity}",
            f"{moment.month}/{moment.day}/{moment.year}", pick.choice(["Text", "Image", "Document", "Video"]),
            impressions, round(impressions * 0.6), pick.randint(0, 4), reactions, round(reactions * 0.2),
            round(reactions * 0.05), round(reactions * 0.1), round(reactions * 0.04)])
        texts.append((moment, f"urn:li:share:{make_id(moment, number)}", text))
    return {"demo-post-performance.xlsx": workbook({"POST PERFORMANCE": metrics}),
            "Shares.csv": archive_csv(texts)}
