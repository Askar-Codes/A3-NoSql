"""Build the A3 PDF from report/report.html.

Usage:
    py report/build_pdf.py

Needs Google Chrome or Microsoft Edge and PyMuPDF (fitz).
The ERD and CRD images must be in docs/a3/ as ERD.png and CRD.png.
"""
from __future__ import annotations

import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import pymupdf as fitz

ROOT = Path(__file__).resolve().parent.parent
HTML = ROOT / "report" / "report.html"
OUT_PDF = ROOT / "A3_Balakhazy_Askar_SE-2532.pdf"
TMP_PDF = ROOT / "report" / "_build_tmp.pdf"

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
    raise SystemExit("Chrome or Edge was not found. Install one or update BROWSERS in build_pdf.py.")


def html_to_pdf(browser: str, html: Path, pdf: Path) -> None:
    profile = Path(tempfile.gettempdir()) / f"a3_build_profile_{int(time.time())}"
    profile.mkdir(parents=True, exist_ok=True)
    cmd = [
        browser,
        "--headless=new",
        "--disable-gpu",
        "--no-sandbox",
        f"--user-data-dir={profile}",
        "--no-pdf-header-footer",
        "--print-to-pdf-no-header",
        f"--print-to-pdf={pdf}",
        html.as_uri(),
    ]
    result = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
    if not pdf.exists():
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
        line_y = height - 10.5 * 72 / 25.4
        text_y = height - 6.6 * 72 / 25.4
        color = (0x2F / 255, 0x34 / 255, 0x37 / 255)  # #2F3437
        page.draw_line(
            fitz.Point(left_margin, line_y),
            fitz.Point(right_margin, line_y),
            color=(0xC3 / 255, 0xC8 / 255, 0xCC / 255),  # #C3C8CC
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
            "title": "Assignment 3 — Event Ticketing — Balakhazy Askar, SE-2532",
            "author": "Balakhazy Askar",
            "subject": "Assignment 3 — Event Ticketing (Topic 12), MongoDB data modeling",
            "keywords": "MongoDB, data modeling, event ticketing, SE-2532",
            "creator": "Balakhazy Askar",
        }
    )
    doc.save(pdf_out, garbage=4, deflate=True)
    doc.close()
    return total


def main() -> None:
    if not HTML.exists():
        raise SystemExit(f"Missing {HTML}")
    for name in ("ERD.png", "CRD.png"):
        if not (ROOT / "docs" / "a3" / name).exists():
            raise SystemExit(f"Missing docs/a3/{name}. Export the diagrams from draw.io first.")
    browser = find_browser()
    html_to_pdf(browser, HTML, TMP_PDF)
    total = add_footers(TMP_PDF, OUT_PDF)
    TMP_PDF.unlink(missing_ok=True)
    print(f"Built {OUT_PDF} ({total} pages: 1 cover + {total - 1} content pages)")


if __name__ == "__main__":
    main()
