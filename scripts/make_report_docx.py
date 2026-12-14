"""Build "Final Report.docx" (and, with --pdf, "Final Report.pdf") at the project root.

The layout follows the course's reference report: US Letter, 1-inch margins, Times New Roman 11 pt,
chapter titles 14 pt bold and centred on a new page, section titles 12 pt bold, italic captions
("Table 2.1: ..." above tables, "Figure 3.1: ..." below figures), grey table headers, a cover page
with the member list, then the table of contents, list of figures and list of tables.

The dotted blanks (……………) are for the team to fill in Word. The three lists are Word fields: after
editing, right-click a list and choose "Update Field" > "Update entire table" (or press F9 with
everything selected) so the page numbers stay right.

Run from the project root:  python scripts/make_report_docx.py [--pdf]
--pdf needs LibreOffice (soffice) and its Python UNO bridge; it also fills the lists with page numbers.
"""
from __future__ import annotations

import argparse
import copy
import re
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

from docx import Document
from docx.enum.section import WD_ORIENT, WD_SECTION
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK, WD_LINE_SPACING, WD_TAB_ALIGNMENT, WD_TAB_LEADER
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor

import config as C

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

OUT_DOCX = C.ROOT / "Final Report.docx"
OUT_PDF = C.ROOT / "Final Report.pdf"
FIG = C.DOCS_DIR / "figures"
BLANK = "……………"
AUTHOR_NAME = "Trần Minh Quang"
AUTHOR_ID = "ITITIU19192"
FONT = "Times New Roman"
MONO = "Courier New"
HEADER_FILL = "E7E6E6"
PAGE_W = 6.5  # text width in inches (Letter minus two 1-inch margins)
MAX_FIG_H = 4.3  # tallest figure in inches; taller screenshots are scaled down
KEEP_TABLE_ROWS = 3  # tables up to this many rows (header included) are kept on one page

REPO = "https://github.com/MustardLawyer1995/vietnam-thpt-exam-dashboard"
SITE = "https://mustardlawyer1995.github.io/vietnam-thpt-exam-dashboard/"


# --------------------------------------------------------------------------- styles

def set_font(target, name=FONT, size=None, bold=None, italic=None, color=RGBColor(0, 0, 0)):
    """Set a style's or run's font, including the East Asian and complex-script slots."""
    font = target.font
    font.name = name
    if size is not None:
        font.size = Pt(size)
    if bold is not None:
        font.bold = bold
    if italic is not None:
        font.italic = italic
    if color is not None:
        font.color.rgb = color
    rpr = target.element.get_or_add_rPr()
    rfonts = rpr.find(qn("w:rFonts"))
    if rfonts is None:
        rfonts = OxmlElement("w:rFonts")
        rpr.insert(0, rfonts)
    for attr in ("w:ascii", "w:hAnsi", "w:eastAsia", "w:cs"):
        rfonts.set(qn(attr), name)
    for attr in ("w:asciiTheme", "w:hAnsiTheme", "w:eastAsiaTheme", "w:cstheme"):
        if rfonts.get(qn(attr)) is not None:
            del rfonts.attrib[qn(attr)]


def para_format(style, *, align=None, before=0, after=6, line=1.15, keep_next=None, page_break=None,
                left=None, hanging=None):
    pf = style.paragraph_format
    if align is not None:
        pf.alignment = align
    pf.space_before = Pt(before)
    pf.space_after = Pt(after)
    pf.line_spacing_rule = WD_LINE_SPACING.MULTIPLE
    pf.line_spacing = line
    if keep_next is not None:
        pf.keep_with_next = keep_next
    if page_break is not None:
        pf.page_break_before = page_break
    if left is not None:
        pf.left_indent = Inches(left)
    if hanging is not None:
        pf.first_line_indent = Inches(-hanging)


def setup_styles(doc):
    st = doc.styles
    normal = st["Normal"]
    set_font(normal, size=11)
    para_format(normal, align=WD_ALIGN_PARAGRAPH.JUSTIFY, after=6)

    h1 = st["Heading 1"]
    set_font(h1, size=14, bold=True, italic=False)
    para_format(h1, align=WD_ALIGN_PARAGRAPH.CENTER, before=0, after=12, keep_next=True, page_break=True)
    h2 = st["Heading 2"]
    set_font(h2, size=12, bold=True, italic=False)
    para_format(h2, align=WD_ALIGN_PARAGRAPH.LEFT, before=12, after=6, keep_next=True)
    h3 = st["Heading 3"]
    set_font(h3, size=11, bold=True, italic=False)
    para_format(h3, align=WD_ALIGN_PARAGRAPH.LEFT, before=8, after=4, keep_next=True)
    for h in (h1, h2, h3):  # no theme colour or border from the default template
        ppr = h.element.get_or_add_pPr()
        for tag in ("w:pBdr",):
            el = ppr.find(qn(tag))
            if el is not None:
                ppr.remove(el)

    def new_style(name, base="Normal"):
        s = st.add_style(name, 1)
        s.base_style = st[base]
        return s

    title = new_style("Front Title")  # "Table of Contents", looks like Heading 1 but is not listed
    set_font(title, size=14, bold=True)
    para_format(title, align=WD_ALIGN_PARAGRAPH.CENTER, after=12, keep_next=True, page_break=True)

    cover = new_style("Cover Text")
    set_font(cover, size=14)
    para_format(cover, align=WD_ALIGN_PARAGRAPH.CENTER, after=4)

    tcap = new_style("Table Caption")
    set_font(tcap, size=11, italic=True)
    para_format(tcap, align=WD_ALIGN_PARAGRAPH.CENTER, before=6, after=4, keep_next=True)
    fcap = new_style("Figure Caption")
    set_font(fcap, size=11, italic=True)
    para_format(fcap, align=WD_ALIGN_PARAGRAPH.CENTER, before=2, after=10)

    cell = new_style("Table Text")
    set_font(cell, size=11)
    para_format(cell, align=WD_ALIGN_PARAGRAPH.LEFT, after=0, line=1.0)

    code = new_style("Code Block")
    set_font(code, name=MONO, size=9)
    para_format(code, align=WD_ALIGN_PARAGRAPH.LEFT, after=0, line=1.0, left=0.1)

    img = new_style("Figure Image")
    para_format(img, align=WD_ALIGN_PARAGRAPH.CENTER, before=6, after=0, keep_next=True, line=1.0)

    bullet = st["List Bullet"]
    set_font(bullet, size=11)
    para_format(bullet, align=WD_ALIGN_PARAGRAPH.JUSTIFY, after=2)
    bullet2 = st["List Bullet 2"]
    set_font(bullet2, size=11)
    para_format(bullet2, align=WD_ALIGN_PARAGRAPH.JUSTIFY, after=2)

    ref = new_style("Reference")
    para_format(ref, align=WD_ALIGN_PARAGRAPH.LEFT, after=8, left=0.4, hanging=0.4)

    for level, indent, bold in ((1, 0.0, True), (2, 0.15, False), (3, 0.3, False)):
        s = st[f"TOC {level}"] if f"TOC {level}" in [x.name for x in st] else new_style(f"TOC {level}")
        set_font(s, size=11, bold=bold)
        para_format(s, align=WD_ALIGN_PARAGRAPH.LEFT, after=4, line=1.0, left=indent)
        s.paragraph_format.tab_stops.add_tab_stop(Inches(PAGE_W), WD_TAB_ALIGNMENT.RIGHT, WD_TAB_LEADER.DOTS)
    tof = st["table of figures"] if "table of figures" in [x.name for x in st] else new_style("table of figures")
    set_font(tof, size=11)
    para_format(tof, align=WD_ALIGN_PARAGRAPH.LEFT, after=6, line=1.0)
    tof.paragraph_format.tab_stops.add_tab_stop(Inches(PAGE_W), WD_TAB_ALIGNMENT.RIGHT, WD_TAB_LEADER.DOTS)


# --------------------------------------------------------------------------- building blocks

INLINE = re.compile(r"(\*\*.+?\*\*|\*.+?\*|`.+?`)")


def add_runs(par, text, *, bold=False, italic=False, size=None, font=None):
    """Add text with **bold**, *italic* and `file name` (italic, as in the reference report)."""
    for part in INLINE.split(text):
        if not part:
            continue
        b, i, f = bold, italic, font
        if part.startswith("**") and part.endswith("**"):
            part, b = part[2:-2], True
        elif part.startswith("`") and part.endswith("`"):
            part, i = part[1:-1], True
        elif part.startswith("*") and part.endswith("*") and len(part) > 2:
            part, i = part[1:-1], not italic
        run = par.add_run(part)
        run.bold = b or None
        run.italic = i or None
        if size:
            run.font.size = Pt(size)
        if f:
            set_font(run, name=f, size=size, color=None)
    return par


class Report:
    def __init__(self):
        self.doc = Document()
        sec = self.doc.sections[0]
        sec.page_width, sec.page_height = Inches(8.5), Inches(11)
        for side in ("left_margin", "right_margin", "top_margin", "bottom_margin"):
            setattr(sec, side, Inches(1))
        setup_styles(self.doc)

    # text
    def p(self, text="", style=None, align=None, after=None, keep_next=False):
        par = self.doc.add_paragraph(style=style)
        add_runs(par, text)
        if align is not None:
            par.alignment = align
        if after is not None:
            par.paragraph_format.space_after = Pt(after)
        if keep_next:
            par.paragraph_format.keep_with_next = True
        return par

    def h1(self, text):
        return self.doc.add_paragraph(text, style="Heading 1")

    def h2(self, text):
        return self.doc.add_paragraph(text, style="Heading 2")

    def h3(self, text):
        return self.doc.add_paragraph(text, style="Heading 3")

    def label(self, text):
        """A bold run-in label line, e.g. "What it does." followed by text."""
        par = self.doc.add_paragraph()
        add_runs(par, text)
        par.paragraph_format.space_after = Pt(2)
        par.paragraph_format.keep_with_next = True
        return par

    def bullets(self, items, level=1):
        for item in items:
            if isinstance(item, (list, tuple)):
                self.bullets(item, level=2)
                continue
            self.p(item, style="List Bullet" if level == 1 else "List Bullet 2")
        self.doc.paragraphs[-1].paragraph_format.space_after = Pt(6)

    def numbered(self, items):
        n = 0
        for item in items:
            if isinstance(item, (list, tuple)):
                self.bullets(item, level=2)
                continue
            n += 1
            par = self.doc.add_paragraph()
            par.paragraph_format.left_indent = Inches(0.5)
            par.paragraph_format.first_line_indent = Inches(-0.25)
            par.paragraph_format.space_after = Pt(2)
            par.paragraph_format.tab_stops.add_tab_stop(Inches(0.5))
            par.add_run(f"{n}.\t")
            add_runs(par, item)
        self.doc.paragraphs[-1].paragraph_format.space_after = Pt(6)

    def code(self, lines):
        for i, line in enumerate(lines):
            par = self.doc.add_paragraph(style="Code Block")
            par.add_run(line if line else " ")
            par.paragraph_format.keep_with_next = i < len(lines) - 1
        self.doc.paragraphs[-1].paragraph_format.space_after = Pt(8)

    # tables and figures
    def table(self, caption, header, rows, widths, align=None):
        self.p(caption, style="Table Caption")
        t = self.doc.add_table(rows=1 + len(rows), cols=len(header))
        t.alignment = WD_TABLE_ALIGNMENT.CENTER
        t.autofit = False
        set_table_borders(t)
        total = sum(widths)
        widths = [w * PAGE_W / total for w in widths]
        for r, values in enumerate([header] + rows):
            row = t.rows[r]
            if r == 0:
                mark_header_row(row)
            else:
                no_split(row)
            for c, value in enumerate(values):
                cell = row.cells[c]
                cell.width = Inches(widths[c])
                par = cell.paragraphs[0]
                par.style = self.doc.styles["Table Text"]
                if align and align[c]:
                    par.alignment = {"r": WD_ALIGN_PARAGRAPH.RIGHT, "c": WD_ALIGN_PARAGRAPH.CENTER}[align[c]]
                add_runs(par, str(value), bold=(r == 0))
                if r == 0:
                    shade(cell, HEADER_FILL)
                set_cell_margins(cell)
        fix_table_grid(t, widths)
        keep_table_together(t)
        spacer = self.doc.add_paragraph()
        spacer.paragraph_format.space_after = Pt(4)
        spacer.paragraph_format.line_spacing = 1.0
        return t

    def figure(self, path, caption, width=PAGE_W, max_height=MAX_FIG_H):
        """Insert a figure no taller than max_height inches, so it fits beside the text around it instead of
        being pushed to the next page and leaving a gap."""
        from PIL import Image

        with Image.open(path) as im:
            w, h = im.size
        width = min(width, max_height * w / h)
        par = self.doc.add_paragraph(style="Figure Image")
        par.add_run().add_picture(str(path), width=Inches(width))
        self.p(caption, style="Figure Caption")

    # fields
    def field(self, instr, placeholder):
        par = self.doc.add_paragraph()
        add_field(par, instr, placeholder)
        return par

    def landscape(self, on: bool):
        sec = self.doc.add_section(WD_SECTION.NEW_PAGE)
        if on:
            sec.orientation = WD_ORIENT.LANDSCAPE
            sec.page_width, sec.page_height = Inches(11), Inches(8.5)
        else:
            sec.orientation = WD_ORIENT.PORTRAIT
            sec.page_width, sec.page_height = Inches(8.5), Inches(11)
        return sec

    def save(self, path):
        settings = self.doc.settings.element
        upd = OxmlElement("w:updateFields")
        upd.set(qn("w:val"), "true")
        settings.append(upd)
        self.doc.core_properties.title = "Final Report - DSDV - THPT Exam Dashboard"
        self.doc.core_properties.author = ""
        self.doc.save(path)


def add_field(par, instr, placeholder):
    def fld(kind):
        el = OxmlElement("w:fldChar")
        el.set(qn("w:fldCharType"), kind)
        if kind == "begin":
            el.set(qn("w:dirty"), "true")
        run = OxmlElement("w:r")
        run.append(el)
        return run

    instr_run = OxmlElement("w:r")
    it = OxmlElement("w:instrText")
    it.set(qn("xml:space"), "preserve")
    it.text = f" {instr} "
    instr_run.append(it)
    par._p.append(fld("begin"))
    par._p.append(instr_run)
    par._p.append(fld("separate"))
    r = par.add_run(placeholder)
    par._p.append(fld("end"))
    return r


def keep_table_together(table):
    """Avoid a table that breaks with one or two rows alone on a page. A short table is kept whole (every row is
    kept with the next one); a longer one may break between rows, as in the reference report, with its header
    repeated, but never leaving its header with one row, or its last row alone."""
    rows = table.rows
    n = len(rows)
    # caption + header + first row never separate, and the last row never sits alone;
    # anything in between may break naturally, so no half-empty page is left behind
    keep = range(n - 1) if n <= KEEP_TABLE_ROWS else sorted({0, n - 2})
    # repeat the header row when a long table continues on the next page
    trPr = rows[0]._tr.get_or_add_trPr()
    hdr = OxmlElement("w:tblHeader"); hdr.set(qn("w:val"), "true"); trPr.append(hdr)
    for i in keep:
        for cell in rows[i].cells:
            for par in cell.paragraphs:
                par.paragraph_format.keep_with_next = True


def fix_table_grid(table, widths):
    """Write the column widths into tblW, tblLayout and tblGrid, which LibreOffice and Word both honour."""
    tbl = table._tbl
    tbl_pr = tbl.tblPr
    tw = OxmlElement("w:tblW")
    tw.set(qn("w:w"), str(int(sum(widths) * 1440)))
    tw.set(qn("w:type"), "dxa")
    old = tbl_pr.find(qn("w:tblW"))
    if old is not None:
        tbl_pr.remove(old)
    tbl_pr.append(tw)
    layout = OxmlElement("w:tblLayout")
    layout.set(qn("w:type"), "fixed")
    tbl_pr.append(layout)
    grid = tbl.tblGrid
    for col, w in zip(grid.findall(qn("w:gridCol")), widths):
        col.set(qn("w:w"), str(int(w * 1440)))


def set_table_borders(table):
    tbl_pr = table._tbl.tblPr
    borders = OxmlElement("w:tblBorders")
    for edge in ("top", "left", "bottom", "right", "insideH", "insideV"):
        el = OxmlElement(f"w:{edge}")
        el.set(qn("w:val"), "single")
        el.set(qn("w:sz"), "6")
        el.set(qn("w:space"), "0")
        el.set(qn("w:color"), "000000")
        borders.append(el)
    tbl_pr.append(borders)


def shade(cell, fill):
    tc_pr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), fill)
    tc_pr.append(shd)


def set_cell_margins(cell, top=40, bottom=40, left=80, right=80):
    tc_pr = cell._tc.get_or_add_tcPr()
    mar = OxmlElement("w:tcMar")
    for side, val in (("top", top), ("bottom", bottom), ("left", left), ("right", right)):
        el = OxmlElement(f"w:{side}")
        el.set(qn("w:w"), str(val))
        el.set(qn("w:type"), "dxa")
        mar.append(el)
    tc_pr.append(mar)


def mark_header_row(row):
    tr_pr = row._tr.get_or_add_trPr()
    el = OxmlElement("w:tblHeader")
    el.set(qn("w:val"), "true")
    tr_pr.append(el)
    no_split(row)


def no_split(row):
    tr_pr = row._tr.get_or_add_trPr()
    el = OxmlElement("w:cantSplit")
    el.set(qn("w:val"), "true")
    tr_pr.append(el)


# --------------------------------------------------------------------------- content

def cover(r: Report):
    for text, bold in (("VIETNAM NATIONAL UNIVERSITY - HO CHI MINH CITY", False),
                       ("INTERNATIONAL UNIVERSITY", False),
                       ("SCHOOL OF COMPUTER SCIENCE AND ENGINEERING", True)):
        par = r.p(style="Cover Text")
        add_runs(par, text, bold=bold)
    logo = r.doc.add_paragraph(style="Figure Image")
    logo.paragraph_format.space_before = Pt(24)
    logo.paragraph_format.space_after = Pt(30)
    logo.add_run().add_picture(str(FIG / "iu_logo.png"), width=Inches(2.35))
    for text in ("DATA SCIENCE AND DATA VISUALIZATION", "PROJECT REPORT",
                 "Vietnam THPT Exam Score Dashboard, 2024–2026"):
        par = r.p(style="Cover Text")
        add_runs(par, text, bold=True)
    par = r.p(style="Cover Text")
    par.paragraph_format.space_before = Pt(10)
    add_runs(par, "GROUP – MEMBER LIST", bold=True)
    t = r.doc.add_table(rows=2, cols=3)
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    t.autofit = False
    set_table_borders(t)
    for i, values in enumerate([("No.", "Full name", "Student ID")] +
                               [("1", AUTHOR_NAME, AUTHOR_ID)]):
        for c, value in enumerate(values):
            cell = t.rows[i].cells[c]
            cell.width = Inches((0.55, 3.25, 1.9)[c])
            par = cell.paragraphs[0]
            par.style = r.doc.styles["Table Text"]
            if c == 0 and i > 0:
                par.alignment = WD_ALIGN_PARAGRAPH.CENTER
            add_runs(par, value, bold=(i == 0))
            if i == 0:
                shade(cell, HEADER_FILL)
            set_cell_margins(cell)
    fix_table_grid(t, [0.55, 3.25, 1.9])


def front_matter(r: Report):
    r.p("Table of Contents", style="Front Title")
    r.field('TOC \\o "1-3" \\h \\z \\u', "Right-click here and choose Update Field to build the table of contents.")
    r.h1("List of Figures")
    r.field('TOC \\h \\z \\t "Figure Caption,1"', "Right-click here and choose Update Field to build the list of figures.")
    r.h1("List of Tables")
    r.field('TOC \\h \\z \\t "Table Caption,1"', "Right-click here and choose Update Field to build the list of tables.")


def chapter1(r: Report):
    r.h1("Chapter 1 – Introduction")
    r.h2("1.1 Background and Motivation")
    r.p("Every summer more than a million Vietnamese students sit the national high-school graduation exam "
        "(*kỳ thi tốt nghiệp THPT*), and its scores also decide university admission. In 2025 the exam changed "
        "in two ways at once. It moved from the 2006 to the 2018 general-education curriculum: candidates now sit "
        "Mathematics, Literature and two electives of their choice instead of fixed subject blocks, and question "
        "formats changed. On 1 July 2025 the country also merged its 63 provinces into 34.")
    r.p("Public discussion of the results relies on a few headline numbers, such as the national mean or the "
        "count of perfect scores. They cannot show how a whole distribution moved, what students chose once "
        "they could choose, or how a province compares. This project fills that gap with an interactive "
        "dashboard built on about 3.4 million candidate-level records from 2024, 2025 and 2026.")
    r.h2("1.2 Research Questions")
    r.numbered(["**Q1 – How did the score distributions change** from the last old-curriculum exam (2024) to the "
                "first two new-curriculum exams (2025, 2026)?",
                "**Q2 – Which electives did candidates choose**, and how did those choices differ between provinces?",
                "**Q3 – How do the provinces compare**, and are provincial rankings stable across measures and years?"])
    r.h2("1.3 Scope")
    r.table("Table 1.1: Project scope", ["Item", "Value"], [
        ["Exam years", "2024 (2006 curriculum), 2025 and 2026 (2018 curriculum)"],
        ["Geography", "34 provinces after the 2025 merger; earlier years re-mapped from the 63 old ones"],
        ["Records", "3,401,604 candidates in total (1,061,605 / 1,131,136 / 1,208,863)"],
        ["Variables", "Scores of up to 13 subjects per year (0–10 scale), elective choices, province code"],
        ["Target users", "Students, parents and teachers; journalists and education researchers"],
    ], [1.6, 4.9])
    r.h2("1.4 Project Overview")
    r.p("The dashboard opens with four key findings, each computed from the data when the page loads. Below "
        "them, one row of filters (year, subject, map measure) controls six linked views: a tile map of the 34 "
        "provinces, score distributions by year, elective combinations, a province ranking, a province profile "
        "and a subject-correlation heatmap. All views share one state, and any view can be shared as a link.")
    r.bullets([f"Source code repository: {REPO}", f"Live dashboard: {SITE}"])


def chapter2(r: Report):
    r.h1("Chapter 2 – Data")
    r.h2("2.1 Data Source and Collection")
    r.p("Candidate-level scores come from the public GitHub repository sdgedfegw/du-lieu-diem-thi (MIT License), "
        "which compiles the score look-up pages published after each exam. We use one file per year.")
    r.p("The script `01_collect_data.py` downloads the three files and checks each against the SHA-256 hash "
        "published in the repository's Git LFS pointer, so a corrupted or changed download stops the pipeline. "
        "The data were collected once; the dashboard only reads the exported aggregates. In 2025 a small number of "
        "candidates re-sat the exam under the old curriculum; they are in a separate file and are excluded by "
        "default.")
    r.table("Table 2.1: Data source parameters", ["Parameter", "Value"], [
        ["Source / repository", "GitHub sdgedfegw/du-lieu-diem-thi, compiled from the public score look-up pages"],
        ["Files", "du_lieu_diem_thi_2024.csv, du-lieu-diem-thi-2025-ct2018.csv, du_lieu_diem_thi_2026.csv"],
        ["Unit of observation", "One candidate per row; one column per subject; 26–27 columns per file"],
        ["Integrity check", "SHA-256 of every file compared with the hash in the repository's Git LFS pointer"],
        ["Licence / attribution", "MIT License; credited in the dashboard footer and in this report"],
    ], [1.7, 4.8])
    r.h2("2.2 Dataset Schema")
    r.p("The raw files have one row per candidate. The cleaning step keeps only the score columns and the "
        "province, and the processing step turns them into aggregate tables. The candidate number (SBD) is used "
        "only to find duplicates and to recover a missing province code; it never leaves the local machine "
        "(`data/raw/` is git-ignored), and a test fails if it appears in any output.")
    r.table("Table 2.2: Dataset schema", ["Column", "Type", "Unit", "Description"], [
        ["sbd", "string", "", "Candidate number; its first two digits are the exam-council (province) code"],
        ["Subject scores (math, literature, physics, …)", "float", "points, 0–10",
         "One column per subject. A blank means the candidate did not sit that subject"],
        ["Foreign-language code", "string", "", "N1 = English, used to separate English from other languages"],
        ["Province code", "int", "", "63 former codes up to 2025, 34 new codes in 2026"],
        ["Output: year, level, code, name", "int / string", "", "One row per year × level (national or province) × place"],
        ["Output: key, n, mean, median, std", "string / int / float", "points",
         "Subject or block, number of candidates who sat it, and summary statistics"],
        ["Output: pct_le1, pct_lt5, pct_ge8, pct_10", "float", "%",
         "Share at or below 1 (failing floor), below 5, 8 or more, and exactly 10"],
    ], [1.9, 1.0, 0.9, 2.7])
    r.h2("2.3 Cleaning and Preprocessing")
    r.p("The cleaning script (`03_clean_merge.py`) processes each year separately and records every count in "
        "`data/clean/cleaning_log.json`. The raw files were first profiled by `02_inspect_raw.py`. Missing scores "
        "are never replaced with zero, and old province codes are mapped to the 34 new provinces so that all three "
        "years can be compared on one map.")
    r.table("Table 2.3: Cleaning checks", ["Check", "Rule", "Rows affected", "Action"], [
        ["Duplicates", "Same candidate number twice", "0 in every year", "Would be dropped (first kept)"],
        ["Blank scores", "Empty cell for a subject", "e.g. Biology 2025: 93.8% blank",
         "Treated as not sat; never counted as 0"],
        ["Non-numeric cells", "Score cannot be read as a number", "0", "Would be set to missing"],
        ["Out-of-range values", "Score outside 0–10; scores stored ×100 rescaled", "0", "Would be rejected or rescaled"],
        ["Missing province", "Province code absent", "0", "Filled from the first two digits of the candidate number"],
        ["Province merger", "Map 63 former codes to 34 new provinces",
         "All rows of 2024 and 2025; 0 unmapped", "Re-aggregated with the official mapping table"],
        ["Old-curriculum re-sitters (2025)", "Separate ct2006 file", "Whole file", "Excluded by default"],
        ["Elective pairs", "Candidate sat exactly two electives", "99.1% (2025), 98.5% (2026)",
         "Others left out of the pair shares only"],
    ], [1.45, 1.85, 1.55, 1.65])
    r.h2("2.4 Aggregation and Statistical Analysis")
    r.p("The processing scripts build the tables that the dashboard and this report use:")
    r.bullets([
        "Summary statistics for every year, subject and place (nation and 34 provinces): number of candidates, "
        "mean, median, standard deviation, and the shares at or below 1, below 5, 8 or more, and exactly 10.",
        "Exact score distributions per year, subject and province, from which the dashboard draws the histograms "
        "and computes the share of candidates in any brushed score range.",
        "Elective combinations: the share of two-elective candidates choosing each pair, per province, for 2025 and 2026.",
        "Robustness statistics (`04_process_stats.py`): Spearman correlations between provincial rankings by "
        "different measures and in different years, 95% confidence intervals of provincial means, and the "
        "Wasserstein-1 distance between distributions.",
        "Correlations between every pair of subjects among candidates who sat both, per year (published only as "
        "one coefficient and count per pair).",
    ])
    r.p("All national and provincial figures are weighted by candidate counts; we never average averages, which "
        "would give Lai Châu the same weight as Hà Nội. Finally, `05_export_dashboard.py` copies the compact JSON "
        "files (about 4 MB in total) that the browser loads directly.")
    r.h2("2.5 Data Limitations")
    r.bullets([
        "**Crawled data, not official statistics.** The scores come from public look-up pages, not from the "
        "Ministry of Education and Training. Totals may differ slightly from official figures, and candidates "
        "whose results were not published are missing.",
        "**Different curricula.** 2024 and 2025–2026 differ in subjects, formats and who sits each elective, so "
        "changes describe distribution shifts, not changes in ability.",
        "**Province merger.** 2024 and 2025 figures are re-aggregated to the 34 new provinces; a merged province "
        "may hide differences between its former parts.",
        "**Elective combinations** use only candidates who sat exactly two electives (98.5–99.1%).",
        "**No information on causes.** The data contain no school, income or teaching variables, so provincial "
        "differences are described, not explained.",
        "**Correlation does not imply causation.** Correlations between subjects also depend on who chose to sit both.",
    ])


def chapter3(r: Report):
    r.h1("Chapter 3 – Visualization Design")
    r.h2("3.1 Design Requirements")
    r.p("The dashboard covers the 34 provinces and the three exam years 2024–2026. It is aimed at a non-expert "
        "who wants to put a score in context, see what changed with the new curriculum and compare their province "
        "with the others.")
    r.table("Table 3.1: Design requirements", ["Requirement", "How the dashboard meets it"], [
        ["The default view answers the three research questions without any click",
         "Four key-finding cards at the top, computed from the data, each with one figure and one sentence; "
         "2026 Mathematics is preselected"],
        ["Overview first, zoom and filter, then details on demand (Shneiderman)",
         "Key findings, then the filter row and six linked views, then tooltips and table views"],
        ["The current selection is always visible and easy to undo",
         "Active selections appear as removable chips, with Reset all; the state is mirrored in the URL"],
        ["Users can tell how each number was computed",
         "An *About the data* section lists every processing rule; notes under each chart state its base"],
        ["Important values do not depend on colour alone",
         "Every chart has a Table button with the exact numbers; rankings print their values; years are labelled in legends"],
    ], [2.6, 3.9])
    r.h2("3.2 Prototypes and Selection")
    r.p("We built a first version, found that its main chart misled, and compared two alternatives for each "
        "contested view before settling on the third layout.")
    r.table("Table 3.2: Prototype comparison", ["Prototype", "Main idea", "Strengths", "Weaknesses"], [
        ["A. Exact-score lines (built)", "One line per year over every exact score, with a geographic map",
         "Shows every score; familiar line chart",
         "Comb-like zigzag: each year uses a different score grid (0.2, 0.25, 0.05), so exact-score percentages "
         "reflect the grid, not the students"],
        ["B. Choropleth and cumulative curves (on paper)",
         "Province shapes coloured by value; cumulative distribution per year",
         "Familiar map; cumulative curves are grid-free",
         "Large mountain provinces dominate visually; reliable 34-province boundaries were not available; "
         "cumulative curves are hard for a general audience"],
        ["C. Tile map and banded columns (selected)",
         "Equal tiles placed roughly by geography; grouped columns over 0.5- or 1-point bands; ranked bars of pairs",
         "Every province has equal weight; bands hold the same number of attainable scores; years compare directly",
         "Tile positions are approximate; exact scores are hidden inside bands"],
    ], [1.35, 1.75, 1.6, 1.8])
    r.h2("3.3 Final Design per Research Question")
    r.p("Table 3.3 pairs each research question with its main view, a supporting view and the key interaction. "
        "The subsections below explain each choice and what the view shows.")
    r.table("Table 3.3: Final design per research question",
            ["Research question", "Main view", "Supporting view", "Key interaction"], [
        ["Q1 – How did the distributions change?", "Score distribution, one colour per year",
         "Province map (share in the brushed range)", "Brush a score range; switch subject or year"],
        ["Q2 – Which electives did candidates choose?", "Ranked bars of elective pairs, 2025 vs 2026",
         "Province map and ranking", "Click a pair to map where it was chosen"],
        ["Q3 – How do provinces compare?", "Province ranking", "Tile map, province profile",
         "Switch measure; click a tile or bar to select the province"],
    ], [1.7, 1.6, 1.6, 1.6])

    r.h3("3.3.1 Q1 – How Did the Distributions Change? Score Distribution Chart")
    r.p("Grouped columns show the share of candidates in each score band, one colour per year, with a dashed "
        "line at each year's mean (the value is written in the legend so that labels never collide). Bands of 0.5 "
        "points hold the same number of attainable scores for every score grid except 0.2; subjects that use the "
        "0.2 grid in any year get 1-point bands.")
    r.p("Table 3.4 shows the national mean of every subject that the dashboard covers (points, 0–10).")
    r.table("Table 3.4: National mean score per subject, 2024–2026 (points)", ["Subject", "2024", "2025", "2026"], [
        ["Mathematics", "6.45", "4.78", "5.65"],
        ["Literature", "7.23", "7.00", "6.50"],
        ["English", "5.51", "5.38", "5.07"],
        ["Physics", "6.67", "6.99", "5.56"],
        ["Chemistry", "6.68", "6.06", "6.28"],
        ["Biology", "6.28", "5.78", "5.84"],
        ["History", "6.57", "6.52", "6.19"],
        ["Geography", "7.19", "6.63", "5.10"],
        ["Civic education", "8.16", "–", "–"],
        ["Economics and law", "–", "7.69", "5.02"],
        ["Informatics", "–", "6.78", "6.07"],
    ], [2.6, 1.3, 1.3, 1.3], align=[None, "c", "c", "c"])
    r.p("Mathematics fell most in the first new-curriculum exam and partly recovered in 2026. Several electives "
        "moved by more than a point between 2025 and 2026, which is larger than any provincial difference "
        "(Section 6.1).")
    r.figure(FIG / "fig2_score_distribution.png",
             "Figure 3.1: Mathematics score distribution by year, share of candidates in each 1-point band")

    r.h3("3.3.2 Q2 – Which Electives Did Candidates Choose? Elective Bars and Map")
    r.p("With about 36 possible pairs, a Sankey diagram or a 9 × 9 matrix would be mostly empty, so the view "
        "ranks the ten most common pairs as horizontal grouped bars, 2025 next to 2026. Clicking a pair recolours "
        "the map and re-sorts the ranking by the share of candidates choosing it.")
    r.p("Table 3.5 gives the national shares (percentage of candidates who sat exactly two electives).")
    r.table("Table 3.5: Most common pairs of electives, 2025 and 2026 (%)", ["Pair of electives", "2025", "2026"], [
        ["History + Geography", "26.3", "22.9"],
        ["Physics + Chemistry", "14.3", "14.5"],
        ["Foreign language + Physics", "13.1", "11.9"],
        ["History + Economics and law", "6.0", "10.0"],
        ["Geography + Economics and law", "9.7", "8.6"],
        ["Foreign language + History", "6.4", "7.4"],
        ["Chemistry + Biology", "4.0", "3.9"],
        ["Foreign language + Geography", "4.9", "3.8"],
    ], [3.4, 1.55, 1.55], align=[None, "c", "c"])
    r.p("History + Geography leads in both years, but its share fell by 3.4 points as History + Economics and "
        "law grew.")
    r.figure(FIG / "fig3_elective_combinations.png",
             "Figure 3.2: The ten most common pairs of electives in 2026, compared with 2025")
    r.figure(FIG / "fig4_map_physics_chemistry.png",
             "Figure 3.3: Tile map and ranking of the share choosing Physics + Chemistry, 2026", width=5.6)

    r.h3("3.3.3 Q3 – How Do the Provinces Compare? Tile Map and Ranking")
    r.p("The ranking is the main view because bar length gives an exact order, which a map cannot. Labels are "
        "printed only for the top, the bottom and the selected province, with a national reference line. A note "
        "under the chart reports how stable the order is across measures and years, and the tooltip gives each "
        "province's rank and 95% confidence interval.")
    r.p("Table 3.6 lists the five highest and five lowest provinces in Mathematics in 2026.")
    r.table("Table 3.6: Provinces with the highest and lowest Mathematics mean, 2026",
            ["Rank", "Province", "Candidates", "Mean", "Below 5", "8 or more"], [
        ["1", "Ninh Bình", "47,818", "6.26", "25.7%", "24.8%"],
        ["2", "Hồ Chí Minh City", "138,465", "6.19", "24.8%", "19.7%"],
        ["3", "Hà Nội", "125,070", "6.16", "28.1%", "24.1%"],
        ["4", "Hải Phòng", "56,499", "6.01", "30.0%", "20.6%"],
        ["5", "Hưng Yên", "42,860", "5.99", "30.4%", "20.1%"],
        ["30", "Lạng Sơn", "9,788", "4.80", "57.7%", "7.0%"],
        ["31", "Cao Bằng", "5,324", "4.76", "59.6%", "7.2%"],
        ["32", "Lai Châu", "4,497", "4.72", "59.4%", "5.6%"],
        ["33", "Điện Biên", "7,467", "4.46", "66.8%", "5.0%"],
        ["34", "Sơn La", "13,449", "4.25", "71.6%", "4.9%"],
    ], [0.6, 1.9, 1.1, 0.8, 1.0, 1.1], align=["c", None, "r", "c", "c", "c"])
    r.p("The national mean was 5.65. The ranking and the map share one measure menu (mean, median, difference "
        "from the national mean, share of 8 or more, share below 5, share at or below 1, candidates, and an "
        "*unusual distribution* score), so the two never disagree.")
    r.figure(FIG / "fig5_ranking_math.png",
             "Figure 3.4: Provinces ranked by mean Mathematics score, 2026, with the robustness note", width=5.6)

    r.h2("3.4 Colour Scale and Thresholds")
    r.p("Colour has three separate roles, and each role keeps its own palette.")
    r.table("Table 3.7: Colour scales", ["Role", "Colours", "Hex"], [
        ["Years (categorical)", "Teal 2024, orange 2025, blue 2026", "#00B894, #F47230, #257DE0"],
        ["Magnitude (sequential)", "Light blue to dark blue, seven steps", "#CCE3FD … #0E3D7E"],
        ["Difference from the national mean (diverging)", "Red – neutral grey – blue", "#A32B2C … #EFEFEF … #0E3D7E"],
        ["Subject correlation (diverging)", "Same red – grey – blue ramp, centred on 0", "as above"],
    ], [2.2, 2.3, 2.0])
    r.p("Two score thresholds appear across the dashboard: 5 points, below which a score is commonly considered "
        "weak, and 8 points, a common bar for competitive university programmes. The failing floor of 1 point is "
        "also available as a map measure.")
    r.p("The year colours were checked with a palette validator for separation under common colour-vision "
        "deficiencies. Two of them are lighter than ideal against white, so every use is paired with a legend "
        "label, and every chart has a table view. We avoided rainbow scales, and text never takes a series colour.")

    r.h2("3.5 Layout and Information Hierarchy")
    r.p("The page follows a *martini-glass* structure in three levels.")
    r.numbered([
        "Four key-finding cards state the main results. Selecting a card sets up the views below to show it.",
        "One row of filters (year, subject, map measure) stays visible while scrolling, above six linked views: "
        "the map and the ranking side by side, then the score distribution, elective combinations, province "
        "profile and subject correlations.",
        "Details come on demand through tooltips, the Table button on every chart and the *About the data* notes.",
    ])
    r.p("Views share one state, so selecting a province or a year updates the others. Hover only highlights, "
        "while click changes the selection, which keeps charts from jumping as the pointer moves.")
    r.figure(FIG / "fig1_overview.png",
             "Figure 3.5: The top of the dashboard: key findings, filters and the first row of views", width=5.8)
    r.figure(FIG / "fig6_correlations.png",
             "Figure 3.6: Correlation between every pair of subjects, 2026", width=4.6)


def chapter4(r: Report):
    r.h1("Chapter 4 – Interactive Features")
    r.h2("4.1 Interaction Framework")
    r.p("The dashboard is built to answer three main questions:")
    r.bullets([
        "**How did the distributions change?** Scores are compared as whole distributions across the three "
        "exam years, not as a single mean.",
        "**Which electives did candidates choose?** The pairs of electives chosen in 2025 and 2026, nationally "
        "and in each province.",
        "**How do the provinces compare?** All 34 provinces on one consistent map and ranking for every year.",
    ])
    r.p("Every feature is justified by one of these questions. We classify features with the interaction "
        "taxonomy of Yi et al. (2007), which names seven user intents: **Select** (mark an item of interest), "
        "**Explore** (move to another subset), **Reconfigure** (rearrange the same data), **Encode** (change the "
        "visual representation), **Abstract/Elaborate** (see less or more detail), **Filter** (show only data "
        "meeting a condition) and **Connect** (highlight related items across views).")
    r.p("The layout follows Shneiderman's (1996) mantra: overview first, zoom and filter, then details on demand. "
        "The key-finding cards give the overview; the filter row and the linked views let the user zoom and "
        "filter; tooltips and table views give details on demand.")
    r.p("We added three project rules:")
    r.bullets([
        "**The default state tells the story.** With no clicks, the page already shows the four key findings "
        "and 2026 Mathematics on the map and ranking.",
        "**Hover highlights, click selects.** Hovering never changes data; it only links the same province in "
        "the map and the ranking. Clicking creates a persistent selection, which always appears as a removable chip.",
        "**Every selection can be undone in one click**, through its chip, by clicking it again, or with Reset all.",
    ])
    r.h2("4.2 Feature Inventory")
    r.table("Table 4.1: Feature inventory", ["ID", "Feature", "Research question", "Intent", "Priority", "Status"], [
        ["F1", "Year buttons, subject menu and map-measure menu", "All", "Filter, Reconfigure", "Must", "Done"],
        ["F2", "Tile map of the 34 provinces", "Q2, Q3", "Select, Connect", "Must", "Done"],
        ["F3", "Score distribution with score-range brush", "Q1", "Filter, Connect", "Must", "Done"],
        ["F4", "Elective-combination bars, click to map", "Q2", "Select, Filter, Connect", "Must", "Done"],
        ["F5", "Province ranking with robustness note", "Q3", "Select, Connect, Elaborate", "Must", "Done"],
        ["F6", "Province profile (dumbbell chart)", "Q3", "Elaborate", "Should", "Done"],
        ["F7", "Key-finding cards that set up the views", "All", "Abstract, Select", "Must", "Done"],
        ["F8", "Filter chips, Reset all and shareable URL", "All", "Filter (state)", "Must", "Done"],
        ["F9", "Tooltips and Table button on every chart", "All", "Elaborate", "Must", "Done"],
        ["F10", "Subject-correlation heatmap", "Extra", "Select, Reconfigure", "Added", "Done"],
        ["F11", "Unusual-distribution map measure", "Q3", "Reconfigure", "Added", "Done"],
        ["F12", "Geographic choropleth of province shapes", "Q3", "Encode", "Optional", "Dropped"],
        ["F13", "Keyboard alternative to brushing a score range", "Q1", "Filter", "Optional", "Not done"],
    ], [0.45, 2.3, 0.95, 1.35, 0.75, 0.7])
    r.p("Why F12 and F13 were not built.")
    r.bullets([
        "F12 (choropleth): reliable boundary files for the new 34 provinces were not available, and a choropleth "
        "lets large, thinly populated mountain provinces dominate visually. The tile map gives every province the "
        "same weight.",
        "F13 (keyboard brushing): tiles, bars, pairs and correlation cells can all be selected with the keyboard, "
        "but the score-range brush still needs a pointer. This remains future work.",
    ])
    r.p("Why F10 and F11 were added. Both came from reviewing public Kaggle notebooks on Vietnamese exam scores "
        "(ideas only, no code reused).")
    r.bullets([
        "F10: a notebook's correlation heatmap and scatter plots of Mathematics against other subjects suggested "
        "showing how subjects go together, which revealed the selection effect in Section 6.4.",
        "F11: a notebook spotted an abnormal spike in one province's Mathematics scores in 2018; we turned this "
        "idea into a measure that scores every province, so outliers can be found for any subject and year.",
    ])
    r.h2("4.3 Feature Details")
    details = [
        ("F1 – Year buttons, subject menu and map measure",
         "Three year buttons (2024, 2025, 2026), a subject menu and a measure menu sit in one filter row that stays "
         "visible while scrolling. Subjects not sat in a year are marked \"(not in …)\" instead of being hidden.",
         "Every question depends on the year and the subject, so one shared control keeps all views on the same "
         "slice of data.",
         ["The measure menu drives both the map and the ranking, so they always show the same number.",
          "An invalid combination, such as an elective pair in 2024, shows an explanatory message instead of an "
          "empty chart."]),
        ("F2 – Tile map of the 34 provinces",
         "Each province is an equal square placed roughly by geography and coloured by the current measure: a "
         "sequential blue scale for magnitudes, or a diverging red–grey–blue scale for the difference from the "
         "national mean. Hover highlights the province in the ranking; click selects it.",
         "The map shows regional patterns, for example that the northern mountain provinces cluster at the bottom "
         "in Mathematics, which a sorted list cannot show.",
         ["Tiles instead of province shapes give every province the same visual weight (Table 3.2).",
          "Tiles carry an abbreviation and can be reached with the keyboard (Enter or Space selects)."]),
        ("F3 – Score distribution with score-range brush",
         "Grouped columns show the share of candidates in each score band for every year, with a dashed mean line "
         "per year. Dragging across the chart brushes a score range; the map and the ranking then show the share of "
         "candidates in that range in every province.",
         "Q1 is about whole distributions, and the brush turns a distribution question (\"how many scored 8 or "
         "more?\") into a provincial one.",
         ["Bands of equal numbers of attainable scores avoid the comb effect of the first prototype.",
          "A brushed range replaces a selected elective pair on the map, so only one condition colours it at a time."]),
        ("F4 – Elective-combination bars",
         "Horizontal grouped bars rank the ten most common pairs of electives in 2025 and 2026. Clicking a pair "
         "recolours the map and re-sorts the ranking by the share choosing it; clicking again clears it.",
         "Q2 asks both what was chosen and where, and the click answers the second part.",
         ["Shares are computed only among candidates who sat exactly two electives (Section 2.3)."]),
        ("F5 – Province ranking with robustness note",
         "Horizontal bars sort the 34 provinces by the current measure, with a national reference line. The note "
         "under the chart reports how strongly the order agrees with other measures and with other years "
         "(Spearman ρ), and warns when an elective ranking is compared across the curriculum change.",
         "Q3 asks whether the ranking is stable, so the answer is shown next to the ranking itself.",
         ["Labels only for the top, the bottom and the selected province keep the chart readable.",
          "The tooltip gives the rank and the 95% confidence interval of the provincial mean."]),
        ("F6 – Province profile",
         "A dumbbell chart compares the selected province with the national mean in every subject of the selected "
         "year, with the difference labelled.",
         "After finding a province on the map, a user wants to know whether it is strong or weak across subjects.",
         []),
        ("F7 – Key-finding cards",
         "Four cards state the largest fall in a mean score, the largest fall in candidates, the most common pair "
         "of electives and the provincial gap in Mathematics. Every number is computed from the data at load time; "
         "selecting a card sets the year, subject, measure or pair that shows it.",
         "They give the headline at a glance and act as guided entry points into the free exploration below.",
         ["No number on the cards is typed by hand, so they cannot drift from the data."]),
        ("F8 – Filter chips, Reset all and shareable URL",
         "Every active selection (province, score range, elective pair) shows as a removable chip. Reset all "
         "returns to the default state. The full state is written to the URL query string, for example "
         "?year=2025&subject=physics&province=1, and opening the link restores the view.",
         "The most common failure in linked dashboards is not knowing why a chart looks the way it does; visible "
         "state removes that, and links let us cite exact views.",
         ["Invalid values in a URL fall back to the defaults instead of breaking the page."]),
        ("F9 – Tooltips and table views",
         "Every mark has a tooltip that repeats the year and subject. Every chart has a Table button that shows the "
         "same numbers as an accessible table.",
         "Table views serve screen-reader users and anyone who needs exact values.",
         []),
        ("F10 – Subject-correlation heatmap (added)",
         "A lower-triangle heatmap shows the Pearson correlation between every pair of subjects among candidates "
         "who sat both, on a diverging scale centred on 0. Cells based on fewer than 500 candidates are left empty. "
         "Selecting a cell switches the dashboard to that subject.",
         "It explains why some subjects behave differently after 2025: who sits both subjects changed.",
         []),
        ("F11 – Unusual-distribution measure (added)",
         "A map measure that scores every province by the Wasserstein-1 distance, in score points, between its "
         "score distribution and the national one.",
         "It finds provinces whose whole distribution differs from the rest, for any subject and year, without "
         "inspecting 34 histograms one by one (Section 6.4).",
         []),
    ]
    for title, what, why, decisions in details:
        r.label(f"**{title}**")
        r.p(f"**What it does.** {what}")
        r.p(f"**Why.** {why}")
        if decisions:
            r.label("**Design decisions.**")
            r.bullets(decisions)
    r.h2("4.4 Coordinated Views")
    r.table("Table 4.2: Coordinated views", ["User action", "Views that respond"], [
        ["Change the year, subject or measure (F1)", "All views and the key-finding highlight; URL"],
        ["Click a map tile or ranking bar (F2, F5)", "Map and ranking highlight, province profile; province chip; URL"],
        ["Brush a score range (F3)", "Map and ranking show the share in the range; range chip; URL"],
        ["Click an elective pair (F4)", "Map and ranking show the share choosing the pair; pair chip; URL"],
        ["Select a key-finding card (F7)", "Year, subject, measure or pair set for every view"],
        ["Select a correlation cell (F10)", "Subject changes in every view"],
        ["Hover a province", "Linked highlight in the map and the ranking (no filtering)"],
        ["Remove a chip or Reset all (F8)", "All views return to the remaining or default state; URL"],
    ], [2.9, 3.6])


def chapter5(r: Report):
    r.h1("Chapter 5 – Implementation")
    r.h2("5.1 Architecture and Project Structure")
    r.p("The system has two parts connected only by JSON files.")
    r.bullets([
        "**Offline Python pipeline.** Five numbered scripts share one `config.py` and are run in order. They "
        "download, inspect, clean, aggregate and export the data, and `verify.py` checks the result. The live page "
        "never reads candidate-level data.",
        "**Static web dashboard.** HTML, CSS and JavaScript modules with D3 v7, no build step and no server code. "
        "The page loads about 4 MB of aggregated JSON.",
    ])
    r.code([
        "├── index.html                single page: key findings, filters, six views",
        "├── front/",
        "│   ├── assets/               province-tiles-34.json (tile positions)",
        "│   ├── css/                  base, layout, charts, story, components",
        "│   └── js/",
        "│       ├── main.js           entry point",
        "│       ├── config.js         data folder, year colours, ramps, measures",
        "│       ├── state.js          shared state, publish-subscribe, URL sync",
        "│       ├── data.js           JSON loading and lookups",
        "│       ├── app/              controls, filters, figures, tooltip, render",
        "│       └── charts/           overview, map, histogram, choices, rank,",
        "│                             detail, corr, shared",
        "├── scripts/                  config.py + 01...05 pipeline, verify.py",
        "├── data/{raw,clean,processed,dashboard}/",
        "├── docs/                     inspection, cleaning, statistics, figures",
        "└── tests/test_pipeline.py    13 pipeline and output tests",
    ])
    r.p("Figure 5.1, at the end of this chapter, shows how the pipeline stages and the dashboard fit together.")
    r.h2("5.2 Technology Stack")
    r.table("Table 5.1: Technology stack", ["Layer", "Technology", "Version", "Why chosen"], [
        ["Data collection", "Python requests; Git LFS pointers for SHA-256", "requests ≥ 2.31",
         "Downloads the three files and verifies them without a GitHub account"],
        ["Data processing", "Python, pandas, NumPy", "Python 3, pandas 2.2, NumPy 2",
         "Group-by aggregation over 3.4 million rows in about one and a half minutes"],
        ["Data processing", "tabulate", "≥ 0.9", "Writes the Markdown tables in the docs/ reports"],
        ["Visualization", "D3.js", "v7", "Scales, axes, brushing and data joins with full control over linking"],
        ["Frontend", "HTML5, CSS3, JavaScript ES modules", "—",
         "Static site: runs from any web server or GitHub Pages, no build step"],
        ["Testing", "pytest", "≥ 8.0", "Runs steps 03–05 on synthetic data and checks the exported files"],
        ["Testing", f"Manual browser testing ({BLANK}) at desktop and mobile widths", "—",
         "Interaction behaviour is easier to check by hand than to unit-test"],
        ["Deployment", "GitHub Actions, GitHub Pages", "—", "Publishes the site on every push to main"],
        ["Tooling", f"Git and GitHub; Claude (Anthropic) as coding and writing assistant (see Table 8.2); {BLANK}",
         "—", "Version control; drafting of code and text under the author's direction"],
    ], [1.15, 2.05, 1.2, 2.1])
    r.h2("5.3 Key Processing Logic")
    r.numbered([
        "**Download and integrity check** (`01_collect_data.py`)",
        ["The three files are downloaded once and compared with the SHA-256 hash in the repository's Git LFS "
         "pointer; a mismatch stops the pipeline."],
        "**Profiling** (`02_inspect_raw.py`)",
        ["For each file and subject: candidates, blank share, non-numeric cells, out-of-range values, minimum, "
         "maximum and score grid step. Counts only; no personal value is shown."],
        "**Cleaning, province mapping and aggregation** (`03_clean_merge.py`)",
        ["Blank scores mean *did not sit* and are never counted as 0.",
         "Scores outside 0–10 are rejected and scores stored ×100 are rescaled.",
         "Duplicate candidate numbers are dropped; a missing province is filled from the candidate number.",
         "The 63 former province codes are mapped to the 34 new provinces with a mapping table.",
         "Summary statistics, exact distributions and elective pairs are computed per year, place and subject, "
         "weighted by candidate counts."],
        "**Robustness and correlations** (`04_process_stats.py`)",
        ["Spearman correlations between rankings by different measures and years; ranks are compared on "
         "standardised scores so that a harder exam does not move every province.",
         "95% confidence intervals of provincial means; Wasserstein-1 distances between distributions.",
         "Pearson correlations between subjects among candidates who sat both."],
        "**Export** (`05_export_dashboard.py`)",
        ["Only the files the dashboard needs are copied to `data/dashboard/`."],
        "**Verification** (`verify.py`)",
        ["Re-checks the exported files independently of the code that produced them (Section 7.1)."],
    ])
    r.h2("5.4 Interaction Implementation")
    r.bullets([
        "**Shared state and publish–subscribe.** `state.js` holds one state object (year, subject, measure, "
        "province, score range, elective pair, active finding). `setState()` applies a change, writes the URL and "
        "notifies every view; each figure module exposes one `render()` function that reads the state and never "
        "calls another figure directly.",
        "**URL as state.** Every non-default field is written to the query string with `history.replaceState`. At "
        "start-up `readUrl()` validates each value (known year, subject, measure, province and pair) and falls back "
        "to the defaults.",
        "**Hover linking.** Hover is transient and kept outside the state: `setHover()` notifies the map and the "
        "ranking, which highlight the same province; it never changes the data shown.",
        "**Brushing.** The score-range brush uses `d3.brushX`; the selected range is snapped to the band edges, "
        "clamped to 0–10 and stored in the state.",
        "**Computed findings.** `buildFindings()` derives the four key findings from the loaded data, so the "
        "cards update automatically if the data are rebuilt.",
        "**Accessibility.** Tiles, bars, pairs and correlation cells have `tabindex`, `role=\"button\"` and Enter/"
        "Space handlers; every chart has a table view; reduced motion is respected.",
    ])
    r.h2("5.5 Running the Project")
    r.p("Requirements: Python 3.11 or later and a modern browser.")
    r.p("Dashboard only (the exported data is in the repository):")
    r.code([
        f"git clone {REPO}.git",
        "cd vietnam-thpt-exam-dashboard",
        "python -m http.server 8000 --bind 127.0.0.1",
        "# open http://127.0.0.1:8000/",
    ])
    r.p("Opening `index.html` directly (file://) does not work, because browsers block `fetch()` of local files.")
    r.p("Rebuilding the data from the source files:")
    r.code([
        "pip install -r requirements.txt",
        "python scripts/01_collect_data.py      # downloads and checks the three files",
        "python scripts/02_inspect_raw.py",
        "python scripts/03_clean_merge.py",
        "python scripts/04_process_stats.py",
        "python scripts/05_export_dashboard.py",
        "python scripts/verify.py               # 0 FAIL expected",
        "python -m pytest -q tests              # 13 tests",
    ])
    r.p("All settings (years, file names, subjects, score thresholds, folders) live in `scripts/config.py`.")
    r.landscape(True)
    r.figure(FIG / "fig7_pipeline_flowchart.png", "Figure 5.1: Data pipeline, cross-functional flowchart", width=9.0)
    r.landscape(False)


def chapter6(r: Report):
    r.h1("Chapter 6 – Findings")
    r.p("The first exam under the 2018 curriculum shifted score distributions sharply, most of all in Mathematics, "
        "and the freedom to choose electives concentrated candidates on History + Geography, with strong regional "
        "differences. Provincial differences in the core subjects survived the change almost unchanged. The "
        "sections below give the evidence for each point, using candidate-level data from 2024, 2025 and 2026. "
        "Descriptive figures are exact for this dataset; explanations of *why* are interpretations.")
    r.h2("6.1 Q1 – How Did the Score Distributions Change?")
    r.p("Table 3.4 and Figure 3.1 already give the national means. For Mathematics, the main point is how much "
        "of the distribution moved: the share of scores below 5 went from 17.5% in 2024 to 56.4% in 2025 and back "
        "to 38.0% in 2026, and the share of 8 or more from 19.0% to 5.5% to 15.6%. Measured as the distance between "
        "whole distributions (Wasserstein-1), Mathematics moved 1.67 points from 2024 to 2025, the largest shift of "
        "any subject sat under both curricula.")
    r.p("Within the new curriculum, exam difficulty moves more than provinces do. From 2025 to 2026 Economics and "
        "law fell from 7.69 to 5.02 (share of 8 or more: 49.1% to 1.2%), Geography from 6.63 to 5.10 and Physics "
        "from 6.99 to 5.56. Such country-wide swings in one year are far larger than any provincial difference, "
        "which suggests that exam difficulty varied considerably between years.")
    r.p("**Answer to Q1:** the new curriculum shifted Mathematics scores down sharply in 2025, with a partial "
        "recovery in 2026. This reflects a new exam format and new content, so it does not show that students "
        "became weaker; comparing raw scores across years is unreliable, while comparisons within a year or on "
        "standardised scores are safer.")
    r.h2("6.2 Q2 – Which Electives Did Candidates Choose?")
    r.p("Under the old curriculum, candidates sat fixed blocks. In 2024, 342,378 candidates sat Biology; in 2025 "
        "only 69,895 chose it (−80%), and 68,923 in 2026. Physics, by contrast, held steady (345,615 → 347,599 → "
        "385,930). Foreign language went from 912,705 candidates, when it was compulsory, to 357,723 when it "
        "became an elective. Table 3.5 shows that History + Geography was the most common pair in both years.")
    r.p("Choices differ strongly between provinces. In 2026 Physics + Chemistry was chosen by 24.5% of candidates "
        "in Ninh Bình but only 5.8% in Sơn La. History + Geography ranged from 12.4% (Huế) to 39.8% (Điện Biên); "
        "the six provinces choosing it most are all in the north and north-central region (34–40%). The big cities "
        "lead instead on Foreign language + Physics (Hồ Chí Minh City 23.9%, Hà Nội 16.8%, Đà Nẵng 15.2%), while "
        "the four provinces choosing it least are all in the northern mountains (2.4–4.4%).")
    r.p("**Answer to Q2:** once electives became a choice, Biology lost four in five candidates and History + "
        "Geography became the most common pair. The counts are certain; reading them as a preference for lighter or "
        "social-science subjects is plausible but not tested here.")
    r.h2("6.3 Q3 – How Do the Provinces Compare?")
    r.p("Table 3.6 ranks the provinces in Mathematics. The gap between the highest and the lowest provincial mean "
        "was 2.0 points in 2024 (Ninh Bình 7.10, Cao Bằng 5.10), 1.78 in 2025 (Ninh Bình 5.41, Sơn La 3.63) and "
        "2.02 in 2026 (Ninh Bình 6.26, Sơn La 4.25). Ninh Bình ranked first in all three years.")
    r.p("The ranking is robust. In 2026, ranking provinces by the mean agrees with ranking by the median "
        "(ρ = 0.99), by the share below 5 (ρ = 0.99) and by the share of 8 or more (ρ = 0.94). Across years, on "
        "standardised scores, the order has ρ = 0.93 from 2024 to 2025 and ρ = 0.98 from 2025 to 2026, and no "
        "province moved more than 9 places. The 95% confidence interval of a provincial Mathematics mean is at "
        "most about ±0.05 points, far smaller than the differences between provinces.")
    r.p("Electives are different. For subjects that lost many candidates, rankings were reshuffled between 2024 "
        "and 2025: English ρ = 0.44, Chemistry ρ = 0.51, Biology ρ = −0.21 (Hà Nội rose 29 places in Biology; "
        "Tuyên Quang fell 32). Within the new curriculum the same subjects were stable again (Biology ρ = 0.91, "
        "Chemistry ρ = 0.88). The likely explanation is selection: the students who chose an elective were a "
        "different group, and that group differed from province to province.")
    r.p("**Answer to Q3:** provincial differences in Mathematics are large (about two points) and stable across "
        "measures and years, so they are real differences in this data. Provincial rankings for electives should not "
        "be compared across the curriculum change; the dashboard warns under the ranking when this applies. The "
        "data describe provinces, not schools or students, and say nothing about causes.")
    r.h2("6.4 Other Observations")
    r.bullets([
        "**Related subjects move together much more closely under the new curriculum.** Among candidates who sat "
        "both subjects, the correlation between Physics and Chemistry rose from r = 0.39 in 2024 to 0.75 in 2025 "
        "(0.74 in 2026), and between Mathematics and Biology from 0.30 to 0.74 (0.76). Mathematics and Foreign "
        "language went the other way (0.57 → 0.48). The rise is most likely driven by who sits both subjects: from "
        "2025 those who sit Mathematics and Biology are a small, self-selected group of about 69,000 (Figure 3.6).",
        "**One province stands out in Literature: Vĩnh Long, 2026.** It has the most unusual distribution of any "
        "subject and year (distance 1.50 points): mean 5.00 against 6.50 nationally, 40.2% below 5 (national "
        "11.1%) and only 0.15% at 8 or more (national 13.6%). In other subjects it is within the usual range. "
        "Literature is marked by provincial boards, so stricter marking is a plausible explanation, but a data "
        "problem in the crawled records cannot be ruled out. We report it as an anomaly to check against official "
        "provincial results, not as a conclusion.",
    ])


def chapter7(r: Report):
    r.h1("Chapter 7 – Evaluation")
    r.h2("7.1 Data Accuracy Checks")
    r.table("Table 7.1: Data accuracy checks", ["Check", "Method", "Result"], [
        ["Integrity of the source files", "Compared the SHA-256 of each downloaded file with the hash in the "
         "repository's Git LFS pointer", "Pass. All three files match"],
        ["Valid ranges", "`verify.py` tests every exported value against its valid range (scores 0–10, shares "
         "0–100%)", "Pass. No value outside its range"],
        ["Provinces add up to the nation", "For every year and subject, summed the 34 provincial counts and "
         "computed the count-weighted provincial mean", "Pass. Counts equal the national count; means equal the "
         "national mean"],
        ["Province merger", "Re-merged the 63 former provinces independently and compared with the 34-province "
         "figures", "Pass"],
        ["Distributions and shares", "Checked that every score distribution adds up to its candidate count and "
         "that elective shares add up to 100%", "Pass"],
        ["Privacy", "Searched every exported file for candidate numbers, names and dates of birth",
         "Pass. None found"],
        ["Plausibility of the mapping", "Ratio of 2026 to 2025 candidates per province",
         "Between 1.01 and 1.10 for all 34 provinces (national 1.06); no outliers"],
        ["Independent count", "Compared our 2026 total (1,208,863) with an independent crawl (1,200,202)",
         "Within 0.7%"],
        ["Official figures, Mathematics 2024", f"Candidates: official {BLANK}, ours 1,045,613; mean: official "
         f"{BLANK}, ours 6.45 (source: {BLANK})", BLANK],
        ["Official figures, Mathematics 2025", f"Candidates: official {BLANK}, ours 1,126,172; mean: official "
         f"{BLANK}, ours 4.78 (source: {BLANK})", BLANK],
        ["Official figures, Mathematics 2026", f"Candidates: official {BLANK}, ours 1,192,437; mean: official "
         f"{BLANK}, ours 5.65 (source: {BLANK})", BLANK],
        ["Key-finding cards", "Checked each number computed in the browser against `summary.csv` and "
         "`choices.csv`", "Pass. All four match"],
        ["Automated tests", "Ran the project test suite with pytest (steps 03–05 on synthetic data, tampering "
         "with one provincial count, personal fields)", "Pass. 13 of 13 tests passed"],
        ["Functional testing", "Tested every interaction at 1400 px and 800 px wide and in a 375 px mobile view, "
         "including restoring views from URLs", "Pass. No console errors"],
        ["Overall result of `verify.py`", "Run on the real data", f"{BLANK} FAIL, {BLANK} PASS, {BLANK} WARN"],
    ], [1.6, 3.0, 1.9])
    r.h2("7.2 Known Limitations")
    r.table("Table 7.2: Known limitations", ["Limitation", "Cause", "Impact on users"], [
        ["Totals may differ from official statistics", "The scores come from crawled public look-up pages, not "
         "from the Ministry", "Small differences in counts and means; unpublished candidates are missing"],
        ["2024 is not directly comparable with 2025–2026", "Different curricula, subjects, formats and electives",
         "Changes show distribution shifts, not changes in ability"],
        ["Elective rankings change across the curriculum change", "Different students chose each elective after 2025",
         "Provincial elective rankings cannot be compared between 2024 and 2025"],
        ["Merged provinces hide their former parts", "2024 and 2025 are re-aggregated to the 34 new provinces",
         "Differences within a merged province are not visible"],
        ["Tile positions are approximate", "Equal squares replace province shapes", "Neighbourhood is only roughly "
         "geographic; users may need the province name"],
        ["Confidence intervals are somewhat too narrow", "They assume independent scores; candidates in one school "
         "are not independent", "Even doubled, the intervals stay much smaller than the provincial differences"],
        ["No keyboard alternative to the score-range brush", "The brush needs a pointer",
         "Keyboard-only users cannot select a score range"],
        ["Subject names are in English", "The whole project is written in English",
         "Vietnamese readers may need to translate subject names"],
        ["The page is long on mobile", "Six views are stacked on narrow screens", "Users scroll more on phones"],
        ["Correlation does not show cause", "Who sits both subjects changed in 2025",
         "The heatmap cannot say why subjects move together"],
    ], [2.0, 2.3, 2.2])


def chapter8(r: Report):
    r.h1("Chapter 8 – Conclusion")
    r.h2("8.1 Project Summary")
    r.p("This project is a web dashboard for exploring Vietnam's high-school graduation exam before and after the "
        "2018 curriculum, across 34 provinces and the years 2024 to 2026. A Python pipeline downloads about 3.4 "
        "million candidate-level records, verifies them, maps the 63 former provinces to the 34 new ones and exports "
        "compact aggregates that the dashboard reads in the browser. The interface opens with four key findings and "
        "lets users check them with a tile map, score distributions, elective combinations, a ranking, a province "
        "profile and a correlation heatmap.")
    r.p("The national Mathematics mean fell from 6.45 in 2024 to 4.78 in 2025 and recovered to 5.65 in 2026. "
        "Biology lost 80% of its candidates once it became optional, and History + Geography became the most common "
        "pair of electives (26.3% in 2025, 22.9% in 2026).")
    r.p("Provincial differences in Mathematics are about two points and stable across measures and years "
        "(ρ = 0.98 from 2025 to 2026), while provincial rankings for electives changed sharply across the curriculum "
        "change (Biology ρ = −0.21), a selection effect that makes naive year-to-year comparisons of electives "
        "misleading.")
    r.h2("8.2 Team Organization and Contributions")
    r.p("The project was carried out by one student. An AI assistant, Claude (Anthropic), was used throughout the "
        "project. The author set the direction and made the decisions: the topic and scope, the research questions "
        "to keep, the reference structure to follow, and every revision requested. The AI drafted most of the code "
        "and of this report under that direction. The author reviewed the results and takes responsibility for all "
        "content. Table 8.2 shows, part by part, what the author did and what was done with AI assistance.")
    r.table("Table 8.1: Individual contributions", ["Member", "Student ID", "Main tasks", "Contribution (%)"],
            [[AUTHOR_NAME, AUTHOR_ID, "All decisions on topic, scope, design and revisions; review and testing; "
              "deployment; code and text drafted with AI assistance (Table 8.2)", "100"]], [1.9, 1.2, 2.4, 1.0],
            align=[None, None, None, "c"])
    r.table("Table 8.2: Use of AI assistance", ["Part of the project", "Done by the author", "Done with AI assistance"], [
        ["Topic and scope",
         "Asked for a Vietnam-related topic with open data; chose the THPT exam topic; narrowed the period to "
         "2024–2026 because the files of earlier years were too large; agreed to leave out a 2026 source without a licence",
         "Proposed candidate topics and data sources; checked the licences; downloaded the three files and checked "
         "their SHA-256 hashes"],
        ["Research questions and design",
         "Chose to follow the structure of a reference project from the class; asked for ideas from public Kaggle "
         "notebooks (ideas only, no code); required the whole project to be in English",
         "Drafted the three research questions, the chart types, the colour roles and the design rationale in Chapter 3"],
        ["Data pipeline (scripts 01–05, verify.py)",
         f"{BLANK}",
         "Wrote the scripts, the province mapping and the 13 automated tests, and ran them on the real data"],
        ["Dashboard (index.html, front/)",
         "Requested the features and later revisions: grouping the views by research question, the project title "
         "and the author information; reviewed the page in a browser",
         "Wrote the HTML, CSS and JavaScript (D3) code and checked it in a headless browser at desktop and mobile widths"],
        ["Deployment",
         "Created the GitHub repository under the author's account and authorised publishing to GitHub Pages",
         "Wrote the GitHub Actions workflow and pushed the commits"],
        ["Report",
         "Required the layout of the reference report; supplied the personal and course details; "
         f"{BLANK}",
         "Drafted the text, tables and figures, and wrote the script that builds this Word file"],
        ["Verification",
         f"{BLANK}",
         "Ran verify.py (0 FAIL) and the test suite; compared the report's figures with the output files"],
    ], [1.5, 2.6, 2.4])
    r.p(f"Other AI tools used, and for what: {BLANK}")
    r.h2("8.3 Future Work")
    r.bullets([
        "Compare our figures with the Ministry's published score distributions for every subject and year, and add "
        "them to the automated verification.",
        "Run a usability test with users outside the team (the task protocol is in the repository) and measure task "
        "success, time and System Usability Scale scores.",
        "Replace the tile map with a choropleth when reliable boundary files for the 34 provinces are available, "
        "keeping the tile map as an equal-weight option.",
        "Add a keyboard alternative to the score-range brush and a Vietnamese-language option.",
        "Check the Vĩnh Long Literature anomaly against official provincial results.",
        "Extend the dashboard with the 2027 exam and with school-level data if it becomes public.",
    ])


def references(r: Report):
    r.h1("References")
    refs = [
        "Bostock, M., Ogievetsky, V. and Heer, J. (2011) 'D³: Data-Driven Documents', *IEEE Transactions on "
        "Visualization and Computer Graphics*, 17(12), pp. 2301–2309.",
        "Do Vuong, P. (2022) *[Visualization] Vietnam National High School* (Kaggle notebook). Available at: "
        "https://www.kaggle.com/code/phuc16102001/visualization-vietnam-national-high-school.",
        "Ministry of Education and Training of Vietnam (2018) *Circular 32/2018/TT-BGDĐT on the general education "
        "curriculum*. Hanoi: MOET.",
        "Munzner, T. (2014) *Visualization Analysis and Design*. Boca Raton: CRC Press.",
        "National Assembly of Vietnam (2025) *Resolution 202/2025/QH15 on the rearrangement of provincial-level "
        "administrative units*. Hanoi.",
        "Prata, M. (2023) *Vietnam College Entrance Scores* (Kaggle notebook). Available at: "
        "https://www.kaggle.com/code/mpwolke/vietnam-college-entrance-scores.",
        "Segel, E. and Heer, J. (2010) 'Narrative visualization: telling stories with data', *IEEE Transactions on "
        "Visualization and Computer Graphics*, 16(6), pp. 1139–1148.",
        "sdgedfegw (n.d.) *du-lieu-diem-thi* (dataset of Vietnamese national exam scores), MIT License. Available "
        "at: https://github.com/sdgedfegw/du-lieu-diem-thi.",
        "Shneiderman, B. (1996) 'The eyes have it: a task by data type taxonomy for information visualizations', "
        "*Proceedings of the IEEE Symposium on Visual Languages*, pp. 336–343.",
        "Yi, J.S., Kang, Y.A., Stasko, J. and Jacko, J.A. (2007) 'Toward a deeper understanding of the role of "
        "interaction in information visualization', *IEEE Transactions on Visualization and Computer Graphics*, "
        "13(6), pp. 1224–1231.",
    ]
    for ref in refs:
        r.p(ref, style="Reference")


def build(path: Path) -> None:
    r = Report()
    cover(r)
    front_matter(r)
    chapter1(r)
    chapter2(r)
    chapter3(r)
    chapter4(r)
    chapter5(r)
    chapter6(r)
    chapter7(r)
    chapter8(r)
    references(r)
    r.save(path)


# --------------------------------------------------------------------------- PDF and field results

UNO_SCRIPT = r'''
import sys, time, uno
from com.sun.star.beans import PropertyValue
def prop(n, v):
    p = PropertyValue(); p.Name = n; p.Value = v; return p
src, pdf, port = sys.argv[1], sys.argv[2], sys.argv[3]
ctx = uno.getComponentContext()
resolver = ctx.ServiceManager.createInstanceWithContext("com.sun.star.bridge.UnoUrlResolver", ctx)
for _ in range(60):
    try:
        c = resolver.resolve(f"uno:socket,host=127.0.0.1,port={port};urp;StarOffice.ComponentContext"); break
    except Exception:
        time.sleep(0.5)
desktop = c.ServiceManager.createInstanceWithContext("com.sun.star.frame.Desktop", c)
doc = desktop.loadComponentFromURL(uno.systemPathToFileUrl(src), "_blank", 0, (prop("Hidden", True),))
idx = doc.getDocumentIndexes()
for _ in range(2):
    for i in range(idx.getCount()):
        idx.getByIndex(i).update()
    doc.refresh()
out = []
for i in range(idx.getCount()):
    text = idx.getByIndex(i).getAnchor().getString()
    out.append(text)
doc.storeToURL(uno.systemPathToFileUrl(pdf), (prop("FilterName", "writer_pdf_Export"),))
doc.close(True)
sys.stdout.write("\x1e".join(out))
'''


def soffice_indexes_and_pdf(docx: Path, pdf: Path) -> list[str]:
    soffice = shutil.which("soffice") or shutil.which("libreoffice")
    if not soffice:
        raise SystemExit("LibreOffice (soffice) not found; --pdf needs it.")
    port = "2002"
    with tempfile.TemporaryDirectory() as tmp:
        profile = Path(tmp) / "profile"
        proc = subprocess.Popen([soffice, "--headless", "--invisible", "--norestore",
                                 f"-env:UserInstallation=file://{profile}",
                                 f"--accept=socket,host=127.0.0.1,port={port};urp;"],
                                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        try:
            script = Path(tmp) / "uno_job.py"
            script.write_text(UNO_SCRIPT, encoding="utf-8")
            res = subprocess.run(["/usr/bin/python3", str(script), str(docx), str(pdf), port],
                                 capture_output=True, text=True, timeout=300)
            if res.returncode != 0:
                raise SystemExit(res.stderr)
            return res.stdout.split("\x1e")
        finally:
            proc.terminate()
            time.sleep(1)
            proc.kill()


def fill_field_results(path: Path, index_texts: list[str]) -> None:
    """Replace each list's placeholder with the entries LibreOffice computed (text, tab, page number), so the
    lists show page numbers in Word before anyone updates the fields. The field itself is kept."""
    from docx.text.paragraph import Paragraph

    doc = Document(path)
    fields = [p for p in doc.paragraphs if "Update Field" in p.text]
    if len(fields) != 3 or len(index_texts) < 3:
        print("Could not match the three lists; they stay as fields to update in Word.")
        return
    # LibreOffice lists its indexes in document order: contents, figures, tables.
    for par, text, kind in zip(fields, index_texts[:3], ("TOC", "figures", "tables")):
        lines = [ln for ln in text.split("\n") if "\t" in ln]
        if not lines:
            continue
        res_run = [r for r in par.runs if "Update Field" in r.text][0]
        end_r = res_run._r.getnext()  # the run holding fldChar "end"
        label, _, page = lines[0].rpartition("\t")
        res_run.text = f"{label}\t{page}"
        par.style = choose_style(doc, kind, label)
        prev = par._p
        for line in lines[1:]:
            label, _, page = line.rpartition("\t")
            new_p = OxmlElement("w:p")
            prev.addnext(new_p)
            np_ = Paragraph(new_p, par._parent)
            np_.style = choose_style(doc, kind, label)
            np_.add_run(f"{label}\t{page}")
            prev = new_p
        if len(lines) > 1:
            prev.append(end_r)
    doc.save(path)


def choose_style(doc, kind, label):
    if kind != "TOC":
        return doc.styles["table of figures"]
    if re.match(r"^\d+\.\d+\.\d+ ", label):
        return doc.styles["TOC 3"]
    if re.match(r"^\d+\.\d+ ", label):
        return doc.styles["TOC 2"]
    return doc.styles["TOC 1"]


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--pdf", action="store_true", help="also fill the lists and print a PDF with LibreOffice")
    ap.add_argument("--out", type=Path, default=OUT_DOCX)
    args = ap.parse_args()
    build(args.out)
    print(f"Wrote {args.out}")
    if args.pdf:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_pdf = Path(tmp) / "first.pdf"
            texts = soffice_indexes_and_pdf(args.out.resolve(), tmp_pdf)
        fill_field_results(args.out, texts)
        soffice_indexes_and_pdf(args.out.resolve(), OUT_PDF.resolve())
        print(f"Wrote {OUT_PDF}")


if __name__ == "__main__":
    main()
