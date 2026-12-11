"""Shared helpers for the per-module Word report generators
(build_module09_report.py, build_module01_report.py, ...): shell/git
helpers, matplotlib box-and-arrow diagram primitives, and python-docx
table/heading/page-number helpers.

Pulled out of build_module09_report.py so a second report doesn't have to
duplicate (or silently drift from) this styling - never import anything
module-specific (FLOWS, describe_file, draw_er_diagram) from here.

Belongs to: shared infrastructure (report tooling only - never imported
by the running app).
"""

import subprocess
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.patches as mpatches
import matplotlib.pyplot as plt
from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

BACKEND_DIR = Path(__file__).resolve().parent.parent.parent
REPO_ROOT = BACKEND_DIR.parent
DOCS_DIR = REPO_ROOT / "docs"
REPORTS_DIR = DOCS_DIR / "reports"

NAVY = RGBColor(0x0B, 0x21, 0x40)
NAVY_HEX = "0B2140"
LIGHT_GREY = "F2F4F7"
WHITE = RGBColor(0xFF, 0xFF, 0xFF)

TEAM = ["Habib Ur Rahman", "Alishba Khalid", "Zehra Nisar"]
SUPERVISOR = "Mr. Muhammad Azher"


# ---------------------------------------------------------------------------
# Shell/git helpers
# ---------------------------------------------------------------------------


def run(cmd: list[str], cwd: Path = BACKEND_DIR) -> str:
    result = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True)
    return (result.stdout or "") + (result.stderr or "")


def changed_files(since_ref: str = "HEAD") -> list[str]:
    tracked = run(["git", "diff", "--name-only", since_ref], cwd=REPO_ROOT).splitlines()
    untracked = run(
        ["git", "ls-files", "--others", "--exclude-standard"], cwd=REPO_ROOT
    ).splitlines()
    files = sorted({f.strip() for f in (tracked + untracked) if f.strip()})
    return files


# ---------------------------------------------------------------------------
# Diagram primitives (matplotlib)
# ---------------------------------------------------------------------------


def box(ax, xy, w, h, text, fc="white", ec=NAVY_HEX, fontsize=9, fontweight="normal"):
    x, y = xy
    rect = mpatches.FancyBboxPatch(
        (x, y), w, h, boxstyle="round,pad=0.02", linewidth=1.4,
        edgecolor=f"#{ec}", facecolor=fc,
    )
    ax.add_patch(rect)
    ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", fontsize=fontsize, fontweight=fontweight, wrap=True)
    return (x, y, w, h)


def arrow(ax, start, end, label=None, rad=0.0):
    ax.annotate(
        "", xy=end, xytext=start,
        arrowprops={
            "arrowstyle": "-|>", "color": f"#{NAVY_HEX}", "lw": 1.3,
            "connectionstyle": f"arc3,rad={rad}",
        },
    )
    if label:
        mx, my = (start[0] + end[0]) / 2, (start[1] + end[1]) / 2
        ax.text(mx, my + 0.12, label, ha="center", fontsize=7.5, color=f"#{NAVY_HEX}")


def draw_flow_diagram(steps: list[str], title: str, out_path: Path) -> None:
    n = len(steps)
    cols = min(n, 3)
    rows = (n + cols - 1) // cols
    fig, ax = plt.subplots(figsize=(10, 1.9 * rows + 0.6))
    ax.set_xlim(0, cols * 3.4)
    ax.set_ylim(0, rows * 1.9 + 0.3)
    ax.axis("off")
    ax.set_title(title, fontsize=11, color=f"#{NAVY_HEX}", fontweight="bold")

    box_w, box_h = 2.9, 1.1
    coords = []
    for i, step in enumerate(steps):
        row = i // cols
        col = i % cols
        x = col * 3.4 + 0.2
        y = rows * 1.9 - row * 1.9 - box_h
        box(ax, (x, y), box_w, box_h, step, fontsize=8.5)
        coords.append((x, y, box_w, box_h, row, col))

    for i in range(len(coords) - 1):
        x1, y1, w1, h1, r1, c1 = coords[i]
        x2, y2, w2, h2, r2, c2 = coords[i + 1]
        if r1 == r2:
            arrow(ax, (x1 + w1, y1 + h1 / 2), (x2, y2 + h2 / 2))
        else:
            arrow(ax, (x1 + w1 / 2, y1), (x1 + w1 / 2, y1 - 0.35))
            arrow(ax, (x1 + w1 / 2, y1 - 0.35), (x2 + w2 / 2, y2 + h2))

    fig.tight_layout()
    fig.savefig(out_path, dpi=160)
    plt.close(fig)


# ---------------------------------------------------------------------------
# docx helpers
# ---------------------------------------------------------------------------


def shade_cell(cell, hex_color: str) -> None:
    shd = OxmlElement("w:shd")
    shd.set(qn("w:fill"), hex_color)
    cell._tc.get_or_add_tcPr().append(shd)


def set_cell_text(cell, text: str, bold: bool = False, color: RGBColor | None = None, size: int = 10) -> None:
    cell.text = ""
    p = cell.paragraphs[0]
    run_ = p.add_run(text)
    run_.bold = bold
    run_.font.size = Pt(size)
    if color:
        run_.font.color.rgb = color


def add_heading(doc: Document, text: str, level: int = 1):
    h = doc.add_heading(text, level=level)
    for run_ in h.runs:
        run_.font.color.rgb = NAVY
    return h


def add_table(doc: Document, headers: list[str], rows: list[list[str]], widths: list[float] | None = None):
    table = doc.add_table(rows=1, cols=len(headers))
    table.style = "Table Grid"
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    for i, header in enumerate(headers):
        cell = table.rows[0].cells[i]
        set_cell_text(cell, header, bold=True, color=WHITE)
        shade_cell(cell, NAVY_HEX)
    for row in rows:
        cells = table.add_row().cells
        for i, value in enumerate(row):
            set_cell_text(cells[i], str(value), size=9)
    if widths:
        for row in table.rows:
            for i, w in enumerate(widths):
                row.cells[i].width = Cm(w)
    return table


def add_page_number_field(paragraph) -> None:
    run_ = paragraph.add_run()
    fld = OxmlElement("w:fldSimple")
    fld.set(qn("w:instr"), "PAGE")
    run_._r.append(fld)


def add_toc_field(doc: Document) -> None:
    paragraph = doc.add_paragraph()
    run_ = paragraph.add_run()
    fld_char_begin = OxmlElement("w:fldChar")
    fld_char_begin.set(qn("w:fldCharType"), "begin")
    instr_text = OxmlElement("w:instrText")
    instr_text.set(qn("xml:space"), "preserve")
    instr_text.text = 'TOC \\o "1-2" \\h \\z \\u'
    fld_char_sep = OxmlElement("w:fldChar")
    fld_char_sep.set(qn("w:fldCharType"), "separate")
    fld_char_text = OxmlElement("w:t")
    fld_char_text.text = "Right-click and choose 'Update Field' to build the table of contents."
    fld_char_end = OxmlElement("w:fldChar")
    fld_char_end.set(qn("w:fldCharType"), "end")
    r_element = run_._r
    r_element.append(fld_char_begin)
    r_element.append(instr_text)
    r_element.append(fld_char_sep)
    r_element.append(fld_char_text)
    r_element.append(fld_char_end)


def set_base_style(doc: Document) -> None:
    style = doc.styles["Normal"]
    style.font.name = "Calibri"
    style.font.size = Pt(11)
    section = doc.sections[0]
    section.page_height, section.page_width = Cm(29.7), Cm(21.0)  # A4
    footer_paragraph = section.footer.paragraphs[0]
    footer_paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    add_page_number_field(footer_paragraph)


def add_title_page(doc: Document, *, subtitle: str, date_str: str) -> None:
    """The SALUS title page every module report shares: big "SALUS", the
    module subtitle, university/team/supervisor/date block, then a page
    break into the table of contents."""
    doc.add_paragraph()
    title_p = doc.add_paragraph()
    title_p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run_ = title_p.add_run("SALUS")
    run_.font.size = Pt(40)
    run_.font.bold = True
    run_.font.color.rgb = NAVY

    subtitle_p = doc.add_paragraph()
    subtitle_p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run_ = subtitle_p.add_run(subtitle)
    run_.font.size = Pt(20)
    run_.font.color.rgb = NAVY

    for line in [
        "An AI-Based Patient Safety Platform Using Multiple AI Agents for",
        "Early Sepsis Warning and Continuous Medicine Safety Checking",
        "",
        "University Institute of Information Technology (UIIT)",
        "PMAS-Arid Agriculture University, Rawalpindi",
        "",
        f"Team: {', '.join(TEAM)}",
        f"Supervisor: {SUPERVISOR}",
        f"Date: {date_str}",
    ]:
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.add_run(line)

    doc.add_page_break()
    add_heading(doc, "Table of Contents", level=1)
    add_toc_field(doc)
    doc.add_page_break()
