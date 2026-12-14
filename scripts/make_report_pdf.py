"""Build "Final Report.pdf" at the project root from docs/final_report.md.

The Markdown is converted to HTML (with the figures from docs/figures/ and the appendices
inlined) and printed to PDF by a headless Chromium browser (Microsoft Edge or Google
Chrome), so no LaTeX is needed. HTML comments in the Markdown (filling instructions) do
not appear in the PDF; the dotted blanks do, so print a draft or fill them in first.

Run from the project root:  python scripts/make_report_pdf.py [--browser PATH] [--out FILE]
"""
from __future__ import annotations

import argparse
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import markdown

import config as C

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

REPORT = C.DOCS_DIR / "final_report.md"
OUT = C.ROOT / "Final Report.pdf"
BROWSERS = [
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    "microsoft-edge", "google-chrome", "chromium", "chromium-browser",
]

CSS = """
@page { size: A4; margin: 18mm 17mm 20mm;
  @bottom-center { content: counter(page) " / " counter(pages); font: 9pt system-ui, sans-serif; color: #666; } }
body { font: 10.5pt/1.5 "Segoe UI", system-ui, -apple-system, sans-serif; color: #191919; }
h1 { font-size: 20pt; line-height: 1.25; margin: 0 0 10pt; }
h2 { font-size: 14pt; margin: 18pt 0 6pt; border-bottom: 1px solid #ddd; padding-bottom: 3pt; break-after: avoid; }
h3 { font-size: 11.5pt; margin: 12pt 0 4pt; break-after: avoid; }
h4 { font-size: 10.5pt; margin: 10pt 0 4pt; break-after: avoid; }
p, li { orphans: 3; widows: 3; }
a { color: #1b64be; text-decoration: none; word-break: break-all; }
code { font: 9pt Consolas, "SFMono-Regular", monospace; background: #f3f3f3; padding: 0 2pt; border-radius: 2pt; }
pre { background: #f6f6f6; padding: 6pt 8pt; border-radius: 4pt; white-space: pre-wrap; font-size: 8.5pt; }
table { border-collapse: collapse; width: 100%; margin: 6pt 0 10pt; font-size: 9pt; break-inside: auto; }
tr { break-inside: avoid; }
th, td { border: 1px solid #d0d0d0; padding: 3pt 5pt; vertical-align: top; text-align: left; }
th { background: #f2f2f2; }
img { display: block; max-width: 100%; max-height: 190mm; margin: 6pt auto 2pt; border: 1px solid #e3e3e3; }
figure { margin: 8pt 0 12pt; break-inside: avoid; }
figcaption { font-size: 9pt; color: #555; text-align: center; }
hr { border: 0; border-top: 1px solid #ddd; margin: 12pt 0; }
.appendix { break-before: page; }
"""


def find_browser(given: str | None) -> str:
    for candidate in ([given] if given else BROWSERS):
        if candidate and (Path(candidate).exists() or shutil.which(candidate)):
            return shutil.which(candidate) or candidate
    raise SystemExit("No Edge or Chrome found. Pass its path with --browser.")


def inline_appendix(text: str, md_name: str) -> str:
    """Replace 'See `docs/<name>`.' by the file's content, one heading level down."""
    body = (C.DOCS_DIR / md_name).read_text(encoding="utf-8")
    body = re.sub(r"\A# .*\n+", "", body)  # its own title: the appendix heading replaces it
    body = re.sub(r"^(#{1,4}) ", lambda m: "#" * (len(m.group(1)) + 2) + " ", body, flags=re.M)
    return text.replace(f"See `docs/{md_name}`.", body.strip())


def to_html(md_text: str) -> str:
    md_text = re.sub(r"<!--.*?-->\n?", "", md_text, flags=re.S)  # instructions for the team
    for name in ("project_workflow.md", "user_test_protocol.md"):
        md_text = inline_appendix(md_text, name)
    # The report header is a run of "**Label:** value" lines; keep them on separate lines.
    md_text = re.sub(r"^(\*\*[^*\n]+:\*\* .+)$", r"\1  ", md_text, flags=re.M)
    html = markdown.markdown(md_text, extensions=["tables", "sane_lists", "attr_list"])
    # An image on its own line becomes a figure; the report writes its caption in the next paragraph.
    html = re.sub(r'<p><img alt="([^"]*)" src="([^"]+)" ?/?></p>',
                  r'<figure><img alt="\1" src="\2"></figure>', html)
    html = html.replace("<h2>Appendix A", '<h2 class="appendix">Appendix A')
    return html


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--report", type=Path, default=REPORT)
    ap.add_argument("--out", type=Path, default=OUT)
    ap.add_argument("--browser")
    args = ap.parse_args(argv)

    md_text = args.report.read_text(encoding="utf-8")
    title = md_text.splitlines()[0].lstrip("# ").strip()
    base = args.report.parent.resolve().as_uri() + "/"  # figures/ paths are relative to docs/
    page = (f'<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><base href="{base}">'
            f"<title>{title}</title><style>{CSS}</style></head><body>{to_html(md_text)}</body></html>")

    browser = find_browser(args.browser)
    with tempfile.TemporaryDirectory() as tmp:
        html_path = Path(tmp) / "report.html"
        html_path.write_text(page, encoding="utf-8")
        args.out.parent.mkdir(parents=True, exist_ok=True)
        cmd = [browser, "--headless=new", "--disable-gpu", "--no-pdf-header-footer",
               f"--user-data-dir={Path(tmp) / 'profile'}",
               f"--print-to-pdf={args.out.resolve()}", html_path.as_uri()]
        subprocess.run(cmd, check=True, capture_output=True, timeout=180)
    if not args.out.exists():
        print("The browser did not write the PDF.")
        return 1
    blanks = len(re.findall(r"…{2,}", re.sub(r"<!--.*?-->", "", md_text, flags=re.S)))
    print(f"Wrote {args.out} ({args.out.stat().st_size / 1024:.0f} KB)")
    if blanks:
        print(f"Note: {blanks} dotted blank(s) are still empty; see python scripts/check_submission.py")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
