"""Build the Midterm report PDF from report/midterm/report.html.

Usage:
    py report/midterm/build_report.py

Needs Pillow, PyMuPDF (fitz) and Google Chrome or Microsoft Edge.
Screenshots are cropped to their console content into report/midterm/_shots/
(ignored by Git) so the PDF figures are readable; the original screenshots
stay in docs/midterm/screenshots/.
"""
from __future__ import annotations

import html
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import pymupdf as fitz
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
REPORT_DIR = ROOT / "report" / "midterm"
HTML_PATH = REPORT_DIR / "report.html"
SHOTS_SRC = ROOT / "docs" / "midterm" / "screenshots"
SHOTS_DIR = REPORT_DIR / "_shots"
WHOLE_SHOTS = {
    "04_q02_browse_events_a.png",
    "05_q03_my_orders_a.png",
    "13_q11_sync_event_title.png",
    "14_app_browse_events.png",
}
OUT_PDF = ROOT / "docs" / "midterm" / "Midterm_Balakhazy_SE-2532.pdf"
TMP_PDF = REPORT_DIR / "_build_tmp.pdf"
QUERY_DIR = ROOT / "queries" / "midterm"

BROWSERS = [
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
]


def find_browser() -> str:
    for path in BROWSERS:
        if Path(path).exists():
            return path
    found = shutil.which("google-chrome") or shutil.which("chrome") or shutil.which("msedge")
    if found:
        return found
    raise SystemExit("Chrome or Edge was not found. Install one or update BROWSERS.")


def crop_screenshots() -> None:
    SHOTS_DIR.mkdir(parents=True, exist_ok=True)
    for source in sorted(SHOTS_SRC.glob("*.png")):
        image = Image.open(source).convert("RGB")
        if source.name in WHOLE_SHOTS:
            image.save(SHOTS_DIR / source.name)
            continue
        width, height = image.size
        pixels = image.load()
        max_x = -1
        max_y = -1
        for y in range(31, height):
            for x in range(0, 1880):
                r, g, b = pixels[x, y]
                if r > 35 or g > 35 or b > 35:
                    if x > max_x:
                        max_x = x
                    if y > max_y:
                        max_y = y
        x2 = min(width, max_x + 20)
        y2 = min(height, max_y + 12)
        image.crop((0, 31, x2, y2)).save(SHOTS_DIR / source.name)


def code_block(name: str, extra_class: str = "", columns: int = 2) -> str:
    lines = (QUERY_DIR / name).read_text(encoding="utf-8").splitlines()
    size = (len(lines) + columns - 1) // columns
    chunks = [lines[i * size:(i + 1) * size] for i in range(columns)]
    parts = "".join(f"<pre>{html.escape(chr(10).join(chunk))}</pre>" for chunk in chunks if chunk)
    cls = "codegrid" + (" cols3" if columns == 3 else "") + (f" {extra_class}" if extra_class else "")
    return f'<div class="{cls}">{parts}</div>'


def shot(name: str, width_mm: float | None = None, height_mm: float | None = None, cls: str = "shot") -> str:
    style = []
    if width_mm is not None:
        style.append(f"width:{width_mm}mm")
    if height_mm is not None:
        style.append(f"height:{height_mm}mm")
    return (
        f'<div class="shot-wrap"><img class="{cls}" src="_shots/{name}" '
        f'style="{"; ".join(style)}" alt="Terminal screenshot: {name}"></div>'
    )


def qhead(qid: str, op: str, kind: str, title: str, question: str) -> str:
    badge_cls = "read" if kind == "read" else "write"
    return (
        f'<div class="qhead"><span class="qbadge {badge_cls}">{qid}</span>'
        f'<div class="qhead-text"><div class="qtitle"><span class="qop">{op}</span> · {title}'
        f'<span class="qkind {badge_cls}">{kind}</span></div>'
        f'<div class="qquestion">{question}</div></div></div>'
    )


CSS = r"""
  @page { size: A4; margin: 0; }
  * { box-sizing: border-box; }
  html, body { margin: 0; padding: 0; background: #ffffff; }
  body {
    font-family: Calibri, "Segoe UI", Arial, sans-serif;
    font-size: 9.55pt;
    line-height: 1.29;
    color: #2F3437;
    -webkit-print-color-adjust: exact;
    print-color-adjust: exact;
  }
  .page {
    width: 210mm;
    height: 297mm;
    padding: 7mm 14mm 10mm 14mm;
    position: relative;
    overflow: hidden;
    page-break-after: always;
    background: #ffffff;
  }
  .page:last-child { page-break-after: auto; }
  h1 {
    font-size: 14.8pt;
    line-height: 1.15;
    color: #2E7D5B;
    margin: 0 0 5pt 0;
    padding-bottom: 2.6pt;
    border-bottom: 1.05pt solid #C3C8CC;
    letter-spacing: -0.05pt;
  }
  h2 {
    font-size: 10.7pt;
    line-height: 1.2;
    color: #2F3437;
    margin: 7pt 0 2.5pt 0;
  }
  h3 {
    font-size: 9.8pt;
    line-height: 1.2;
    color: #2F3437;
    margin: 5pt 0 2pt 0;
  }
  p { margin: 0 0 4pt 0; text-align: left; }
  b, strong { color: #2F3437; }
  .mono, code {
    font-family: Consolas, "Courier New", monospace;
    font-size: 0.92em;
  }
  .small { font-size: 8.5pt; line-height: 1.25; }
  .green { color: #2E7D5B; }
  .terra { color: #B86442; }
  .nowrap { white-space: nowrap; }
  .lead { font-size: 9.8pt; line-height: 1.31; }

  .tbl {
    border: 0.65pt solid #C3C8CC;
    border-radius: 5pt;
    overflow: hidden;
    margin: 2pt 0 3.5pt 0;
    background: #FFFFFF;
  }
  table {
    width: 100%;
    border-collapse: separate;
    border-spacing: 0;
    margin: 0;
    font-size: 8.05pt;
    line-height: 1.22;
  }
  thead tr { background: #2F3437; }
  th {
    background: transparent;
    color: #FFFFFF;
    font-weight: bold;
    text-align: left;
    border: none;
    border-bottom: 2pt solid #2E7D5B;
    box-shadow: 1.1pt 0 0 0 #2F3437, -1.1pt 0 0 0 #2F3437;
    padding: 3.4pt 5pt;
    vertical-align: bottom;
  }
  td {
    border: none;
    border-top: 0.5pt solid #C3C8CC;
    padding: 3.1pt 5pt;
    vertical-align: top;
  }
  tbody tr:first-child td { border-top: none; }
  tbody tr:nth-child(even) { background: rgba(237, 239, 240, 0.55); }
  tr { page-break-inside: avoid; break-inside: avoid; }
  .tbl thead tr:first-child th:first-child { border-top-left-radius: 4.5pt; }
  .tbl thead tr:first-child th:last-child { border-top-right-radius: 4.5pt; }
  .tbl tbody tr:last-child td:first-child { border-bottom-left-radius: 4.5pt; }
  .tbl tbody tr:last-child td:last-child { border-bottom-right-radius: 4.5pt; }
  .tbl-note { font-size: 8pt; color: #2F3437; margin: -1pt 0 4pt 0; line-height: 1.24; }

  .figure { margin: 2pt 0 2pt 0; text-align: center; page-break-inside: avoid; }
  .figure img { display: block; width: 100%; height: auto; margin: 0 auto; }
  .figure.tight img { width: 100%; }
  .caption {
    font-size: 8pt;
    line-height: 1.23;
    color: #2F3437;
    margin-top: 2pt;
    text-align: center;
  }
  .caption b { color: #2E7D5B; }

  pre {
    font-family: Consolas, "Courier New", monospace;
    font-size: 8pt;
    line-height: 1.22;
    background: #EDEFF0;
    border-left: 2pt solid #C3C8CC;
    margin: 2pt 0 3.5pt 0;
    padding: 3.5pt 5pt;
    white-space: pre;
    overflow: hidden;
    color: #2F3437;
  }
  .callout {
    background: #EDEFF0;
    border: 0.55pt solid #C3C8CC;
    padding: 4pt 6pt;
    margin: 4pt 0;
    font-size: 8.6pt;
    line-height: 1.27;
  }
  .callout b { color: #B86442; }
  .callout.green { border-left: 2.4pt solid #2E7D5B; }
  .callout.green b { color: #2E7D5B; }
  .callout.terra { border-left: 2.4pt solid #B86442; }
  .sources {
    font-size: 7px;
    line-height: 1.22;
    color: #2F3437;
    margin-top: 5pt;
    padding-top: 2.5pt;
    border-top: 0.5pt solid #C3C8CC;
  }

  /* Framing reasons */
  .reason { margin: 0 0 3.4pt 0; padding-left: 6pt; border-left: 2pt solid #C3C8CC; }
  .reason b { color: #2E7D5B; }

  /* Final CRD and changes */
  .crd-wrap img { width: 158mm; }
  .changes { margin-top: 3pt; }
  .changes td:first-child { font-weight: bold; color: #2E7D5B; white-space: nowrap; }

  /* Validators */
  .val-tbl { font-size: 7.65pt; line-height: 1.2; }
  .val-tbl td { padding: 2.8pt 4.5pt; }
  .val-tbl th { padding: 3pt 4.5pt; }
  .code2 { display: grid; grid-template-columns: 1fr 1fr; gap: 3mm; margin: 2pt 0 3pt 0; }
  .code2 pre { margin: 0; font-size: 7.5pt; line-height: 1.23; padding: 3.5pt 5pt; }
  .val-note { font-size: 8.4pt; line-height: 1.25; margin: 0 0 3pt 0; }

  /* Rejected insert */
  .reject-grid { display: flex; gap: 6mm; align-items: flex-start; margin-top: 2pt; }
  .reject-left { flex: 0 0 88mm; }
  .reject-right { flex: 1 1 0; min-width: 0; }
  .reject-left .shot { width: 88mm; }
  .errbox {
    background: #EDEFF0;
    border: 0.55pt solid #C3C8CC;
    border-left: 2.6pt solid #B86442;
    padding: 5pt 7pt;
    margin: 3pt 0 5pt 0;
    font-size: 8.3pt;
    line-height: 1.27;
  }
  .errbox .line { display: block; margin-bottom: 2pt; }
  .errbox .k { font-weight: bold; color: #B86442; }

  /* Data page */
  .data-grid { display: flex; gap: 5mm; align-items: flex-start; }
  .data-left { flex: 1 1 0; min-width: 0; }
  .data-right { flex: 0 0 92mm; }
  .data-right .shot { width: 92mm; }
  .cmdbox pre { font-size: 6.55pt; line-height: 1.28; padding: 3.5pt 5pt; border-left: 2pt solid #2E7D5B; margin: 2pt 0 2pt 0; }
  .data-stats { font-size: 8.45pt; line-height: 1.27; margin: 0 0 3pt 0; }

  /* Queries */
  .qhead { display: flex; gap: 4pt; align-items: flex-start; margin: 2pt 0 2pt 0; }
  .qbadge {
    display: inline-block;
    flex: 0 0 auto;
    min-width: 25pt;
    text-align: center;
    padding: 2pt 4pt;
    border-radius: 4pt;
    color: #FFFFFF;
    font-weight: bold;
    font-size: 8.6pt;
    line-height: 1.1;
    margin-top: 1pt;
  }
  .read { background: #2E7D5B; }
  .write { background: #B86442; }
  .qhead-text { flex: 1 1 0; min-width: 0; }
  .qtitle { font-size: 9.6pt; font-weight: bold; color: #2F3437; line-height: 1.2; }
  .qop { color: #2E7D5B; }
  .qkind { font-size: 7pt; font-weight: bold; color: #FFFFFF; border-radius: 999pt; padding: 1.2pt 5pt; margin-left: 5pt; vertical-align: 1.2pt; letter-spacing: 0.3pt; text-transform: uppercase; }
  .qquestion { font-size: 8.5pt; line-height: 1.23; color: #2F3437; margin-top: 1pt; }

  .codegrid { display: grid; grid-template-columns: 1fr 1fr; gap: 2.5mm; margin: 2.5pt 0 3pt 0; }
  .codegrid pre {
    margin: 0;
    font-size: 6.2pt;
    line-height: 1.15;
    padding: 3.5pt 4pt;
    border-left: 2pt solid #C3C8CC;
    white-space: pre;
    overflow: hidden;
  }
  .codegrid.cols3 { grid-template-columns: 1fr 1fr 1fr; gap: 2mm; }
  .codegrid.cols3 pre { font-size: 6.15pt; line-height: 1.13; }
  .codegrid.q09 pre { font-size: 5.55pt; }
  .codegrid.q11 pre { font-size: 6pt; line-height: 1.1; }
  .qcompact { margin-bottom: 2pt; }
  .shot-wrap { text-align: center; margin: 2pt 0 1pt 0; }
  .shot {
    display: block;
    margin: 0 auto;
    border: 0.55pt solid #C3C8CC;
    border-radius: 3pt;
    background: #0c0c0c;
  }
  .shots-row { display: flex; gap: 2.5mm; align-items: flex-start; justify-content: center; margin: 2pt 0 1pt 0; }
  .shots-row .shot { display: block; height: auto; border: 0.55pt solid #C3C8CC; border-radius: 3pt; background: #0c0c0c; }
  .qresult { font-size: 8.1pt; line-height: 1.25; margin: 1pt 0 0 0; }
  .qresult b { color: #2E7D5B; }
  .qnote { font-size: 8.15pt; line-height: 1.25; margin: 1.5pt 0 0 0; color: #2F3437; }
  .qbreak { margin-top: 5pt; }

  /* Page 11-12 driver + Q11 + AI */
  .driver-bottom { display: flex; gap: 5mm; align-items: flex-start; margin-top: 2pt; }
  .driver-left { flex: 0 0 88mm; }
  .driver-left .shot { width: 88mm; }
  .driver-right { flex: 1 1 0; min-width: 0; }
  .driver-right .callout { margin: 0 0 2pt 0; font-size: 7.9pt; line-height: 1.18; padding: 3pt 5pt; }
  .ai { margin-top: 3pt; }
  .ai h2 { margin: 2pt 0 1.5pt 0; }

  /* Cover */
  .cover {
    width: 210mm;
    height: 297mm;
    padding: 26mm 24mm 20mm 24mm;
    background: #ffffff;
    color: #2F3437;
    page-break-after: always;
    overflow: hidden;
    display: flex;
    flex-direction: column;
  }
  .cover-kicker {
    font-size: 9.5pt;
    letter-spacing: 2pt;
    text-transform: uppercase;
    font-weight: bold;
    color: #2E7D5B;
    margin: 0 0 4mm 0;
  }
  .cover-rule { width: 26mm; height: 1.3mm; background: #2E7D5B; margin: 0 0 12mm 0; }
  .cover-title {
    font-size: 33pt;
    line-height: 1.07;
    font-weight: bold;
    color: #2F3437;
    margin: 0 0 5mm 0;
    letter-spacing: -0.6pt;
  }
  .cover-sub { font-size: 14.5pt; color: #2F3437; font-weight: bold; }
  .cover-topic {
    margin-top: 40mm;
    padding: 7mm 8mm;
    background: #EDEFF0;
    border-left: 2.2mm solid #2E7D5B;
  }
  .cover-label { font-size: 9pt; letter-spacing: 1.8pt; text-transform: uppercase; color: #2F3437; font-weight: bold; }
  .cover-topic-name { font-size: 26pt; font-weight: bold; color: #2F3437; margin-top: 1.5mm; line-height: 1.1; }
  .cover-meta {
    margin-top: 22mm;
    padding-top: 5mm;
    border-top: 0.7pt solid #C3C8CC;
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 6mm 10mm;
    font-size: 12pt;
    font-weight: bold;
  }
  .cover-meta span {
    display: block;
    font-size: 8pt;
    letter-spacing: 1.3pt;
    text-transform: uppercase;
    color: #2F3437;
    font-weight: bold;
    margin-bottom: 1mm;
  }
  .cover-foot {
    margin-top: auto;
    padding-top: 4mm;
    border-top: 0.6pt solid #C3C8CC;
    font-size: 9pt;
    color: #2F3437;
  }
"""


def build_html() -> str:
    pages: list[str] = []

    # Cover (not counted in the 12 content pages)
    pages.append(
        """
<div class="cover">
  <div class="cover-kicker">NoSQL · MongoDB</div>
  <div class="cover-rule"></div>
  <div class="cover-title">From Data Model<br>to Working<br>Database</div>
  <div class="cover-sub">Midterm Project · Report</div>

  <div class="cover-topic">
    <div class="cover-label">Topic 12</div>
    <div class="cover-topic-name">Event Ticketing</div>
  </div>

  <div class="cover-meta">
    <div><span>Student</span>Balakhazy Askar</div>
    <div><span>Group</span>SE-2532</div>
    <div><span>Team</span>Worked alone</div>
    <div><span>Course</span>Advanced Databases (NoSQL)</div>
  </div>

  <div class="cover-foot">Repository: github.com/Askar-Codes/A3-NoSql</div>
</div>
"""
    )

    # PAGE 1 — Project framing
    pages.append(
        """
<div class="page">
  <h1>1. Project framing</h1>
  <p class="lead">Event Ticketing is a small database-backed service for selling tickets to concerts, theatre and sports events in Kazakhstan. It is needed by attendees who want to find and buy tickets quickly and by organizers who need reliable stock and sales data without overselling. Attendees browse published events by city and date, open an event page, buy 1–10 tickets of one tier, see their orders and show a ticket code at the entrance. Organizers publish events and read sales summaries; staff validate ticket codes. The database must prevent overselling, answer the common screens with few reads and keep copied fields consistent.</p>

  <h2>Why MongoDB fits this workload</h2>
  <div class="reason"><b>Screens read one document.</b> The event list and event page need the event, its venue city/name and its ticket tiers; “my orders” needs the order, the copied event snapshot and embedded ticket codes. Embedding bounded <span class="mono">ticketTiers</span> (1–8) and <span class="mono">tickets</span> (1–10), and copying a few fields into <span class="mono">events.venue</span> and <span class="mono">orders.event</span>, makes operations 2–4 single-collection reads. A relational design would join <span class="mono">events + venues + ticket_tiers</span> and <span class="mono">orders + events + venues</span> on the hottest screens.</div>
  <div class="reason"><b>The stock guard is one atomic document update.</b> Operation 1 checks <span class="mono">remainingTicketCount ≥ quantity</span> and decrements the chosen tier in one <span class="mono">updateOne</span> on the event. Because tiers are embedded, the check and write happen atomically without a multi-table transaction; two buyers cannot take the last tickets. The order is inserted after the reservation, with compensation if the insert fails.</div>
  <div class="reason"><b>Bounded arrays are embedded; unbounded history stays separate.</b> Tiers and tickets have explicit caps, while orders grow to 400,000 and must stay in their own collection. Nothing relies on “schemaless” storage: every collection has a strict <span class="mono">$jsonSchema</span> validator (section 3).</div>

  <h2>How existing ticketing services handle the same screens</h2>
  <div class="tbl">
    <table>
      <colgroup><col style="width:15%"><col style="width:38%"><col style="width:47%"></colgroup>
      <thead><tr><th>Service</th><th>What its public screens show</th><th>Data read together / comparison with our model</th></tr></thead>
      <tbody>
        <tr>
          <td><b>Freedom Ticketon</b><br><span class="small">ticketon.kz</span></td>
          <td>City event catalogues; an event page with date, time, venue, prices and seat choice; checkout and e-tickets by e-mail. Organizer pages describe real-time sales statistics and entrance scanners.</td>
          <td><b>Inferred:</b> the catalogue and event page read event + venue + price categories + availability together; an order keeps the event/venue/price snapshot and ticket codes; the organizer summary reads orders by event/status; a scanner looks up a ticket code. Our model does the same with <span class="mono">events.venue</span>, embedded <span class="mono">ticketTiers</span>, <span class="mono">orders.event</span> and <span class="mono">tickets</span> indexes. We have no seat map: one order is one tier and a quantity.</td>
        </tr>
        <tr>
          <td><b>Kassir.kz</b><br><span class="small">kassir.kz</span></td>
          <td>Event lists by city and category; seat or ticket-category selection; Visa/Mastercard payment; e-ticket with a QR code by e-mail and in the account; organizer access-control integrations.</td>
          <td><b>Inferred:</b> the event page needs event + venue + categories/prices; checkout needs buyer + event snapshot + unique tickets; scanning needs a unique code that is activated once. Our four-collection model covers the same core: copied venue/event fields, embedded tickets with a unique multikey index on <span class="mono">tickets.ticketCode</span> and a conditional cancel. It has no payments, refunds or seat-level inventory.</td>
        </tr>
      </tbody>
    </table>
  </div>

  <h2>What our system does differently or better</h2>
  <p>Both services are large commercial products; this project is a deliberately small, reproducible database for one workload. For this workload it is stronger in verification rather than features: validators enforce some rules and check_references.js checks the rest, the rejected insert is tested, the critical stock update is one conditional write, common screens avoid <span class="mono">$lookup</span>, and <span class="mono">check_references.js</span> checks references, copies and stock against paid orders. It does not try to copy seat maps, payments, mobile apps or marketing features.</p>
  <p class="sources">Public product pages checked 31 Dec 2026 – 1 Jan 2027: ticketon.kz/en, ticketon.kz/en/astana/organizer, kassir.kz/en/all/page/about, kassir.kz/en/astana/page/purchase, kassir.kz/en/astana/page/organizers, kassir.kz/en/astana/page/offer.</p>
</div>
"""
    )

    # PAGE 2 — UML diagrams
    pages.append(
        """
<div class="page">
  <h1>1.1 Use case and sequence diagrams</h1>
  <p class="small">Both diagrams use the workload operations directly: operations 1–9 from Assignment 3 and operation 10, the new delete operation (explained in section 2). The sequence diagram shows every call that <span class="mono">app/purchase.js</span> makes to MongoDB for operation 1.</p>

  <div class="figure tight">
    <img src="../../docs/midterm/use_case_diagram.svg" alt="Use case diagram for Event Ticketing">
    <div class="caption"><b>Figure 1.</b> Use case diagram. Green = read, terracotta = write; the dashed use case is the new operation 10. Every use case maps to one workload operation.</div>
  </div>

  <div class="figure tight" style="margin-top:5pt">
    <img src="../../docs/midterm/sequence_diagram.svg" alt="Sequence diagram for buying 3 Standard tickets">
    <div class="caption"><b>Figure 2.</b> Sequence diagram for operation 1. Calls 2 and 3 load the event and attendee; call 4 reserves stock with a conditional <span class="mono">$inc</span>; call 5 inserts the order. In the <span class="mono">alt</span> fragment, call 6 returns the tickets only if the order insert fails.</div>
  </div>
  <div class="callout green"><b>Cost of the model.</b> A normal purchase uses two reads, one conditional update on <span class="mono">events</span> and one insert into <span class="mono">orders</span>; no join or transaction is needed on the success path. If the insert fails, the compensation update returns the 3 tickets. A rare crash between the update and the insert is detected by comparing counters with paid orders in <span class="mono">check_references.js</span>.</div>
</div>
"""
    )

    # PAGE 3 — Final CRD and changes since A3
    pages.append(
        """
<div class="page">
  <h1>2. Final CRD and changes since Assignment 3</h1>
  <p class="small">The logical CRD below is the final model. It keeps the four collections and all fields from Assignment 3: no entity, field or relationship was added or removed. The changes since Assignment 3 are in how the promises are enforced and in one added workload operation.</p>

  <div class="figure crd-wrap">
    <img src="../../docs/midterm/final_crd.png" alt="Final Collection Relationship Diagram">
    <div class="caption"><b>Figure 3.</b> Final Collection Relationship Diagram. Four collections; <span class="mono">ticketTiers</span> and <span class="mono">tickets</span> are embedded arrays; copies are Extended References.</div>
  </div>

  <h2>What changed since Assignment 3</h2>
  <div class="tbl changes">
    <table>
      <colgroup><col style="width:17%"><col style="width:83%"></colgroup>
      <tbody>
        <tr><td>Structural model</td><td>Unchanged: <span class="mono">venues</span>, <span class="mono">events</span>, <span class="mono">attendees</span>, <span class="mono">orders</span>; embedded <span class="mono">ticketTiers</span> (1–8) and <span class="mono">tickets</span> (1–10); Extended Reference copies in <span class="mono">events.venue</span> and <span class="mono">orders.event</span>.</td></tr>
        <tr><td>Validation</td><td>Per-document Assignment 3 limits are enforced by validators on all four collections with <span class="mono">validationLevel: "strict"</span> and <span class="mono">validationAction: "error"</span>, except the future start date for <span class="mono">published</span> events, which Q08 checks before insert. Whole-number fields use <span class="mono">bsonType: "number"</span> plus <span class="mono">multipleOf: 1</span>; nested documents, arrays, enums, length limits and patterns are checked. Cross-field <span class="mono">$expr</span> rules were added: <span class="mono">remainingTicketCount ≤ totalTicketCount</span>, unique <span class="mono">tierId</span> inside an event, <span class="mono">tickets.length = quantity</span> and <span class="mono">totalPriceKzt = quantity × unitPriceKzt</span>. Six indexes are created for the workload.</td></tr>
        <tr><td>Workload</td><td>Added <b>operation 10: delete one old cancelled order</b> (new actor <i>Admin / cleanup</i>, query Q10). Assignment 3 had no delete; this is a simple retention cleanup. It deletes one order with <span class="mono">status: "cancelled"</span> and <span class="mono">purchasedAt &lt; cutoff</span>, so a mistaken run cannot wipe the collection. Cancelled orders already returned their tickets, so stock counters do not change.</td></tr>
        <tr><td>Copied data</td><td>Extra query Q11 updates an event title with <span class="mono">$set</span> and updates all matching <span class="mono">orders.event.title</span> copies with <span class="mono">updateMany</span>. If the second step fails, the event has the new title while some orders still show the old one; rerunning the second update is idempotent, and <span class="mono">check_references.js</span> reports stale order copies until it is fixed. Q11 is not counted among the ten Midterm queries; it is a consistency check tied to operation 8 and the Extended Reference pattern.</td></tr>
        <tr><td>Outside validators</td><td>Cross-document rules cannot be checked by one document's validator: referenced ids must exist, the sum of tier limits must not exceed venue capacity, and the event title must start with the venue city. The generator follows them and <span class="mono">data/check_references.js</span> verifies them on the loaded data.</td></tr>
      </tbody>
    </table>
  </div>
  <p class="tbl-note">The CRD uses logical Int32 labels; the validators accept any BSON number with <span class="mono">multipleOf: 1</span>, so integer literals from <span class="mono">mongosh</span> are accepted while fractional values are rejected.</p>
</div>
"""
    )

    # PAGE 4 — Validators
    pages.append(
        """
<div class="page">
  <h1>3. Collections, validators and indexes</h1>
  <p class="small">All four collections have <span class="mono">$jsonSchema</span> validators with <span class="mono">validationLevel: "strict"</span> and <span class="mono">validationAction: "error"</span>. Every field shown is required; embedded documents and arrays are validated as carefully as top-level fields. <span class="mono">schema/create_collections.js</span> creates or updates the collections and indexes and can be run again safely.</p>

  <div class="tbl">
    <table class="val-tbl">
      <colgroup><col style="width:10%"><col style="width:31%"><col style="width:37%"><col style="width:22%"></colgroup>
      <thead><tr><th>Collection</th><th>Required fields</th><th>Types, ranges, patterns and limits</th><th>Cross-field rule and indexes</th></tr></thead>
      <tbody>
        <tr>
          <td><b>venues</b></td>
          <td><span class="mono">name, city, address, capacity</span></td>
          <td><span class="mono">name</span> 1–120 chars; <span class="mono">city</span> 2–60; <span class="mono">address</span> 5–200; <span class="mono">capacity</span> whole number 100–50,000.</td>
          <td>Unique <span class="mono">{city, name}</span>; stops duplicate venues and speeds up op 8 venue lookup.</td>
        </tr>
        <tr>
          <td><b>events</b></td>
          <td><span class="mono">title, startsAt, status, venue{venueId, name, city}, ticketTiers[]</span></td>
          <td><span class="mono">title</span> 3–150; <span class="mono">status</span> enum <span class="mono">published | cancelled | finished</span>; nested venue lengths; 1–8 tiers; each tier: <span class="mono">tierId</span> 2–20 matching <span class="mono">^[a-z0-9-]+$</span>, <span class="mono">name</span> 2–40, <span class="mono">priceKzt</span> whole number 0–10,000,000, <span class="mono">totalTicketCount</span> 1–50,000, <span class="mono">remainingTicketCount</span> 0–50,000.</td>
          <td><span class="mono">$expr</span>: unique <span class="mono">tierId</span> inside the event; for every tier, <span class="mono">remaining ≤ total</span>. Future start for <span class="mono">published</span> events is checked in Q08 before insert. Index <span class="mono">{venue.city, status, startsAt}</span> for op 2.</td>
        </tr>
        <tr>
          <td><b>attendees</b></td>
          <td><span class="mono">fullName, email, phone, createdAt</span></td>
          <td><span class="mono">fullName</span> 2–100; <span class="mono">email</span> 2–254 lowercase pattern; <span class="mono">phone</span> 8–20 matching <span class="mono">^\\+[0-9 ]{7,19}$</span>; <span class="mono">createdAt</span> date.</td>
          <td>Unique <span class="mono">{email}</span> for op 9 and duplicate prevention.</td>
        </tr>
        <tr>
          <td><b>orders</b></td>
          <td><span class="mono">attendeeId, event{eventId, title, startsAt, venueName, venueCity}, ticketTierId, ticketTierName, unitPriceKzt, quantity, totalPriceKzt, status, purchasedAt, tickets[]</span></td>
          <td><span class="mono">ticketTierId</span> 2–20, <span class="mono">ticketTierName</span> 2–40; <span class="mono">unitPriceKzt</span> whole number 0–10,000,000; <span class="mono">quantity</span> whole number 1–10; <span class="mono">totalPriceKzt</span> whole number 0–100,000,000; <span class="mono">status</span> enum <span class="mono">paid | cancelled</span>; 1–10 tickets; each <span class="mono">ticketCode</span> matches <span class="mono">^[A-Z0-9]{4}-[A-Z0-9]{4}-[A-Z0-9]{4}$</span>.</td>
          <td><span class="mono">$expr</span>: <span class="mono">tickets.length = quantity</span> and <span class="mono">totalPriceKzt = quantity × unitPriceKzt</span>. Indexes <span class="mono">{attendeeId, purchasedAt:-1}</span>, <span class="mono">{"event.eventId":1, status:1}</span>, unique multikey <span class="mono">{"tickets.ticketCode":1}</span>.</td>
        </tr>
      </tbody>
    </table>
  </div>

  <h2>Cross-field rules in the validators</h2>
  <div class="code2">
    <pre>// events: unique tierId and remaining &lt;= total
$expr: { $and: [
  { $allElementsTrue: [{ $map: {
      input: "$ticketTiers", as: "tier",
      in: { $lte: ["$$tier.remainingTicketCount",
        "$$tier.totalTicketCount"] } } }] },
  { $eq: [{ $size: "$ticketTiers" },
      { $size: { $setUnion: [{ $map: {
        input: "$ticketTiers", as: "tier",
        in: "$$tier.tierId" } }, []] } }] }] }</pre>
    <pre>// orders: ticket count and total price agree
$expr: {
  $and: [
    { $eq: [
      { $size: "$tickets" }, "$quantity"
    ] },
    { $eq: [
      "$totalPriceKzt",
      { $multiply: [
        "$quantity", "$unitPriceKzt"
      ] }
    ] }
  ]
}

// whole number: bsonType "number" + multipleOf: 1</pre>
  </div>
  <p class="val-note"><b>Why <span class="mono">number</span> + <span class="mono">multipleOf: 1</span>?</b> In <span class="mono">mongosh</span> a literal such as <span class="mono">1700</span> is stored as a BSON double, so a validator that demands <span class="mono">int</span> would reject correct data. <span class="mono">multipleOf: 1</span> accepts whole doubles/ints and rejects fractions such as <span class="mono">2.5</span>.</p>
  <div class="callout green"><b>What the validator can and cannot see.</b> It enforces a valid event document in isolation: types, required nested fields, limits, enums, patterns, unique tier ids and cross-field arithmetic. The future start date of a <span class="mono">published</span> event is checked by Q08 before insert. References to other collections, total tier limits ≤ venue capacity and the city prefix in the event title are cross-document rules; the generator follows them and <span class="mono">check_references.js</span> checks them with <span class="mono">$lookup</span> and a stock comparison.</div>

  <h2>Indexes created for the workload</h2>
  <div class="tbl">
    <table class="val-tbl">
      <colgroup><col style="width:23%"><col style="width:25%"><col style="width:52%"></colgroup>
      <thead><tr><th>Index name</th><th>Collection and key</th><th>Why it exists</th></tr></thead>
      <tbody>
        <tr><td><span class="mono">unique_venue_city_name</span></td><td><span class="mono">venues {city, name}</span>, unique</td><td>Prevents duplicate venues with the same city and name.</td></tr>
        <tr><td><span class="mono">browse_events</span></td><td><span class="mono">events {venue.city, status, startsAt}</span></td><td>Supports operation 2: filter by city and status, sort by date.</td></tr>
        <tr><td><span class="mono">unique_attendee_email</span></td><td><span class="mono">attendees {email}</span>, unique</td><td>Prevents duplicate accounts and supports operation 9.</td></tr>
        <tr><td><span class="mono">orders_by_attendee</span></td><td><span class="mono">orders {attendeeId, purchasedAt: -1}</span></td><td>Supports operation 3: one attendee's newest orders first.</td></tr>
        <tr><td><span class="mono">orders_by_event_status</span></td><td><span class="mono">orders {event.eventId, status}</span></td><td>Supports operation 7 (paid orders of one event) and cancel lookups.</td></tr>
        <tr><td><span class="mono">unique_ticket_code</span></td><td><span class="mono">orders {"tickets.ticketCode"}</span>, unique multikey</td><td>Supports operation 5 ticket validation and stops duplicate codes.</td></tr>
      </tbody>
    </table>
  </div>
</div>
"""
    )

    # PAGE 5 — Rejected insert
    pages.append(
        """
<div class="page">
  <h1>3.1 Rejected insert</h1>
  <p class="small"><span class="mono">schema/rejected_insert.js</span> tries to insert one bad order into <span class="mono">orders</span>. The order has <span class="mono">quantity: 2.5</span>, a fractional quantity that breaks the whole-number rule, and only two tickets. MongoDB rejects the document before storing it; the collection count does not change.</p>

  <div class="reject-grid">
    <div class="reject-left">
      """ + shot("01_rejected_insert.png", 88) + """
      <div class="caption" style="text-align:left;margin-top:2pt"><b>Figure 4.</b> <span class="mono">mongosh</span> output of the rejected insert on the demo database.</div>
    </div>
    <div class="reject-right">
      <div class="errbox">
        <span class="line"><span class="k">Error:</span> Document failed validation</span>
        <span class="line"><span class="k">$jsonSchema</span> → properties → <span class="mono">quantity</span> → <span class="mono">multipleOf: 1</span>; consideredValue: <span class="mono">2.5</span></span>
        <span class="line"><span class="k">$expr</span> → expression did not match (expressionResult: <span class="mono">false</span>)</span>
      </div>

      <p>The insert fails two rules in the <span class="mono">orders</span> validator at the same time:</p>
      <p><b class="terra">1. Whole number.</b> <span class="mono">quantity</span> is 2.5, so <span class="mono">multipleOf: 1</span> is not satisfied. The rule protects stock and the embedded ticket count from non-integer quantities.</p>
      <p><b class="terra">2. Cross-field consistency.</b> The order has two ticket codes, so <span class="mono">$size: "$tickets"</span> is 2, while <span class="mono">quantity</span> is 2.5. The <span class="mono">$eq</span> in the <span class="mono">$expr</span> fails. The total 42,770 KZT is not the problem: 2.5 × 17,108 = 42,770; the ticket count is.</p>

      <div class="callout green"><b>Result.</b> The document is not saved because the validator uses <span class="mono">validationAction: "error"</span> and <span class="mono">validationLevel: "strict"</span>. Valid orders continue to insert normally; Q01 and <span class="mono">app/purchase.js</span> show accepted inserts later in this report.</div>

      <p class="small"><b>What the bad order contains:</b></p>
      <pre>quantity: 2.5,
unitPriceKzt: 17108,
totalPriceKzt: 42770,
status: "paid",
tickets: [
  { ticketCode: "REJX-0001-0001" },
  { ticketCode: "REJX-0001-0002" }
]</pre>
      <p class="small">The operator names and <span class="mono">errInfo</span> tree printed by <span class="mono">schema/rejected_insert.js</span> match the screenshot; the <span class="mono">failingDocumentId</span> is generated for each attempt and differs between runs.</p>
    </div>
  </div>
</div>
"""
    )

    # PAGE 6 — Data population and import
    pages.append(
        """
<div class="page">
  <h1>4. Data population and import</h1>
  <p class="small"><span class="mono">data/generate_data.js</span> uses <span class="mono">@faker-js/faker</span> with fixed seed <b>2532</b> and writes Extended JSON with <span class="mono">$oid</span> and <span class="mono">$date</span>, so every run produces the same files. Ten fictional venues are placed in eight real Kazakhstan cities; 50 events (five per venue) have fixed titles that start with the venue city and contain no digits; Faker generates 200 fictional attendees (<span class="mono">@example.com</span> e-mails, made-up phones), dates, prices, ticket codes and order details. No real personal data is used.</p>

  <div class="data-grid">
    <div class="data-left">
      <div class="tbl">
        <table>
          <colgroup><col style="width:17%"><col style="width:9%"><col style="width:30%"><col style="width:44%"></colgroup>
          <thead><tr><th>Collection</th><th>Docs</th><th>Load path</th><th>Distribution and dates</th></tr></thead>
          <tbody>
            <tr><td><b>venues</b></td><td>10</td><td><span class="mono">mongoimport</span></td><td>2 venues in Astana and Almaty, 1 in each of the other 6 cities; capacity 3,100–5,600.</td></tr>
            <tr><td><b>events</b></td><td>50</td><td><span class="mono">mongoimport</span></td><td>30 published, 13 finished, 7 cancelled; 2–4 tiers each; dates Sep 2026–May 2027.</td></tr>
            <tr><td><b>attendees</b></td><td>200</td><td><span class="mono">mongoimport</span></td><td>Fictional names and <span class="mono">@example.com</span> e-mails; accounts created Jun 2025–Nov 2026.</td></tr>
            <tr><td><b>orders</b></td><td>1,000</td><td><span class="mono">insertMany</span></td><td>896 paid, 104 cancelled; quantities 1–5; bought Aug–Dec 2026 (289, 206, 185, 169, 151 per month).</td></tr>
          </tbody>
        </table>
      </div>
      <p class="data-stats"><b>Largest collections:</b> <span class="mono">orders</span> has 1,000 documents and <span class="mono">attendees</span> has 200, both above the 100-document requirement. <b>Popularity:</b> order counts per event are skewed: the top event has 118 orders, the median of the 38 events with orders is 13, and 12 events have none (mostly cancelled or rare). 896 paid orders contain 2,173 tickets, 2.43 per order on average. Cancelled events have no orders; finished events keep their past sales.</p>
    </div>
    <div class="data-right">
      """ + shot("02_check_references.png", 92) + """
      <div class="caption" style="text-align:left;margin-top:2pt"><b>Figure 5.</b> <span class="mono">node data/check_references.js</span> on the freshly loaded base data: all ten problem counters are zero.</div>
    </div>
  </div>

  <h2>Load commands and reference check</h2>
  <p class="small">The README rebuild is schema-first: generate the JSON, create the four validated collections with indexes, import three collections with <span class="mono">mongoimport</span>, load <span class="mono">orders</span> with <span class="mono">insertMany</span>, then run the checker. The exact commands are:</p>
  <div class="cmdbox"><pre>node data/generate_data.js
mongosh "$MONGODB_URI" schema/create_collections.js
mongoimport --uri "$MONGODB_URI" --collection venues --file data/venues.json --jsonArray
mongoimport --uri "$MONGODB_URI" --collection events --file data/events.json --jsonArray
mongoimport --uri "$MONGODB_URI" --collection attendees --file data/attendees.json --jsonArray
node data/load_orders.js
node data/check_references.js</pre></div>
  <p class="small"><span class="mono">data/load_orders.js</span> converts <span class="mono">$oid</span>/<span class="mono">$date</span> back to <span class="mono">ObjectId</span>/<span class="mono">Date</span> and calls <span class="mono">insertMany(orders, { ordered: true })</span>. <span class="mono">data/check_references.js</span> uses three <span class="mono">$lookup</span> checks for orphan events and orders, then verifies venue capacity, unique tier ids, the title/city rule, duplicate ticket codes, copied event/order fields, and that every tier's <span class="mono">remainingTicketCount = totalTicketCount − paid tickets</span>. On the base data every line is zero (Figure 5).</p>
</div>
"""
    )

    # PAGE 7 — Query overview + Q01
    pages.append(
        """
<div class="page">
  <h1>5. Queries and results: Q01</h1>
  <p class="small">Ten query files are in <span class="mono">queries/midterm/</span>, each with its business question and workload operation in the first comment. The report embeds 15 screenshots (pages 5–12); <span class="mono">docs/midterm/screenshots/</span> contains 20 files because Q02 and Q03 have extra console parts, and only the first part of each is shown. The screenshots are from the README run order on <span class="mono">ticketing_midterm_demo</span>. Queries Q01, Q07, Q08, Q09 and Q10 modify data, so later results include earlier writes. Q11 (page 12) is an extra consistency check, not one of the ten.</p>

  <div class="tbl">
    <table style="font-size:7.45pt; line-height:1.18">
      <colgroup><col style="width:5%"><col style="width:7%"><col style="width:43%"><col style="width:45%"></colgroup>
      <thead><tr><th>Q</th><th>Op</th><th>Business question</th><th>Main MongoDB features shown</th></tr></thead>
      <tbody>
        <tr><td><b>Q01</b></td><td>1</td><td>Buy 3 Standard tickets for one event</td><td><span class="mono">$elemMatch</span>, conditional <span class="mono">$inc</span>, <span class="mono">insertOne</span></td></tr>
        <tr><td><b>Q02</b></td><td>2</td><td>Browse published events in Astana/Almaty, Jan–Apr 2027</td><td><span class="mono">$and, $in, $gt, $lte, $nor</span>, projection, sort + limit</td></tr>
        <tr><td><b>Q03</b></td><td>3</td><td>Show one attendee's paid orders of at least 20,000 KZT</td><td><span class="mono">$ne, $not</span>, projection, sort + limit</td></tr>
        <tr><td><b>Q04</b></td><td>4</td><td>Show an event page with venue, tiers and remaining counts</td><td><span class="mono">findOne</span>, projection of embedded document and array</td></tr>
        <tr><td><b>Q05</b></td><td>5</td><td>Validate one ticket code at the entrance</td><td>Embedded-array filter, unique multikey index, positional projection</td></tr>
        <tr><td><b>Q06</b></td><td>7</td><td>Sales summary for one event: paid orders, tickets, revenue</td><td>Reference followed by a second <span class="mono">find</span>; simple loop sum</td></tr>
        <tr><td><b>Q07</b></td><td>6</td><td>Cancel a paid order and return its tickets to the tier</td><td>Conditional <span class="mono">updateOne</span>, <span class="mono">$set</span>, <span class="mono">$inc</span></td></tr>
        <tr><td><b>Q08</b></td><td>8</td><td>Publish a new event for a free venue/date</td><td><span class="mono">$or</span> conflict check, <span class="mono">insertOne</span>, copied venue</td></tr>
        <tr><td><b>Q09</b></td><td>9</td><td>Register three new attendees</td><td><span class="mono">insertMany</span>, unique email index</td></tr>
        <tr><td><b>Q10</b></td><td>10*</td><td>Delete one old cancelled order without touching stock</td><td><span class="mono">$lt</span>, <span class="mono">deleteOne</span>; new workload operation</td></tr>
      </tbody>
    </table>
  </div>
  <p class="tbl-note">* Operation 10 is the new delete operation proposed for the Midterm; operations 1–9 are from Assignment 3.</p>

  """ + qhead("Q01", "Operation 1", "write", "Buy 3 Standard tickets", "Can an attendee buy 3 Standard tickets for a published event, and what order is created?") + """
  """ + code_block("q01_buy_tickets.js") + """
  """ + shot("03_q01_buy_tickets.png", 112) + """
  <p class="qresult"><b>Result.</b> The conditional update reserves 3 tickets and <span class="mono">insertOne</span> creates the order: <span class="mono">Astana Jazz Night</span>, tier <span class="mono">Standard</span>, quantity 3, total 51,324 KZT. The printed order id is returned by the insert. If <span class="mono">modifiedCount</span> were not 1, the script would throw before inserting; if the order insert failed, a compensation update would return the 3 tickets.</p>
</div>
"""
    )

    # PAGE 8 — Q02
    pages.append(
        """
<div class="page">
  <h1>5. Queries and results: Q02</h1>
  """ + qhead("Q02", "Operation 2", "read", "Browse published events in Astana or Almaty", "Which published events in Astana or Almaty happen in January–April 2027? Soonest first, at most 10.") + """
  """ + code_block("q02_browse_events.js") + """
  """ + shot("04_q02_browse_events_a.png", 182) + """
  <p class="caption" style="text-align:left;margin-top:2pt"><b>Figure 6.</b> Q02 output (first console screen; the result continues below).</p>
  <p class="qresult"><b>Result.</b> Ten events are returned, all in Astana or Almaty and dated January–April 2027, sorted by <span class="mono">startsAt</span> ascending: for example <span class="mono">Astana Rock Festival</span>, <span class="mono">Astana Stand-up Evening</span>, <span class="mono">Almaty Rock Festival</span> and <span class="mono">Astana Jazz Night</span>. The projection hides <span class="mono">_id</span> and keeps the venue name/city and tier names/remaining counts.</p>
  <p class="qnote"><b>How it uses the model.</b> The filter touches the embedded <span class="mono">venue.city</span> field and combines <span class="mono">$and</span> with <span class="mono">$in</span>, <span class="mono">$gt</span>/<span class="mono">$lte</span> and <span class="mono">$nor</span> (excluding cancelled and finished events). The index <span class="mono">{"venue.city":1, status:1, startsAt:1}</span> supports the filter (<span class="mono">IXSCAN</span>), but <span class="mono">$nor</span> on status means the <span class="mono">startsAt</span> sort is a separate blocking <span class="mono">SORT</span> step in <span class="mono">explain()</span>. No <span class="mono">$lookup</span> is needed because the venue and tiers are inside each event.</p>
</div>
"""
    )

    # PAGE 9 — Q03 + Q04
    pages.append(
        """
<div class="page">
  <h1>5. Queries and results: Q03 and Q04</h1>
  """ + qhead("Q03", "Operation 3", "read", "Show one attendee's paid orders of at least 20,000 KZT", "Which paid orders of one attendee have a total of at least 20,000 KZT? Newest first, at most 10.") + """
  """ + code_block("q03_my_orders.js") + """
  """ + shot("05_q03_my_orders_a.png", 182) + """
  <p class="caption" style="text-align:left;margin-top:1.5pt"><b>Figure 7.</b> Q03 output (first console screen; the result continues below).</p>
  <p class="qresult"><b>Result.</b> The attendee's matching paid orders are shown newest first, at most 10: event title, event date, venue name and city, ticket codes, quantity, total and purchase date; <span class="mono">_id</span> is hidden. The query uses <span class="mono">$ne</span>, <span class="mono">$not</span> and the index <span class="mono">{attendeeId:1, purchasedAt:-1}</span>.</p>

  <div class="qbreak">
  """ + qhead("Q04", "Operation 4", "read", "Show one event page", "What does the event page show for one event: venue, tiers, prices and remaining tickets?") + """
  """ + code_block("q04_event_page.js") + """
  """ + shot("06_q04_event_page.png", 72) + """
  <p class="qresult"><b>Result.</b> For <span class="mono">Almaty Symphony Concert</span> at <span class="mono">Almaty Event Arena</span>: Standard 23,746 KZT (229 of 403 left), VIP 46,860 KZT (616 of 674 left), Fan Zone 11,349 KZT (546 of 575 left). One <span class="mono">findOne</span> reads the event, copied venue and embedded tiers.</p>
  </div>
</div>
"""
    )

    # PAGE 10 — Q05 + Q06 + Q07
    pages.append(
        """
<div class="page">
  <h1>5. Queries and results: Q05–Q07</h1>
  """ + qhead("Q05", "Operation 5", "read", "Validate a ticket code", "Is this ticket code valid and paid? Show the matched ticket and its event copy.") + """
  """ + code_block("q05_check_ticket.js") + """
  """ + shot("07_q05_check_ticket.png", 108) + """
  <p class="qresult"><b>Result.</b> <span class="mono">DVW4-0CPG-Z6CO</span> matches one paid order: quantity 2, event <span class="mono">Almaty Symphony Concert</span>, venue <span class="mono">Almaty Event Arena</span>; the positional projection returns only the matched ticket. The unique multikey index on <span class="mono">tickets.ticketCode</span> serves this lookup; no separate tickets collection is needed.</p>

  <div class="qbreak">
  """ + qhead("Q06", "Operation 7", "read", "Sales summary for one event", "What are the paid order count, sold tickets and revenue for one event? Two finds and a simple loop.") + """
  """ + code_block("q06_sales_summary.js") + """
  """ + shot("08_q06_sales_summary.png", 106) + """
  <p class="qresult"><b>Result.</b> For <span class="mono">Almaty Symphony Concert</span>: 108 paid orders, 261 sold tickets and 7,178,805 KZT revenue. The script first reads the event title, then follows the reference with a second find on <span class="mono">orders</span> by <span class="mono">event.eventId</span> and <span class="mono">status: "paid"</span>, and sums with a simple loop.</p>
  </div>

  <div class="qbreak">
  """ + qhead("Q07", "Operation 6", "write", "Cancel a paid order and return its tickets", "How can an attendee cancel a paid order and return its tickets to the tier?") + """
  """ + code_block("q07_cancel_order.js") + """
  """ + shot("09_q07_cancel_order.png", 106) + """
  <p class="qresult"><b>Result.</b> The paid order is changed to <span class="mono">cancelled</span> (<span class="mono">orderModified: 1</span>) and <span class="mono">returnedTickets: 2</span> go back to the <span class="mono">standard</span> tier. The conditional <span class="mono">updateOne</span> only matches <span class="mono">paid</span> orders for this attendee, so a repeated cancel modifies 0 orders and returns nothing.</p>
  </div>
</div>
"""
    )

    # PAGE 11 — Q08 + Q09 + Q10
    pages.append(
        """
<div class="page">
  <h1>5. Queries and results: Q08–Q10</h1>
  """ + qhead("Q08", "Operation 8", "write", "Publish a new event with two tiers", "Can an organizer publish a new event for an existing venue after checking that the venue is free at this start time?") + """
  """ + code_block("q08_publish_event.js") + """
  """ + shot("10_q08_publish_event.png", 106) + """
  <p class="qresult"><b>Result.</b> After checking the venue exists and that the venue is free at this start time (no event with the same title or venue starts then), Q08 also checks that <span class="mono">startsAt</span> is in the future; then <span class="mono">insertOne</span> creates <span class="mono">Astana Summer Jazz Night</span> at <span class="mono">Astana Music Hall</span> (event id <span class="mono">6b363684c6a07ccb9dc70e35</span>). The validator accepts the copied venue and both tiers (Standard 400 at 20,000 KZT, VIP 100 at 45,000 KZT).</p>

  <div class="qbreak">
  """ + qhead("Q09", "Operation 9", "write", "Register three attendees with one insertMany", "Can we register three new attendees with one insertMany?") + """
  """ + code_block("q09_register_attendees.js", "q09") + """
  """ + shot("11_q09_register_attendees.png", 106) + """
  <p class="qresult"><b>Result.</b> <span class="mono">insertedCount: 3</span>; three new document ids are returned for the fictional <span class="mono">midterm.one/two/three@example.com</span> test accounts. The unique email index rejects duplicate addresses.</p>
  </div>

  <div class="qbreak">
  """ + qhead("Q10", "Operation 10 (new)", "write", "Delete one old cancelled order", "Can we delete one old cancelled order without changing remaining ticket counts?") + """
  """ + code_block("q10_delete_old_cancelled.js") + """
  """ + shot("12_q10_delete_old_cancelled.png", 106) + """
  <p class="qresult"><b>Result.</b> <span class="mono">deletedCount: 1</span> with <span class="mono">cutoff: ISODate("2026-11-01T00:00:00Z")</span>. Only one matching cancelled order is removed; cancelled orders already returned their tickets, so no event counter changes. This is the new workload operation 10.</p>
  </div>

  <h2>6. Node.js driver scripts</h2>
  <p class="small"><span class="mono">app/db.js</span> reads <span class="mono">MONGODB_URI</span> from the environment; no connection string is committed, and <span class="mono">.env.example</span> contains a placeholder. <span class="mono">app/browse_events.js</span> runs operation 2 with the same filter, projection, sort and limit as Q02. <span class="mono">app/purchase.js</span> runs operation 1: it selects the earliest published event with at least 3 Standard tickets, picks the first attendee by <span class="mono">_id</span>, reserves 3 tickets with the conditional <span class="mono">$inc</span>, inserts the order with 3 generated codes, and adds the tickets back if the insert fails. The rollback path was also tested separately by forcing the insert to fail.</p>
</div>
"""
    )

    # PAGE 12 ? Node.js driver screens, Q11 copy sync, AI usage
    pages.append(
        """
<div class="page">
  """ + shot("14_app_browse_events.png", 182) + """
  <p class="caption" style="text-align:left;margin-top:2pt"><b>Figure 8.</b> <span class="mono">node app/browse_events.js</span> prints <span class="mono">Found 10 events</span>; the renamed event is visible because Q11 ran earlier in the README order.</p>

  <div class="driver-bottom">
    <div class="driver-left">
      """ + shot("15_app_purchase.png", 88) + """
      <div class="caption" style="text-align:left;margin-top:2pt"><b>Figure 9.</b> <span class="mono">node app/purchase.js</span> buys 3 tickets for 73,863 KZT.</div>
    </div>
    <div class="driver-right">
      <div class="callout green"><b>Read from the driver.</b> <span class="mono">app/browse_events.js</span> returns the same projected list as Q02 via the <span class="mono">events</span> collection and <span class="mono">MONGODB_URI</span>.</div>
      <div class="callout"><b>Write from the driver.</b> <span class="mono">app/purchase.js</span> returns the new order id and total after the atomic reservation and insert.</div>
    </div>
  </div>

  <div class="qbreak">
  """ + qhead("Q11", "Extra (operation 8 copy sync)", "write", "Rename an event and synchronise copied titles in orders", "How do we rename an event and update the copied event title in all its orders?") + """
  """ + code_block("q11_sync_event_title.js", "q11") + """
  """ + shot("13_q11_sync_event_title.png", 182) + """
  <p class="qresult"><b>Result.</b> <span class="mono">eventModified: 1</span>, <span class="mono">ordersModified: 41</span>, <span class="mono">newTitle: "Astana Comedy Show: Special Edition"</span>. The second update keeps all 41 order copies consistent; if it fails, rerunning it is idempotent and <span class="mono">check_references.js</span> reports stale copies. Q11 is not one of the ten queries.</p>
  </div>

  <div class="ai">
    <h2>AI usage</h2>
    <p class="small">AI tools (Claude) helped clarify requirements, review code and improve wording; I personally wrote and executed every command on my own computer and verified the results.</p>
  </div>
</div>
"""
    )

    pages_html = "\n".join(pages)
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>Midterm — Event Ticketing — Balakhazy Askar, SE-2532</title>
<style>{CSS}</style>
</head>
<body>
{pages_html}
</body>
</html>
"""


def html_to_pdf(browser: str, html_path: Path, pdf_path: Path) -> None:
    profile = Path(tempfile.gettempdir()) / f"midterm_report_profile_{int(time.time())}"
    profile.mkdir(parents=True, exist_ok=True)
    cmd = [
        browser,
        "--headless=new",
        "--disable-gpu",
        "--no-sandbox",
        "--allow-file-access-from-files",
        f"--user-data-dir={profile}",
        "--no-pdf-header-footer",
        "--print-to-pdf-no-header",
        f"--print-to-pdf={pdf_path}",
        html_path.as_uri(),
    ]
    result = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
    if not pdf_path.exists():
        sys.stderr.write(result.stdout + "\n" + result.stderr + "\n")
        raise SystemExit("The browser did not create the PDF.")
    shutil.rmtree(profile, ignore_errors=True)


def add_footers(pdf_in: Path, pdf_out: Path) -> int:
    doc = fitz.open(pdf_in)
    total = len(doc)
    for index in range(1, total):  # page 0 is the cover
        page = doc[index]
        width, height = page.rect.width, page.rect.height
        left_margin = 14 * 72 / 25.4
        right_margin = width - 14 * 72 / 25.4
        line_y = height - 6.0 * 72 / 25.4
        text_y = height - 3.2 * 72 / 25.4
        color = (0x2F / 255, 0x34 / 255, 0x37 / 255)
        page.draw_line(
            fitz.Point(left_margin, line_y),
            fitz.Point(right_margin, line_y),
            color=(0xC3 / 255, 0xC8 / 255, 0xCC / 255),
            width=0.6,
        )
        page_text = f"Page {index} of {total - 1}"
        page_width = fitz.get_text_length(page_text, fontname="helv", fontsize=7.2)
        page.insert_text(
            fitz.Point(right_margin - page_width, text_y),
            page_text,
            fontname="helv",
            fontsize=7.2,
            color=color,
        )
    doc.set_metadata(
        {
            "title": "Midterm - Event Ticketing - Balakhazy Askar, SE-2532",
            "author": "Balakhazy Askar",
            "subject": "Midterm Project - Event Ticketing (Topic 12), MongoDB working database",
            "keywords": "MongoDB, event ticketing, SE-2532, Midterm",
            "creator": "Balakhazy Askar",
        }
    )
    doc.save(pdf_out, garbage=4, deflate=True)
    doc.close()
    return total


def main() -> None:
    crop_screenshots()
    html_path = HTML_PATH
    html_path.write_text(build_html(), encoding="utf-8")
    browser = find_browser()
    html_to_pdf(browser, html_path, TMP_PDF)
    total = add_footers(TMP_PDF, OUT_PDF)
    TMP_PDF.unlink(missing_ok=True)
    print(f"Built {OUT_PDF} ({total} pages: 1 cover + {total - 1} content pages)")
    if total - 1 > 12:
        raise SystemExit("Report exceeds the 12 content-page limit.")


if __name__ == "__main__":
    main()
