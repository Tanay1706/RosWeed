#!/usr/bin/env python3
"""Build the editable AquaClean major-project report and a paginated PDF.

The report uses python-docx for the editable source and LibreOffice for PDF
conversion. A first pass estimates page references from the exported PDF text;
a second pass writes those static references into the contents and lists.
"""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import tempfile
from pathlib import Path
from typing import Iterable, Sequence

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_CELL_VERTICAL_ALIGNMENT, WD_ROW_HEIGHT_RULE, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK, WD_TAB_ALIGNMENT, WD_TAB_LEADER
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor


ROOT = Path(__file__).resolve().parent
ASSETS = ROOT / "assets"
OUTPUT_DOCX = ROOT / "AquaClean_Major_Project_Report.docx"
OUTPUT_PDF = ROOT / "AquaClean_Major_Project_Report.pdf"
PROJECT_TITLE = "AquaClean: ROS 2-Based Autonomous Water-Surface Cleaning and Aquatic Weed Management System"
DEPT = "Dept. of CSE-Allied, MVSREC"
GUIDE_NAME = "Kathi Ascherya"
GUIDE_TITLE = "Assistant Professor"
GUIDE_DEPARTMENT = "Department of CSE–Allied"
HOD_NAME = "Dr. Rajesh H. Kulkarni"
HOD_TITLE = "Professor & Head"
HOD_DEPARTMENT = "Department of Computer Science and Engineering (Allied)"
INK = "000000"
RULE = "000000"
TABLE_HEADER = "D9D9D9"
TABLE_BORDER = "000000"
TEXT_WIDTH = 6.02


FIGURES = [
    ("Figure 3.1", "System architecture", "fig_architecture.png"),
    ("Figure 3.2", "Level 0 data-flow diagram (context diagram)", "fig_dfd0.png"),
    ("Figure 3.3", "Level 1 data-flow diagram", "fig_dfd1.png"),
    ("Figure 3.4", "AquaClean use-case diagram", "fig_usecase.png"),
    ("Figure 3.5", "Core class diagram", "fig_class.png"),
    ("Figure 3.6", "Mission execution sequence diagram", "fig_sequence.png"),
    ("Figure 3.7", "Mission activity diagram", "fig_activity.png"),
    ("Figure 3.8", "Deployment view", "fig_deployment.png"),
    ("Figure 3.9", "Project schedule (Gantt chart)", "fig_gantt.png"),
    ("Figure 4.1", "Gazebo pond simulation view (illustrative mock-up)", "fig_gazebo.png"),
    ("Figure 4.2", "RViz2 navigation view (illustrative mock-up)", "fig_rviz.png"),
    ("Figure 4.3", "Perception and detection overlay (illustrative mock-up)", "fig_perception.png"),
    ("Figure 4.4", "Mission-control dashboard (illustrative mock-up)", "fig_dashboard.png"),
    ("Figure 4.5", "Representative evaluation charts using synthetic example data", "fig_eval.png"),
    ("Figure 5.1", "Illustrative test and fault-injection terminal output (mock-up)", "fig_test_output.png"),
]

TABLES = [
    ("Table 1.1", "Project overview"),
    ("Table 1.2", "Hardware requirements"),
    ("Table 1.3", "Software requirements"),
    ("Table 1.4", "Technology stack summary"),
    ("Table 2.1", "Comparison of related approaches and project gap"),
    ("Table 3.1", "Module input and output summary"),
    ("Table 3.2", "ROS 2 topics, actions and services"),
    ("Table 3.3", "Scenario, runtime and evaluation data"),
    ("Table 3.4", "Project risks and mitigation"),
    ("Table 3.5", "Project plan and milestones"),
    ("Table 4.1", "Workspace package responsibilities"),
    ("Table 4.2", "Mission finite-state machine"),
    ("Table 4.3", "Fault-injection scenarios"),
    ("Table 4.4", "Evaluation metrics and operational definitions"),
    ("Table 5.1", "Unit-test inventory and expected checks"),
    ("Table 5.2", "Representative integration and system test cases"),
    ("Table 5.3", "Acceptance criteria"),
]

ALGORITHMS = [
    ("Algorithm 1", "Target scoring and route ordering"),
    ("Algorithm 2", "Reachability validation by grid flood-fill"),
    ("Algorithm 3", "Probabilistic collection attempt"),
]


def set_cell_shading(cell, fill: str) -> None:
    tc_pr = cell._tc.get_or_add_tcPr()
    shd = tc_pr.find(qn("w:shd"))
    if shd is None:
        shd = OxmlElement("w:shd")
        tc_pr.append(shd)
    shd.set(qn("w:fill"), fill)


def set_cell_margins(cell, top=70, start=90, bottom=70, end=90) -> None:
    tc = cell._tc
    tc_pr = tc.get_or_add_tcPr()
    tc_mar = tc_pr.first_child_found_in("w:tcMar")
    if tc_mar is None:
        tc_mar = OxmlElement("w:tcMar")
        tc_pr.append(tc_mar)
    for edge, value in (("top", top), ("start", start), ("bottom", bottom), ("end", end)):
        node = tc_mar.find(qn(f"w:{edge}"))
        if node is None:
            node = OxmlElement(f"w:{edge}")
            tc_mar.append(node)
        node.set(qn("w:w"), str(value))
        node.set(qn("w:type"), "dxa")


def set_table_borders(table, color="D0D6DC", size="4") -> None:
    tbl_pr = table._tbl.tblPr
    borders = tbl_pr.first_child_found_in("w:tblBorders")
    if borders is None:
        borders = OxmlElement("w:tblBorders")
        tbl_pr.append(borders)
    for edge in ("top", "left", "bottom", "right", "insideH", "insideV"):
        tag = f"w:{edge}"
        element = borders.find(qn(tag))
        if element is None:
            element = OxmlElement(tag)
            borders.append(element)
        element.set(qn("w:val"), "single")
        element.set(qn("w:sz"), size)
        element.set(qn("w:space"), "0")
        element.set(qn("w:color"), color)


def set_table_edge_borders(table, edges=("bottom",), color=RULE, size="6") -> None:
    tbl_pr = table._tbl.tblPr
    borders = tbl_pr.first_child_found_in("w:tblBorders")
    if borders is None:
        borders = OxmlElement("w:tblBorders")
        tbl_pr.append(borders)
    for edge in ("top", "left", "bottom", "right", "insideH", "insideV"):
        tag = f"w:{edge}"
        element = borders.find(qn(tag))
        if element is None:
            element = OxmlElement(tag)
            borders.append(element)
        if edge in edges:
            element.set(qn("w:val"), "single")
            element.set(qn("w:sz"), size)
            element.set(qn("w:space"), "0")
            element.set(qn("w:color"), color)
        else:
            element.set(qn("w:val"), "nil")


def repeat_table_header(row) -> None:
    tr_pr = row._tr.get_or_add_trPr()
    tbl_header = OxmlElement("w:tblHeader")
    tbl_header.set(qn("w:val"), "true")
    tr_pr.append(tbl_header)


def prevent_row_split(row) -> None:
    tr_pr = row._tr.get_or_add_trPr()
    cant_split = OxmlElement("w:cantSplit")
    tr_pr.append(cant_split)


def set_run_font(run, name="Liberation Serif", size=11, bold=None, italic=None, color=INK):
    run.font.name = name
    run._element.rPr.rFonts.set(qn("w:eastAsia"), name)
    run.font.size = Pt(size)
    run.font.color.rgb = RGBColor.from_string(color)
    if bold is not None:
        run.bold = bold
    if italic is not None:
        run.italic = italic
    return run


def set_page_numbering(section, fmt: str, start: int = 1) -> None:
    sect_pr = section._sectPr
    pg_num = sect_pr.find(qn("w:pgNumType"))
    if pg_num is None:
        pg_num = OxmlElement("w:pgNumType")
        sect_pr.append(pg_num)
    pg_num.set(qn("w:fmt"), fmt)
    pg_num.set(qn("w:start"), str(start))


def add_field(paragraph, code: str, size=12):
    run = paragraph.add_run()
    fld_char1 = OxmlElement("w:fldChar")
    fld_char1.set(qn("w:fldCharType"), "begin")
    instr = OxmlElement("w:instrText")
    instr.set(qn("xml:space"), "preserve")
    instr.text = code
    fld_char2 = OxmlElement("w:fldChar")
    fld_char2.set(qn("w:fldCharType"), "end")
    run._r.append(fld_char1)
    run._r.append(instr)
    run._r.append(fld_char2)
    set_run_font(run, size=size, color=INK)
    return run


def add_paragraph_border(paragraph, edge: str, *, space=2, size="6", color=RULE) -> None:
    ppr = paragraph._p.get_or_add_pPr()
    p_bdr = ppr.find(qn("w:pBdr"))
    if p_bdr is None:
        p_bdr = OxmlElement("w:pBdr")
        ppr.append(p_bdr)
    border = OxmlElement(f"w:{edge}")
    border.set(qn("w:val"), "single")
    border.set(qn("w:sz"), size)
    border.set(qn("w:space"), str(space))
    border.set(qn("w:color"), color)
    p_bdr.append(border)


def configure_header_footer(section, title_page=False, running_header=True, footer_text=True,
                            footer_rule=True):
    section.page_width = Inches(8.27)
    section.page_height = Inches(11.69)
    section.top_margin = Inches(1.0)
    section.bottom_margin = Inches(1.0)
    section.left_margin = Inches(1.25)
    section.right_margin = Inches(1.0)
    section.header_distance = Inches(0.5)
    section.footer_distance = Inches(0.5)
    section.different_first_page_header_footer = title_page
    section.header.is_linked_to_previous = False
    section.footer.is_linked_to_previous = False
    if title_page:
        return

    if running_header:
        header = section.header
        p = header.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_after = Pt(2)
        r = p.add_run(PROJECT_TITLE)
        set_run_font(r, size=10, italic=True, color=INK)
        add_paragraph_border(p, "bottom", space=1)

    footer = section.footer
    fp = footer.paragraphs[0]
    fp.paragraph_format.space_before = Pt(2)
    fp.paragraph_format.space_after = Pt(0)
    if footer_text:
        fp.alignment = WD_ALIGN_PARAGRAPH.LEFT
        fp.paragraph_format.tab_stops.add_tab_stop(Inches(TEXT_WIDTH), WD_TAB_ALIGNMENT.RIGHT)
        r = fp.add_run(DEPT)
        set_run_font(r, size=10, color=INK)
        r = fp.add_run("\t")
        set_run_font(r, size=10, color=INK)
        add_field(fp, "PAGE")
        if footer_rule:
            add_paragraph_border(fp, "top", space=4)
    else:
        fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
        add_field(fp, "PAGE")


def setup_document() -> Document:
    doc = Document()
    doc.core_properties.title = PROJECT_TITLE
    doc.core_properties.subject = "Major project report — ROS 2 water-surface cleaning simulation"
    doc.core_properties.author = "J. Tanay Karthik; Md. Abdul Rafay; N. Sri Vardhan Rao"
    doc.core_properties.keywords = "AquaClean, ROS 2, Gazebo, Nav2, water-surface cleaning"
    sec = doc.sections[0]
    configure_header_footer(sec, title_page=True)
    styles = doc.styles
    normal = styles["Normal"]
    normal.font.name = "Liberation Serif"
    normal._element.rPr.rFonts.set(qn("w:eastAsia"), "Liberation Serif")
    normal.font.size = Pt(12)
    normal.font.color.rgb = RGBColor.from_string(INK)
    normal.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    normal.paragraph_format.line_spacing = 1.5
    normal.paragraph_format.space_after = Pt(6)
    for style_name, size, before, after in (
        ("Heading 1", 14, 12, 0),
        ("Heading 2", 12, 9, 0),
        ("Heading 3", 12, 9, 0),
    ):
        st = styles[style_name]
        st.font.name = "Liberation Serif"
        st._element.rPr.rFonts.set(qn("w:eastAsia"), "Liberation Serif")
        st.font.size = Pt(size)
        st.font.bold = True
        st.font.italic = False
        st.font.color.rgb = RGBColor.from_string(INK)
        st.paragraph_format.keep_with_next = True
        st.paragraph_format.space_before = Pt(before)
        st.paragraph_format.space_after = Pt(after)
    for style_name in ("List Bullet", "List Number"):
        st = styles[style_name]
        st.font.name = "Liberation Serif"
        st._element.rPr.rFonts.set(qn("w:eastAsia"), "Liberation Serif")
        st.font.size = Pt(12)
        st.paragraph_format.space_after = Pt(0)
        st.paragraph_format.line_spacing = 1.5
    # The built-in footer style carries centre/right tab stops that would
    # otherwise capture the single tab before the page number.
    styles["Footer"].paragraph_format.tab_stops.clear_all()
    # Ask Word and LibreOffice to refresh fields on open.
    settings = doc.settings._element
    update_fields = OxmlElement("w:updateFields")
    update_fields.set(qn("w:val"), "true")
    settings.append(update_fields)
    return doc


def add_centered(doc, text: str, size=12, bold=False, italic=False, color=INK, after=4, before=0,
                 spacing=None):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(before)
    p.paragraph_format.space_after = Pt(after)
    p.paragraph_format.keep_together = True
    if spacing is not None:
        p.paragraph_format.line_spacing = spacing
    r = p.add_run(text)
    set_run_font(r, size=size, bold=bold, italic=italic, color=color)
    return p


def add_body(doc, text: str, *, size=None, align=WD_ALIGN_PARAGRAPH.JUSTIFY, bold_lead=None,
             line_spacing=None, after=None, before=None, left_indent=None):
    p = doc.add_paragraph()
    p.alignment = align
    p.paragraph_format.widow_control = True
    p.paragraph_format.keep_together = False
    if line_spacing is not None:
        p.paragraph_format.line_spacing = line_spacing
    if after is not None:
        p.paragraph_format.space_after = Pt(after)
    if before is not None:
        p.paragraph_format.space_before = Pt(before)
    if left_indent is not None:
        p.paragraph_format.left_indent = Inches(left_indent)
    body_size = 12 if size is None else size
    if bold_lead and text.startswith(bold_lead):
        a = p.add_run(bold_lead)
        set_run_font(a, size=body_size, bold=True)
        b = p.add_run(text[len(bold_lead):])
        set_run_font(b, size=body_size)
    else:
        r = p.add_run(text)
        set_run_font(r, size=body_size)
    return p


def add_bullet(doc, text: str, level=0):
    p = doc.add_paragraph()
    p.paragraph_format.left_indent = Inches(0.25 + 0.25 * level)
    p.paragraph_format.first_line_indent = Inches(-0.25)
    p.paragraph_format.tab_stops.add_tab_stop(Inches(0.25 + 0.25 * level))
    p.paragraph_format.space_after = Pt(0)
    p.paragraph_format.line_spacing = 1.5
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    r = p.add_run("\u2022\t" + text)
    set_run_font(r, size=12)
    return p


def add_numbered(doc, text: str, number: int):
    p = doc.add_paragraph()
    p.paragraph_format.left_indent = Inches(0.25)
    p.paragraph_format.first_line_indent = Inches(0)
    p.paragraph_format.space_after = Pt(4)
    p.paragraph_format.line_spacing = 1.5
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    r = p.add_run(f"{number}. {text}")
    set_run_font(r, size=12)
    return p


def add_heading(doc, text: str, level=1):
    p = doc.add_paragraph(style=f"Heading {level}")
    p.paragraph_format.keep_with_next = True
    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    r = p.add_run(text)
    set_run_font(r, size={1: 14, 2: 12, 3: 12}[level], bold=True, color=INK)
    return p


def add_chapter_title(doc, number: int, title: str):
    add_centered(doc, f"CHAPTER - {number}", size=16, bold=True, color=INK, after=0, before=0)
    add_centered(doc, title.upper(), size=16, bold=True, color=INK, after=0)


def add_caption(doc, text: str, *, table=False):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(6 if table else 4)
    p.paragraph_format.space_after = Pt(3 if table else 8)
    p.paragraph_format.keep_with_next = table
    p.paragraph_format.line_spacing = 1.0
    r = p.add_run(text)
    set_run_font(r, size=11.3, bold=True, color=INK)
    return p


def add_table(doc, number: str, title: str, headers: Sequence[str], rows: Sequence[Sequence[str]],
              widths: Sequence[float] | None = None, font_size=11.3):
    font_size = 11.3
    if widths:
        total = sum(widths)
        widths = [TEXT_WIDTH * width / total for width in widths]
    else:
        widths = [TEXT_WIDTH / len(headers)] * len(headers)
    add_caption(doc, f"{number}: {title}", table=True)
    table = doc.add_table(rows=1, cols=len(headers))
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = False
    table.allow_autofit = False
    for col, width in zip(table.columns, widths):
        col.width = Inches(width)
    set_table_borders(table, color=TABLE_BORDER, size="4")
    header = table.rows[0]
    repeat_table_header(header)
    prevent_row_split(header)
    for i, label in enumerate(headers):
        cell = header.cells[i]
        cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
        set_cell_shading(cell, TABLE_HEADER)
        set_cell_margins(cell, top=60, start=90, bottom=60, end=90)
        cell.width = Inches(widths[i])
        p = cell.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.LEFT
        p.paragraph_format.space_after = Pt(0)
        p.paragraph_format.line_spacing = 1.05
        r = p.add_run(str(label))
        set_run_font(r, size=font_size, bold=True, color=INK)
    for values in rows:
        row = table.add_row()
        prevent_row_split(row)
        for i, value in enumerate(values):
            cell = row.cells[i]
            cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
            set_cell_margins(cell, top=55, start=90, bottom=55, end=90)
            cell.width = Inches(widths[i])
            p = cell.paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.LEFT
            p.paragraph_format.space_after = Pt(0)
            p.paragraph_format.line_spacing = 1.05
            r = p.add_run(str(value))
            set_run_font(r, size=font_size, color=INK)
    spacer = doc.add_paragraph()
    spacer.paragraph_format.space_after = Pt(2)
    spacer.paragraph_format.space_before = Pt(0)
    return table


def add_figure(doc, number: str, title: str, filename: str, *, width=TEXT_WIDTH, page_break=False):
    if page_break:
        doc.add_page_break()
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(6)
    p.paragraph_format.space_after = Pt(2)
    p.paragraph_format.keep_together = True
    p.paragraph_format.keep_with_next = True
    image = ASSETS / filename
    run = p.add_run()
    run.add_picture(str(image), width=Inches(width))
    add_caption(doc, f"{number}: {title}")
    # The figures that are intended as mock-ups are not evidence of a live run.
    if "mock-up" in title.lower() or "synthetic" in title.lower() or "terminal output" in title.lower():
        note = doc.add_paragraph()
        note.alignment = WD_ALIGN_PARAGRAPH.CENTER
        note.paragraph_format.space_after = Pt(6)
        note.paragraph_format.line_spacing = 1.15
        r = note.add_run("Illustrative material only; not a captured experimental result.")
        set_run_font(r, size=10, italic=True, color=INK)


def add_algorithm(doc, number: str, title: str, lines: Sequence[str]):
    caption = doc.add_paragraph()
    caption.alignment = WD_ALIGN_PARAGRAPH.LEFT
    caption.paragraph_format.space_before = Pt(10)
    caption.paragraph_format.space_after = Pt(4)
    caption.paragraph_format.keep_with_next = True
    caption.paragraph_format.line_spacing = 1.0
    r = caption.add_run(f"{number}: {title}")
    set_run_font(r, size=11.3, bold=True, color=INK)
    add_paragraph_border(caption, "top", space=4)

    table = doc.add_table(rows=1, cols=1)
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = False
    table.columns[0].width = Inches(TEXT_WIDTH)
    set_table_edge_borders(table, edges=("bottom",))
    prevent_row_split(table.rows[0])
    cell = table.cell(0, 0)
    set_cell_margins(cell, top=40, start=0, bottom=0, end=0)
    cell.text = ""
    for i, line in enumerate(lines):
        p = cell.paragraphs[0] if i == 0 else cell.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.LEFT
        p.paragraph_format.space_after = Pt(0)
        p.paragraph_format.line_spacing = 1.0
        p.paragraph_format.left_indent = Inches(0.30)
        p.paragraph_format.first_line_indent = Inches(-0.30)
        p.paragraph_format.tab_stops.add_tab_stop(Inches(0.30))
        number_run = p.add_run(f"{i + 1}:")
        set_run_font(number_run, size=10.5, color=INK)
        p.add_run("\t")
        set_run_font(p.runs[-1], size=10.5, color=INK)
        label = ""
        body = line
        for prefix in ("Input:", "Output:", "Require:", "Ensure:"):
            if line.startswith(prefix):
                label = prefix
                body = line[len(prefix):]
                break
        if label:
            a = p.add_run(label)
            set_run_font(a, size=10.5, italic=True, color=INK)
        b = p.add_run(body)
        set_run_font(b, size=10.5, color=INK)
    trailing = doc.add_paragraph()
    trailing.paragraph_format.space_before = Pt(0)
    trailing.paragraph_format.space_after = Pt(4)
    trailing.paragraph_format.line_spacing = 1.0


def add_contents_line(doc, label: str, page: str, *, indent=0, size=12, bold=False):
    size = 12
    p = doc.add_paragraph()
    p.paragraph_format.left_indent = Inches(indent)
    p.paragraph_format.first_line_indent = Inches(0)
    p.paragraph_format.space_after = Pt(4)
    p.paragraph_format.line_spacing = 1.0
    p.paragraph_format.tab_stops.add_tab_stop(Inches(TEXT_WIDTH - indent), WD_TAB_ALIGNMENT.RIGHT,
                                               WD_TAB_LEADER.DOTS)
    r = p.add_run(label)
    set_run_font(r, size=size, bold=bold, color=INK)
    r = p.add_run("\t" + page)
    set_run_font(r, size=size, bold=bold, color=INK)
    return p


def add_center_title(doc, title: str):
    add_centered(doc, title.upper(), size=16, bold=True, color=INK, after=16, before=0)


def add_title_page(doc):
    spacing = 1.15
    banner = ASSETS / "template" / "img-000.png"
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(6)
    p.paragraph_format.line_spacing = 1.0
    p.add_run().add_picture(str(banner), width=Inches(TEXT_WIDTH))
    add_centered(doc, "A", size=14, after=0, spacing=spacing)
    add_centered(doc, "Major Project Report", size=18, bold=True, color=INK, after=0, spacing=spacing)
    add_centered(doc, "on", size=14, after=3, spacing=spacing)
    add_centered(doc, PROJECT_TITLE, size=18, bold=True, color=INK, after=12, spacing=spacing)
    add_centered(doc, "Submitted in partial fulfilment of the requirements for the award of the degree of",
                 size=12, italic=True, after=4, spacing=spacing)
    add_centered(doc, "BACHELOR OF ENGINEERING", size=14, bold=True, after=2, spacing=spacing)
    add_centered(doc, "in", size=12, after=1, spacing=spacing)
    add_centered(doc, "COMPUTER SCIENCE AND ENGINEERING (ALLIED)", size=14, bold=True, after=12,
                 spacing=spacing)
    add_centered(doc, "By", size=12, after=2, spacing=spacing)
    add_centered(doc, "J. Tanay Karthik (2451-23-751-014)", size=12, bold=True, after=1, spacing=spacing)
    add_centered(doc, "Md. Abdul Rafay (2451-23-751-027)", size=12, bold=True, after=1, spacing=spacing)
    add_centered(doc, "N. Sri Vardhan Rao (2451-23-751-047)", size=12, bold=True, after=8, spacing=spacing)
    add_centered(doc, "Under the guidance of", size=12, italic=True, after=1, spacing=spacing)
    add_centered(doc, GUIDE_NAME, size=12, bold=True, after=1, spacing=spacing)
    add_centered(doc, GUIDE_TITLE, size=12, after=1, spacing=spacing)
    add_centered(doc, GUIDE_DEPARTMENT, size=12, after=2, spacing=spacing)
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(6)
    p.paragraph_format.space_after = Pt(1)
    p.paragraph_format.line_spacing = 1.0
    p.add_run().add_picture(str(ASSETS / "template" / "img-001.png"), width=Inches(1.25))
    add_centered(doc, "Department of Computer Science and Engineering (Allied)", size=12, bold=True,
                 after=1, spacing=spacing)
    add_centered(doc, "MVSR ENGINEERING COLLEGE", size=18, bold=True, color=INK, after=1, spacing=spacing)
    add_centered(doc, "(An Autonomous Institution)", size=12, after=1, spacing=spacing)
    add_centered(doc, "(Affiliated to Osmania University & Recognized by AICTE)", size=12, after=1,
                 spacing=spacing)
    add_centered(doc, "Nadergul, Saroornagar Mandal, Hyderabad – 501 510", size=12, after=1,
                 spacing=spacing)
    add_centered(doc, "Academic Year: 2026–27", size=12, bold=True, after=0, spacing=spacing)


def add_certificate(doc):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(6)
    p.paragraph_format.line_spacing = 1.0
    p.add_run().add_picture(str(ASSETS / "template" / "img-000.png"), width=Inches(TEXT_WIDTH))
    add_centered(doc, "MVSR ENGINEERING COLLEGE", size=18, bold=True, color=INK, after=0)
    add_centered(doc, "(An Autonomous Institution)", size=12, after=0)
    add_centered(doc, "(Affiliated to Osmania University & Recognized by AICTE)", size=12, after=0)
    add_centered(doc, "Nadergul, Saroornagar Mandal, Hyderabad – 501 510", size=12, after=0)
    add_centered(doc, "Department of Computer Science and Engineering (Allied)", size=12, bold=True, after=24)
    add_center_title(doc, "Certificate")
    add_body(doc, f"This is to certify that the major project work entitled “{PROJECT_TITLE}” is a bonafide work carried out by J. Tanay Karthik (2451-23-751-014), Md. Abdul Rafay (2451-23-751-027) and N. Sri Vardhan Rao (2451-23-751-047), in partial fulfilment of the requirements for the award of the degree of Bachelor of Engineering in Computer Science and Engineering (Allied) from MVSR Engineering College, Hyderabad, during the academic year 2026–2027, under the guidance and supervision of {GUIDE_NAME}, {GUIDE_TITLE}, {GUIDE_DEPARTMENT}.")
    add_body(doc, "To the best of our knowledge and belief, the work embodied in this report has not been submitted to any other university or institute for the award of any degree or diploma.")
    doc.add_paragraph().paragraph_format.space_after = Pt(0)
    table = doc.add_table(rows=1, cols=2)
    table.autofit = False
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    set_table_edge_borders(table, edges=())
    for col in table.columns:
        col.width = Inches(TEXT_WIDTH / 2)
    labels = [
        ("Internal Guide", f"{GUIDE_NAME}\n{GUIDE_TITLE}\n{GUIDE_DEPARTMENT}", WD_ALIGN_PARAGRAPH.LEFT),
        ("Head of the Department", f"{HOD_NAME}\n{HOD_TITLE}\n{HOD_DEPARTMENT}\nMVSREC",
         WD_ALIGN_PARAGRAPH.RIGHT),
    ]
    for i, (title, detail, alignment) in enumerate(labels):
        cell = table.cell(0, i)
        cell.width = Inches(TEXT_WIDTH / 2)
        p = cell.paragraphs[0]
        p.alignment = alignment
        p.paragraph_format.space_after = Pt(0)
        p.paragraph_format.line_spacing = 1.5
        r = p.add_run(title + "\n")
        set_run_font(r, size=12, bold=True)
        name, *rest = detail.split("\n")
        r = p.add_run(name + "\n")
        set_run_font(r, size=12, bold=True, color=INK)
        r = p.add_run("\n".join(rest))
        set_run_font(r, size=12, color=INK)


def add_declaration(doc):
    doc.add_page_break()
    add_center_title(doc, "Declaration")
    add_body(doc, f"We hereby declare that the major project report entitled “{PROJECT_TITLE}”, submitted to the Department of Computer Science and Engineering (Allied), MVSR Engineering College, Hyderabad, is a record of work carried out by us under the guidance of {GUIDE_NAME}, {GUIDE_TITLE}, {GUIDE_DEPARTMENT}. The report has been prepared for the stated academic project and has not been submitted to any other university or institute for the award of a degree or diploma.")
    add_body(doc, "We have distinguished design assumptions, illustrative interface mock-ups and synthetic example values from verified experimental measurements. Any implementation or evaluation claims should be read with the scope and limitations stated in the relevant chapters.")
    doc.add_paragraph().paragraph_format.space_after = Pt(40)
    table = doc.add_table(rows=1, cols=3)
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = False
    set_table_edge_borders(table, edges=())
    for col in table.columns:
        col.width = Inches(TEXT_WIDTH / 3)
    authors = [
        ("J. Tanay Karthik", "2451-23-751-014"),
        ("Md. Abdul Rafay", "2451-23-751-027"),
        ("N. Sri Vardhan Rao", "2451-23-751-047"),
    ]
    for i, (name, roll) in enumerate(authors):
        cell = table.cell(0, i)
        cell.width = Inches(TEXT_WIDTH / 3)
        p = cell.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_after = Pt(0)
        p.paragraph_format.line_spacing = 1.15
        r = p.add_run(name + "\n")
        set_run_font(r, size=12, bold=True)
        r = p.add_run(f"({roll})")
        set_run_font(r, size=12)


def add_acknowledgement(doc):
    doc.add_page_break()
    add_center_title(doc, "Acknowledgement")
    paragraphs = [
        "We express our sincere gratitude to everyone who supported and guided us during the planning, design and documentation of this major project.",
        f"We are deeply thankful to our Project Guide, {GUIDE_NAME}, {GUIDE_TITLE}, {GUIDE_DEPARTMENT}, for the guidance, suggestions and encouragement throughout the project work and in the preparation of this report.",
        "We thank the Principal and the Head of the Department of Computer Science and Engineering (Allied), MVSR Engineering College, for providing the academic environment and facilities required to undertake the project.",
        "We also thank the teaching and non-teaching staff of the department for their support, and our classmates for useful discussions on robotics, simulation and software testing.",
        "Finally, we are grateful to our parents and friends for their patience, encouragement and continued support.",
    ]
    for item in paragraphs:
        add_body(doc, item)
    doc.add_paragraph().paragraph_format.space_after = Pt(100)
    for name in (
        "J. Tanay Karthik (2451-23-751-014)",
        "Md. Abdul Rafay (2451-23-751-027)",
        "N. Sri Vardhan Rao (2451-23-751-047)",
    ):
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
        p.paragraph_format.space_after = Pt(2)
        p.paragraph_format.line_spacing = 1.5
        r = p.add_run(name)
        set_run_font(r, size=12, bold=True)


def add_institutional_front_matter(doc):
    doc.add_page_break()
    add_center_title(doc, "Vision & Mission")
    add_heading(doc, "VISION", level=2)
    add_body(doc, "To impart technical education of the highest standards, producing competent and confident engineers with the ability to use computer science knowledge to solve societal problems.")
    add_heading(doc, "MISSION", level=2)
    for item in [
        "M1: To make the learning process exciting, stimulating and interesting.",
        "M2: To impart adequate fundamental knowledge and soft skills to students.",
        "M3: To expose students to advanced computer technologies and encourage creativity in engineering practice.",
        "M4: To develop economically feasible and socially acceptable software and systems.",
    ]:
        add_body(doc, item, align=WD_ALIGN_PARAGRAPH.LEFT)

    doc.add_page_break()
    add_center_title(doc, "Program Educational Objectives (PEOs)")
    add_body(doc, "The bachelor’s program in Computer Science and Engineering (Allied) aims to prepare graduates who will:")
    for item in [
        "PEO-1: Achieve technical competence and successfully execute engineering and software projects that meet stakeholder needs.",
        "PEO-2: Practise life-long learning through professional development, higher education or research in emerging areas of computing and intelligent systems.",
        "PEO-3: Contribute to society by understanding the impact of computing and applying multidisciplinary and ethical approaches.",
    ]:
        add_body(doc, item, align=WD_ALIGN_PARAGRAPH.JUSTIFY, left_indent=0.25)

    doc.add_page_break()
    add_center_title(doc, "Program Outcomes (POs)")
    outcomes = [
        "PO1 Engineering Knowledge: Apply mathematics, science, engineering fundamentals and computing knowledge to solve complex problems.",
        "PO2 Problem Analysis: Identify, formulate and analyse complex engineering problems using research-based knowledge.",
        "PO3 Design and Development: Design solutions and systems that meet specified needs while considering safety, societal and environmental factors.",
        "PO4 Investigation: Use research-based knowledge to investigate problems, design experiments and interpret data.",
        "PO5 Modern Tool Usage: Select and apply appropriate modern engineering and computing tools while understanding their limitations.",
        "PO6 Engineer and Society: Assess societal, legal, health, safety and cultural issues relevant to professional practice.",
        "PO7 Environment and Sustainability: Understand the impact of engineering solutions in societal and environmental contexts.",
        "PO8 Ethics: Apply ethical principles and commit to professional ethics and responsibilities.",
        "PO9 Individual and Team Work: Function effectively as an individual and as a member or leader of diverse teams.",
        "PO10 Communication: Communicate effectively about complex engineering activities with technical and non-technical audiences.",
        "PO11 Project Management: Apply engineering and management principles to manage projects and work effectively in teams.",
        "PO12 Life-long Learning: Recognise the need for independent, life-long learning in the context of technological change.",
    ]
    for outcome in outcomes:
        label = outcome.split(":", 1)[0] + ":"
        add_body(doc, outcome, align=WD_ALIGN_PARAGRAPH.LEFT, bold_lead=label,
                 line_spacing=1.3, after=3)

    doc.add_page_break()
    add_center_title(doc, "Course Objectives & Course Outcomes")
    add_heading(doc, "COURSE OBJECTIVES", level=2)
    for i, item in enumerate([
        "Enhance practical and professional skills.",
        "Familiarise students with systematic literature survey, design and documentation.",
        "Expose students to engineering practices, teamwork and project planning.",
        "Encourage students to investigate innovative and socially relevant ideas.",
    ], 1):
        add_numbered(doc, item, i)
    add_heading(doc, "COURSE OUTCOMES", level=2)
    add_body(doc, "Upon completion of the course, students will be able to:")
    for i, item in enumerate([
        "Synthesize and apply academic knowledge to real-world problems.",
        "Design and analyse a project with respect to its requirements.",
        "Apply the stages of the software/system development life cycle.",
        "Demonstrate effective written and oral communication.",
        "Demonstrate the ability to work effectively as part of a team.",
    ], 1):
        add_numbered(doc, item, i)

    doc.add_page_break()
    add_center_title(doc, "Project Objectives & Project Outcomes")
    add_heading(doc, "PROJECT OBJECTIVES", level=2)
    for i, item in enumerate([
        "Design a ROS 2-based surface-cleaning robot model and a reproducible pond simulation using open-source tools.",
        "Generate seeded scenarios containing aquatic weeds, floating waste, obstacles and a dock, with placement and reachability checks.",
        "Perceive weed, waste and obstacle candidates from simulated camera frames and associate detections with range and bearing.",
        "Navigate safely to selected targets, attempt collection with a capacity-limited intake and represent failures and recovery.",
        "Expose mission state, battery, bin fill, detections and events through a local monitoring dashboard and structured logs.",
        "Evaluate the design using repeatable metrics and controlled fault scenarios, and clearly distinguish measured results from illustrative examples.",
    ], 1):
        add_numbered(doc, item, i)
    add_heading(doc, "PROJECT OUTCOMES", level=2)
    for i, item in enumerate([
        "Explain the role of simulation in evaluating an autonomous surface-cleaning system before physical deployment.",
        "Design modular ROS 2 nodes, interfaces and data flow for perception, navigation, mission control and evaluation.",
        "Apply finite-state control, target prioritisation, coverage fallback, reachability checks and failure recovery.",
        "Plan verification tests for repeatability, detection, navigation, collection, resource limits and dashboard consistency.",
        "Communicate system capabilities, assumptions, safety considerations and evaluation limitations in a technical report.",
    ], 1):
        add_numbered(doc, item, i)


def add_abstract(doc):
    doc.add_page_break()
    add_center_title(doc, "Abstract")
    add_body(doc, "AquaClean is a simulation-oriented autonomous surface-cleaning system for detecting and collecting floating aquatic weeds and waste in a bounded pond environment. Its implementation combines ROS 2 Jazzy, Gazebo Harmonic and Nav2 in a modular architecture intended to support repeatable development before any deployment on a physical surface vehicle. A catamaran-style robot model carries a camera, planar lidar, inertial and odometry interfaces, a simulated intake and a finite-capacity collection bin.")
    add_body(doc, "The software design includes seeded scenario generation, object perception, lidar-assisted range estimation, target scoring and route ordering, obstacle-aware navigation, a mission finite-state machine, probabilistic collection attempts, battery and bin constraints, recovery behaviours, and a local dashboard. OpenCV colour segmentation provides a lightweight baseline, while a YOLOv8n-compatible detector is specified as an alternative for weed, waste and obstacle classes. Evaluation is defined through coverage, collection, detection, path, recovery and real-time-factor metrics over repeated seeds and difficulty levels.")
    add_body(doc, "The diagrams and interface images in this report are illustrative mock-ups, and plotted values are synthetic examples used to explain the evaluation method; they are not results from a recorded simulator batch or a field trial. The report therefore provides a complete system design, implementation structure and verification plan while identifying the empirical work required to substantiate performance claims.")
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    r = p.add_run("Keywords: ")
    set_run_font(r, size=12, bold=True)
    r = p.add_run("ROS 2, Gazebo, Nav2, autonomous surface vehicle, aquatic weed management, object detection, simulation, coverage planning.")
    set_run_font(r, size=12, italic=True)


TOC_FRONT = [
    ("Certificate", "front_certificate"),
    ("Declaration", "front_declaration"),
    ("Acknowledgement", "front_ack"),
    ("Vision & Mission", "front_vision"),
    ("Program Educational Objectives (PEOs)", "front_peo"),
    ("Program Outcomes (POs)", "front_po"),
    ("Course Objectives & Course Outcomes", "front_course"),
    ("Project Objectives & Project Outcomes", "front_project"),
    ("Abstract", "front_abstract"),
]

TOC_MAIN_1 = [
    ("CHAPTER - 1  INTRODUCTION", "CHAPTER - 1", 0, True),
    ("1.1 Problem Statement", "1.1 PROBLEM STATEMENT", 0.22, False),
    ("1.2 Objectives", "1.2 OBJECTIVES", 0.22, False),
    ("1.3 Motivation and Scope", "1.3 MOTIVATION AND SCOPE", 0.22, False),
    ("1.4 System Overview", "1.4 SYSTEM OVERVIEW", 0.22, False),
    ("1.5 Requirements", "1.5 REQUIREMENTS", 0.22, False),
    ("1.6 Technology Stack", "1.6 TECHNOLOGY STACK", 0.22, False),
    ("1.7 Chapter Summary", "1.7 CHAPTER SUMMARY", 0.22, False),
    ("CHAPTER - 2  LITERATURE REVIEW", "CHAPTER - 2", 0, True),
    ("2.1 Autonomous Surface Cleaning", "2.1 AUTONOMOUS SURFACE CLEANING", 0.22, False),
    ("2.2 ROS 2 and Simulation", "2.2 ROS 2 AND SIMULATION", 0.22, False),
    ("2.3 Perception and Navigation", "2.3 PERCEPTION AND NAVIGATION", 0.22, False),
    ("2.4 Comparison and Research Gap", "2.4 COMPARISON AND RESEARCH GAP", 0.22, False),
    ("2.5 Chapter Summary", "2.5 CHAPTER SUMMARY", 0.22, False),
]

TOC_MAIN_2 = [
    ("CHAPTER - 3  SYSTEM DESIGN", "CHAPTER - 3", 0, True),
    ("3.1 Architecture and Modules", "3.1 SYSTEM ARCHITECTURE", 0.22, False),
    ("3.2 Data Flow and Interfaces", "3.2 DATA FLOW AND ROS INTERFACES", 0.22, False),
    ("3.3 UML and Deployment Design", "3.3 UML AND DEPLOYMENT DESIGN", 0.22, False),
    ("3.4 Data Storage", "3.4 DATA STORAGE DESIGN", 0.22, False),
    ("3.5 Algorithms", "3.5 PROPOSED ALGORITHMS", 0.22, False),
    ("3.6 Risk Analysis and Project Plan", "3.6 RISK ANALYSIS AND PROJECT PLAN", 0.22, False),
    ("CHAPTER - 4  IMPLEMENTATION AND RESULTS", "CHAPTER - 4", 0, True),
    ("4.1 Workspace and Simulation", "4.1 WORKSPACE AND SIMULATION", 0.22, False),
    ("4.2 Perception", "4.2 PERCEPTION PIPELINE", 0.22, False),
    ("4.3 Navigation and Mission Control", "4.3 NAVIGATION AND MISSION CONTROL", 0.22, False),
    ("4.4 Dashboard and Evaluation", "4.4 DASHBOARD AND EVALUATION", 0.22, False),
    ("4.5 Representative Results", "4.5 REPRESENTATIVE RESULTS", 0.22, False),
    ("CHAPTER - 5  TESTING", "CHAPTER - 5", 0, True),
    ("5.1 Testing Approach", "5.1 TESTING APPROACH", 0.22, False),
    ("5.2 Test Cases and Acceptance", "5.2 TEST CASES AND ACCEPTANCE", 0.22, False),
    ("5.3 Limitations", "5.3 TEST LIMITATIONS", 0.22, False),
    ("CHAPTER - 6  CONCLUSION AND FUTURE SCOPE", "CHAPTER - 6", 0, True),
    ("6.1 Conclusion", "6.1 CONCLUSION", 0.22, False),
    ("6.2 Future Scope", "6.2 FUTURE SCOPE", 0.22, False),
    ("References", "REFERENCES", 0, True),
]


def page_label(page_map: dict, key: str) -> str:
    return str(page_map.get(key, "—"))


def add_front_matter_lists(doc, page_map: dict):
    add_center_title(doc, "Table of Contents")
    for label, key in TOC_FRONT:
        add_contents_line(doc, label, page_label(page_map, key), size=9.6)
    for label, key, indent, bold in TOC_MAIN_1:
        add_contents_line(doc, label, page_label(page_map, key), indent=indent, size=9.4, bold=bold)

    doc.add_page_break()
    add_center_title(doc, "Table of Contents (continued)")
    for label, key, indent, bold in TOC_MAIN_2:
        add_contents_line(doc, label, page_label(page_map, key), indent=indent, size=9.4, bold=bold)

    doc.add_page_break()
    add_center_title(doc, "List of Tables")
    for number, title in TABLES:
        add_contents_line(doc, f"{number}: {title}", page_label(page_map, f"{number}_page"), size=9.6)

    doc.add_page_break()
    add_center_title(doc, "List of Figures")
    for number, title, _ in FIGURES:
        add_contents_line(doc, f"{number}: {title}", page_label(page_map, f"{number}_page"), size=9.5)

    spacer = doc.add_paragraph()
    spacer.paragraph_format.space_before = Pt(14)
    spacer.paragraph_format.space_after = Pt(0)
    add_center_title(doc, "List of Algorithms")
    for number, title in ALGORITHMS:
        add_contents_line(doc, f"{number}: {title}", page_label(page_map, f"{number}_page"), size=9.8)


def add_chapter_1(doc):
    add_chapter_title(doc, 1, "Introduction")
    add_heading(doc, "1.1 PROBLEM STATEMENT", level=1)
    add_body(doc, "Freshwater ponds, lakes and reservoirs accumulate floating weeds and solid waste through nutrient runoff, seasonal growth, wind and human activity. Dense mats of water hyacinth and similar plants can obstruct access, reduce light penetration and complicate routine maintenance. Manual collection is labour-intensive and exposes workers to polluted water, sharp debris and difficult shoreline conditions. Small surface vehicles offer a way to inspect and service bounded water bodies, but a useful autonomous system must perceive scattered objects, plan around obstacles, approach targets, collect material and report what happened.")
    add_body(doc, "The engineering problem addressed by AquaClean is to design a reproducible simulation system that coordinates those capabilities in a single ROS 2 stack. The robot must not simply steer towards every detection: it must distinguish weeds, waste and non-collectable obstacles; account for route cost and confidence; avoid getting trapped by narrow passages or clutter; stop or unload when its simulated resources reach limits; and record failures as well as successes. A controlled simulation allows scenario difficulty, object placement and fault conditions to be varied without placing an unvalidated vehicle in a real pond.")

    add_heading(doc, "1.2 OBJECTIVES", level=1)
    add_body(doc, "The primary objective is to develop a modular autonomous water-surface cleaning system whose perception, planning, collection and evaluation components can be tested independently and as an integrated mission. The specific objectives are:")
    for item in [
        "Create a catamaran-style robot description and a bounded pond world with simulated camera, lidar, odometry and inertial sensing.",
        "Generate reproducible scenarios containing floating weeds, waste, obstacles and a dock; reject invalid placements and unreachable targets.",
        "Detect candidate objects and associate detections with range and bearing for navigation and mission management.",
        "Prioritise targets, navigate with obstacle-aware planning and use a finite-state machine to approach, collect, recover and return.",
        "Model bin capacity, battery depletion and probabilistic collection so that mission constraints affect robot behaviour.",
        "Provide a local dashboard, structured logs and an evaluation harness with pre-defined metrics and repeatable seeds.",
    ]:
        add_bullet(doc, item)

    add_heading(doc, "1.3 MOTIVATION AND SCOPE", level=1)
    add_body(doc, "The motivation is twofold: reduce reliance on hazardous or repetitive manual collection, and make autonomous water-surface maintenance measurable before hardware deployment. Simulation is particularly useful for testing failure cases that are difficult to stage safely in the field, such as a blocked approach, a missed intake, a low battery during a route, or a full collection bin. ROS 2 provides distributed communication and reusable packages; Gazebo supplies a physics and sensor environment; and Nav2 provides established planning and behaviour-tree interfaces [1–4].")
    add_body(doc, "The project scope is a bounded, single-robot pond simulation. It covers scenario generation, perception, localisation inputs, navigation, target selection, simulated collection, mission monitoring and batch evaluation. It does not claim to model fluid dynamics, bio-ecological impact, real debris mass or actual collection forces. Multi-robot coordination, autonomous water-quality sampling, real hardware, shoreline docking under waves and long-term field trials are outside this report’s validated scope. Physical deployment would require a safety case, watertight hardware, validated propulsion and intake design, remote emergency stop, and environmental approvals.")

    add_heading(doc, "1.4 SYSTEM OVERVIEW", level=1)
    add_body(doc, "AquaClean is organised as a ROS 2 workspace. Gazebo Harmonic hosts a 30 m × 30 m pond world and a differential-thrust catamaran model. A ROS–Gazebo bridge exposes simulated sensor and control interfaces. The perception node processes camera frames with either an HSV/OpenCV baseline or a trained detector interface, then uses lidar measurements to estimate target range. A mission manager consumes detections and robot state, selects a target, sends a Nav2 goal and coordinates the intake and collection service. The dashboard subscribes to mission status and events; the evaluator launches seeded batches and derives metrics from ground-truth scenario files and event logs.")
    add_body(doc, "Table 1.1 summarises the project boundary and design deliverables. The report treats the ROS package structure and system behaviour as the implementation baseline; figures identified as mock-ups illustrate intended interfaces rather than captured executions.")
    add_table(doc, "Table 1.1", "Project overview",
              ["Aspect", "Description"], [
                  ("Application", "Autonomous weed and floating-waste collection in a bounded pond simulation."),
                  ("Robot", "Catamaran-style surface vehicle with RGB camera, 2D lidar, IMU, odometry, intake and finite bin."),
                  ("Core stack", "ROS 2 Jazzy, Gazebo Harmonic, ros_gz bridge, Nav2 and Python/C++ nodes."),
                  ("Mission loop", "Perceive → score/order → navigate → align → collect → update resources → repeat or return."),
                  ("Team", "J. Tanay Karthik (2451-23-751-014); Md. Abdul Rafay (2451-23-751-027); N. Sri Vardhan Rao (2451-23-751-047)."),
                  ("Evaluation", "Seeded scenarios, fault injection, coverage / collection / detection / navigation / RTF metrics."),
                  ("Evidence boundary", "Generated interface images and plot values are illustrative; no live-run measurements are asserted."),
              ], widths=[1.25, 4.95], font_size=8.8)

    add_heading(doc, "1.5 REQUIREMENTS", level=1)
    add_heading(doc, "1.5.1 Hardware requirements", level=2)
    add_body(doc, "The system is simulation-first and does not require a physical vessel. A development host should have enough memory and disk for ROS 2, Gazebo, model assets and repeated scenario logs. Resource use depends on rendering, sensor rates and the number of entities; headless execution is preferred for batch experiments.")
    add_table(doc, "Table 1.2", "Hardware requirements",
              ["Component", "Development baseline", "Notes"], [
                  ("Architecture", "64-bit x86_64", "Ubuntu 24.04 host or compatible virtualised environment."),
                  ("Processor", "4-core CPU or better", "More cores improve parallel batch evaluation."),
                  ("Memory", "16 GB recommended", "8 GB may run a minimal headless scene; GUI and training need more."),
                  ("Storage", "20 GB free minimum; 40 GB preferred", "ROS packages, simulator, model cache, build and result artifacts."),
                  ("Graphics", "OpenGL-capable GPU recommended", "Software rendering can be used for headless or modest scenes."),
                  ("Network", "Optional after dependencies are installed", "Offline execution is possible with cached packages and model weights."),
              ], widths=[1.2, 1.65, 3.35], font_size=8.4)

    add_heading(doc, "1.5.2 Software requirements", level=2)
    add_table(doc, "Table 1.3", "Software requirements",
              ["Software", "Version / role"], [
                  ("Operating system", "Ubuntu 24.04 LTS; native, WSL2 with GUI support, or rootless Podman container."),
                  ("ROS 2", "Jazzy Jalisco; rclcpp / rclpy, launch, rosbag2 and standard message packages."),
                  ("Simulator", "Gazebo Harmonic with ros_gz_sim and ros_gz_bridge."),
                  ("Navigation", "Nav2 planner, controller, costmaps, lifecycle and behaviour-tree components."),
                  ("Perception", "OpenCV baseline; optional ONNX Runtime / Ultralytics-compatible YOLOv8n weights."),
                  ("Monitoring", "FastAPI or equivalent local service, browser interface, WebSocket status stream."),
                  ("Build and test", "colcon, CMake, pytest / ament, rosdep, Git and Python 3."),
              ], widths=[1.35, 4.85], font_size=8.5)

    add_heading(doc, "1.6 TECHNOLOGY STACK", level=1)
    add_body(doc, "ROS 2 nodes are selected to keep simulation, perception, planning and mission control loosely coupled. Gazebo Harmonic is the simulation target, with the ros_gz integration for clock, sensor and entity interfaces [2, 3]. Nav2 supplies a lifecycle-managed navigation stack and action interface [4]. OpenCV provides a deterministic colour-segmentation baseline; YOLOv8n is a compact alternative for classifying weeds, waste and obstacles where a representative training set is available [5, 6].")
    add_table(doc, "Table 1.4", "Technology stack summary",
              ["Layer", "Technology", "Purpose"], [
                  ("Operating environment", "Ubuntu 24.04 + Podman / WSL2 option", "Reproducible development and execution environment."),
                  ("Middleware", "ROS 2 Jazzy / DDS", "Typed messages, actions, services, lifecycle and launch."),
                  ("Simulation", "Gazebo Harmonic / SDF", "Pond world, robot, sensor streams and entity services."),
                  ("Navigation", "Nav2 + costmap plugins", "Goal planning, control, obstacle avoidance and recovery."),
                  ("Perception", "OpenCV; optional YOLOv8n", "Baseline and learned object-detection alternatives."),
                  ("Evaluation", "Python, CSV/JSONL, matplotlib", "Seeded batch runner, metric aggregation and figures."),
              ], widths=[1.25, 2.0, 2.95], font_size=8.4)

    add_heading(doc, "1.7 CHAPTER SUMMARY", level=1)
    add_body(doc, "This chapter defined the water-surface cleaning problem, project objectives and simulation boundary. The system combines a sensor-equipped surface robot, seeded pond scenarios, ROS 2 autonomy, a dashboard and quantitative evaluation. Hardware and software requirements were stated as development guidance rather than measured resource guarantees. The next chapter reviews the technical foundations and identifies the integration gap addressed by AquaClean.")


def add_chapter_2(doc):
    doc.add_page_break()
    add_chapter_title(doc, 2, "Literature Review")
    add_heading(doc, "2.1 AUTONOMOUS SURFACE CLEANING", level=1)
    add_body(doc, "Autonomous surface vehicles are used for mapping, inspection, water-quality sampling and environmental monitoring. Their advantages include repeatable routes, access to shallow or hazardous areas and the ability to collect spatially indexed observations. Environmental-monitoring robotics has been studied across marine and freshwater contexts, with system designs constrained by weather, communication, energy, sensing and deployment cost [7]. A cleanup vehicle adds a manipulation-like interaction: the platform must bring floating material into a capture region and verify whether it was collected.")
    add_body(doc, "A surface-cleaning mission is therefore a coupled perception and logistics problem. Weed patches may be extended or deformable, whereas bottles and other waste objects may be compact and partially occluded. A target should be approached from a safe heading and speed, and intake success depends on relative pose, target shape and actuator state. Since a simulation cannot fully reproduce water currents or entanglement, these effects are represented as parameterised probabilities and fault cases rather than claims of hydrodynamic fidelity.")

    add_heading(doc, "2.2 ROS 2 AND SIMULATION", level=1)
    add_body(doc, "ROS 2 uses a distributed publish–subscribe and request–response model with DDS implementations underneath. Nodes can communicate through topics for continuous sensor or state streams, services for short operations and actions for long-running work that needs feedback and cancellation [1]. These patterns fit the project: camera, lidar and odometry are topics; entity spawn/remove operations are services; navigation goals are actions. ROS 2 QoS policies allow sensor streams to use best-effort delivery while mission events and configuration use reliable delivery when appropriate.")
    add_body(doc, "Gazebo provides a physics-based environment, sensor plugins, model descriptions and world files that can be run with or without a graphical client [2, 3]. A simulator–ROS bridge translates messages and simulation time. The distinction between simulation and ROS time must be handled explicitly: nodes use /clock, launch sequencing waits for the bridge and simulator services, and Nav2 uses a consistent clock source. Deterministic random seeds and saved scenario metadata are essential for debugging and repeated evaluation.")

    add_heading(doc, "2.3 PERCEPTION AND NAVIGATION", level=1)
    add_body(doc, "Classical colour segmentation is useful where the visual domain is controlled. An HSV threshold can identify green vegetation candidates, followed by morphology and connected-component analysis. Its limitations include illumination changes, water reflections, shadows and green non-target objects. A convolutional object detector can learn shape and texture cues across classes, but it requires labelled data, validation across scenarios and a deployment strategy for model versions [5, 6]. For AquaClean, both approaches share a Detection message so that downstream mission logic is independent of detector choice.")
    add_body(doc, "Image detections alone provide angular direction but not reliable metric distance. A planar lidar can estimate range by projecting scan samples into the camera field of view and selecting returns near the detection bearing; calibration and synchronization errors can cause mismatches. Nav2 separates global planning, local control, costmaps and recovery behaviour. A static map describes pond boundaries, while obstacle and weed layers represent currently observed hazards and target regions. A* and related heuristic graph-search methods provide a foundation for path planning [8]; Nav2 packages these ideas with configurable planners and controllers [4]. The limited 2-opt route-improvement pass follows a classical local-exchange heuristic [9].")

    add_heading(doc, "2.4 COMPARISON AND RESEARCH GAP", level=1)
    add_body(doc, "Many existing demonstrations focus on one component—surface-vehicle hardware, a detector, a path planner or a simulator—rather than a repeatable end-to-end software workflow that exposes failures and resource limits. AquaClean’s contribution in this project is the integration design: seeded scenarios and ground truth feed a common ROS 2 mission loop; perception is swappable; collection has an explicit state and success event; and the evaluator can compare runs across difficulty levels. The design is intended as an academic simulation baseline, not a claim of novelty in the underlying algorithms.")
    add_table(doc, "Table 2.1", "Comparison of related approaches and project gap",
              ["Approach", "Strength", "Typical limitation", "AquaClean response"], [
                  ("Manual surface skimming", "Direct, flexible removal", "Labour and exposure; limited repeatability", "Automated simulation missions and event logs."),
                  ("Single perception demo", "Measures detector behaviour", "Does not establish navigation or collection", "Detector output feeds a complete mission state machine."),
                  ("Generic mobile-robot navigation", "Mature planning and control", "Usually assumes ground contact and static occupancy maps", "Adapted bounded-world model with water-surface targets and custom layers."),
                  ("Ad hoc simulator scene", "Fast visual demonstration", "Hard to reproduce or compare", "Seeded placements, saved truth and batch metrics."),
                  ("AquaClean design", "End-to-end modular baseline", "Fluid dynamics and empirical performance remain unvalidated", "Explicit assumptions, fault cases and evidence limits."),
              ], widths=[1.28, 1.45, 1.75, 1.72], font_size=7.8)

    add_heading(doc, "2.5 CHAPTER SUMMARY", level=1)
    add_body(doc, "The reviewed foundations support a ROS 2 and Gazebo implementation with modular perception, navigation and mission control. The key system gap is reproducible end-to-end evaluation of sensing, target selection, collection outcomes and resource limits in one simulation workflow. The following chapter translates this gap into architecture, interfaces, data design and algorithms.")


def add_chapter_3(doc):
    doc.add_page_break()
    add_chapter_title(doc, 3, "System Design")
    add_heading(doc, "3.1 SYSTEM ARCHITECTURE", level=1)
    add_body(doc, "AquaClean is divided into monitoring, autonomy, perception, ROS 2 bridge and simulation layers. The pond world and robot produce camera, lidar, odometry and inertial streams. The bridge exposes these interfaces to ROS 2, where perception publishes detections and a weed costmap layer. Nav2 plans and controls the robot. The mission manager selects a target, sends a navigation action and coordinates collection. A monitoring layer presents status and events and runs seeded batch evaluation. Figure 3.1 shows the logical architecture; it is a design diagram, not a runtime topology capture.")
    add_figure(doc, "Figure 3.1", "System architecture", "fig_architecture.png")
    add_body(doc, "The design favours explicit interfaces over shared mutable state. Mission status is published as a compact message; collection results are emitted as events; simulator entity operations are isolated behind services. This allows the detector or dashboard implementation to change without redesigning mission sequencing. ROS 2 actions are used for navigation because goals have duration, feedback and cancellation semantics [1].")

    add_heading(doc, "3.2 DATA FLOW AND ROS INTERFACES", level=1)
    add_body(doc, "At the system boundary, an operator supplies a seed, difficulty and mission command. Gazebo supplies the simulated environment and sensor streams. AquaClean returns state, events and evaluation artifacts. Figure 3.2 presents the context view. The level-1 decomposition in Figure 3.3 separates scenario generation, perception, mission planning, navigation, collection and monitoring. Ground-truth scenario data is kept distinct from online detections: it is used for validation and metrics, not exposed to the target selector as an unrealistically perfect live sensor.")
    add_figure(doc, "Figure 3.2", "Level 0 data-flow diagram (context diagram)", "fig_dfd0.png")
    add_figure(doc, "Figure 3.3", "Level 1 data-flow diagram", "fig_dfd1.png")
    add_table(doc, "Table 3.1", "Module input and output summary",
              ["Module", "Input", "Output"], [
                  ("Scenario generator", "Seed, difficulty, world bounds", "Scenario YAML, entity spawn requests, ground truth."),
                  ("Perception", "Camera image, lidar scan, calibration", "Class, bounding box, confidence, range and bearing."),
                  ("Mission planner", "Detections, robot pose, resources, mission config", "Selected target, Nav2 goal, state and recovery request."),
                  ("Navigation", "Goal, map, costmaps, odometry", "Velocity command, path, feedback and result."),
                  ("Collection controller", "Target pose, intake command, bin state", "Success/failure event, bin update and actuator state."),
                  ("Monitor/evaluator", "Status, events, scenario truth, run metadata", "Dashboard stream, CSV/JSONL and aggregate metrics."),
              ], widths=[1.35, 2.2, 2.65], font_size=8.2)

    add_heading(doc, "3.2.1 ROS 2 topics, actions and services", level=2)
    add_body(doc, "Names are relative to the robot namespace so that a later multi-robot extension can remap them without changing node internals. Exact custom message definitions belong in aqua_msgs. Sensor topics use sensor-data QoS; status topics are reliable and transient-local where a late dashboard needs the latest state [10]. The navigation action is delegated to Nav2 rather than implemented as a custom motion protocol.")
    add_table(doc, "Table 3.2", "ROS 2 topics, actions and services",
              ["Interface", "Type / direction", "Purpose"], [
                  ("/camera/image_raw", "Image topic → perception", "Simulated RGB camera frames."),
                  ("/scan", "LaserScan topic → fusion / Nav2", "Range sensing, obstacle layer and detection association."),
                  ("/odom, /imu/data", "Odometry / IMU topics", "Robot motion estimate and sensor orientation."),
                  ("/detections", "DetectionArray topic", "Class, confidence, bbox, range, bearing and timestamp."),
                  ("/mission_status", "MissionStatus topic", "State, active target, battery, bin fill and queue size."),
                  ("/navigate_to_pose", "Nav2 action", "Goal, feedback, cancel and navigation result."),
                  ("/spawn_entity, /remove_entity", "Gazebo services", "Seeded scenario construction and simulated collection."),
                  ("/collection/attempt", "Custom ROS 2 action", "Bounded intake attempt with feedback, cancellation and a CollectionEvent result."),
              ], widths=[1.65, 1.65, 2.9], font_size=8.0)

    add_heading(doc, "3.3 UML AND DEPLOYMENT DESIGN", level=1)
    add_body(doc, "The use-case diagram summarises operator and simulator interactions. The operator configures a scenario, starts or stops a mission and reviews status; the simulator supplies sensor frames and accepts entity/control operations. Figure 3.4 avoids implying that a human directly controls every low-level motion command.")
    add_figure(doc, "Figure 3.4", "AquaClean use-case diagram", "fig_usecase.png")
    add_body(doc, "The class view in Figure 3.5 identifies the main responsibilities: a mission manager, scenario generator, target selector, detector interface, collection controller, dashboard server and evaluator. ROS nodes may implement these classes in separate processes; the diagram describes responsibility and dependency, not a requirement that every class share one executable. The sequence in Figure 3.6 follows one target from scenario generation through detection, navigation, collection and status publication.")
    add_figure(doc, "Figure 3.5", "Core class diagram", "fig_class.png")
    add_figure(doc, "Figure 3.6", "Mission execution sequence diagram", "fig_sequence.png")
    add_body(doc, "The activity diagram in Figure 3.7 includes coverage fallback, blocked-path replanning, intake alignment, retry and resource-triggered return. Each retry is bounded; a target that repeatedly fails is marked unavailable for the current mission rather than creating an infinite loop. Figure 3.8 presents the deployment target: Gazebo, ROS 2 nodes, dashboard server and evaluator run in one Ubuntu environment, while Gazebo GUI, RViz2 and browser clients may be separate desktop processes.")
    add_figure(doc, "Figure 3.7", "Mission activity diagram", "fig_activity.png")
    add_figure(doc, "Figure 3.8", "Deployment view", "fig_deployment.png")

    add_heading(doc, "3.4 DATA STORAGE DESIGN", level=1)
    add_body(doc, "The simulation is stateless across runs except for saved configuration and output artifacts. Each run is assigned a run_id derived from timestamp, scenario seed and difficulty. Scenario truth is written before launch; event logs use append-only JSON Lines during execution; metrics are written as one CSV row per run and aggregated separately. This separation makes a run auditable and avoids treating a dashboard cache as authoritative experimental data.")
    add_table(doc, "Table 3.3", "Scenario, runtime and evaluation data",
              ["Artifact", "Format / location", "Key fields and retention"], [
                  ("Scenario", "YAML, config/scenarios/", "Seed, difficulty, bounds, entity IDs/classes/poses, dock and validation result."),
                  ("Runtime events", "JSONL, results/<run_id>/events.jsonl", "Timestamp, event type, target, state, result, reason and relevant values."),
                  ("Run summary", "CSV, results/summary.csv", "Run ID, seed, difficulty, coverage, collection, path, recovery and RTF metrics."),
                  ("ROS bag", "Optional rosbag2 directory", "Selected topics for debugging; large files are retained only for chosen runs."),
                  ("Dashboard state", "In-memory with optional snapshot", "Current mission state; not the source of truth for offline metrics."),
              ], widths=[1.25, 2.25, 2.7], font_size=8.2)

    add_heading(doc, "3.5 PROPOSED ALGORITHMS", level=1)
    add_body(doc, "The algorithms below are deliberately small and bounded. They describe the project logic rather than replacing established Nav2 planners. Target ordering uses a greedy score followed by a limited 2-opt pass; scenario validation uses grid flood-fill; collection success is a configurable probability model. The parameters must be calibrated against controlled simulation runs before any performance conclusion is drawn.")
    add_algorithm(doc, "Algorithm 1", "Target scoring and route ordering", [
        "Input: detections D, robot pose p, target history H; output: ordered target tour T.",
        "Discard detections below confidence threshold or marked unavailable after bounded retries.",
        "For each target d, compute score = w_c·confidence + w_s·size + w_t·type_priority - w_r·range - w_f·recent_failure.",
        "Select the highest-score target as the initial tour endpoint; repeat greedily using score minus travel_cost.",
        "For at most K passes, test 2-opt edge swaps; keep a swap only when total route cost decreases.",
        "Return the resulting target order; replan when a new obstacle or mission event invalidates it.",
    ])
    add_algorithm(doc, "Algorithm 2", "Reachability validation by grid flood-fill", [
        "Input: occupancy grid G, free start cell s, candidate target cells Q.",
        "Mark every cell unknown; initialise queue with s and mark s visited.",
        "While queue is non-empty: pop cell c and inspect its four or eight neighbours.",
        "For each in-bounds free neighbour n not visited: mark n visited and append n to queue.",
        "Keep candidate q only if its cell is visited and its clearance exceeds the safety margin.",
        "Return reachable candidates and the validation summary for the scenario manifest.",
    ])
    add_algorithm(doc, "Algorithm 3", "Probabilistic collection attempt", [
        "Input: target class c, relative range r, heading error e, intake state a, retry count k.",
        "If intake is disabled, target is outside capture range or bin is full: return failure(reason).",
        "Compute p = clamp(p0[c] · exp(-αr) · max(0, cos(|e|))^β · g(k), p_min, p_max).",
        "Draw u from the run-seeded random generator; success is u < p.",
        "On success, increment class-weighted bin fill and emit CollectionEvent(success=true).",
        "Otherwise emit failure(reason); retry with a bounded angle/approach change or blacklist target.",
    ])

    add_heading(doc, "3.6 RISK ANALYSIS AND PROJECT PLAN", level=1)
    add_body(doc, "The major risks concern simulation fidelity, dependency compatibility, detector bias, navigation deadlocks and misleading evaluation. Mitigations prioritise reproducible seeds, minimal interfaces, headless smoke tests, bounded mission retries and explicit evidence labels. The project schedule is a planning baseline for the 2026–27 academic year; dates are indicative and should be revised to match actual review milestones.")
    add_table(doc, "Table 3.4", "Project risks and mitigation",
              ["Risk", "Impact", "Mitigation / evidence"], [
                  ("Gazebo/ROS version mismatch", "Build or bridge failure", "Pin Ubuntu 24.04 + Jazzy + Harmonic; validate a minimal launch in CI."),
                  ("Synthetic sensor-to-camera misalignment", "Incorrect range association", "Document calibration; include timestamp and bearing gates; test known poses."),
                  ("Detector domain gap", "Missed or false targets", "Keep HSV baseline; vary lighting and appearance; report per-class precision/recall."),
                  ("Planner stalls around weed costmap", "Mission timeout", "Bound retries, clear/replan, and distinguish obstacle costs from target costs."),
                  ("Unrepeatable results", "Weak comparison", "Store seed, versions, parameters and logs; run repeated seeds and report variance."),
                  ("Mock-up mistaken for evidence", "Overstated claims", "Label all illustrative figures and synthetic values; replace only with captured artifacts."),
              ], widths=[1.55, 1.55, 3.1], font_size=8.0)
    add_table(doc, "Table 3.5", "Project plan and milestones",
              ["Phase", "Indicative period", "Deliverable / review gate"], [
                  ("Requirements and literature", "Aug–Sep 2026", "Scope, metrics, interface and risk baseline."),
                  ("Workspace and world", "Sep–Oct 2026", "Pinned environment, robot model, pond world and seeded generator."),
                  ("Perception and navigation", "Oct–Nov 2026", "Detector interface, Nav2 configuration and obstacle/weed layers."),
                  ("Mission and collection", "Nov–Dec 2026", "State machine, resource limits, collection service and recovery."),
                  ("Dashboard and evaluation", "Dec 2026–Jan 2027", "Status UI, event records, batch runner and metric definitions."),
                  ("Integration and report", "Jan–Feb 2027", "Repeated runs, analysis, test evidence, final review and documentation."),
              ], widths=[1.55, 1.35, 3.3], font_size=8.1)
    add_figure(doc, "Figure 3.9", "Project schedule (Gantt chart)", "fig_gantt.png")
    add_body(doc, "Chapter 3 defined the modular ROS 2 architecture, key flows and interfaces, data artifacts, core algorithms, risks and schedule. The next chapter describes how the modules fit together in the implementation baseline and how illustrative outputs should be interpreted.")


def add_chapter_4(doc):
    doc.add_page_break()
    add_chapter_title(doc, 4, "Implementation and Results")
    add_heading(doc, "4.1 WORKSPACE AND SIMULATION", level=1)
    add_body(doc, "The AquaClean implementation is organized as a colcon workspace for Ubuntu 24.04 with ROS 2 Jazzy and Gazebo Harmonic. The selected delivery path is a rootless Podman development container or an equivalent native/WSL2 environment; the simulator and ROS packages remain visible to the same user namespace. Container images pin package repositories and versions so that model assets, bridges and Nav2 behaviour can be reproduced. GUI clients support interactive review, while CI and batch evaluation run headlessly.")
    add_body(doc, "The workspace is partitioned by responsibility. Interface definitions are kept in aqua_msgs; robot geometry and sensor frames in aqua_description; world launch and bridge configuration in aqua_gazebo; deterministic object placement in aqua_world_gen; and autonomy, monitoring and evaluation in separate packages. Table 4.1 defines the complete workspace boundary. It gives each test target a small dependency surface and permits the simulator to be replaced without rewriting mission logic.")
    add_table(doc, "Table 4.1", "Workspace package responsibilities",
              ["Package", "Responsibility", "Principal artifacts"], [
                  ("aqua_msgs", "Shared ROS 2 contracts", "DetectionArray, MissionStatus, CollectionEvent and mission services."),
                  ("aqua_description", "Robot model and frames", "URDF/Xacro or SDF model, sensor links, intake joint and RViz assets."),
                  ("aqua_gazebo", "World, bridge and launch", "Pond world, physics, Gazebo launch, ros_gz mappings and entity services."),
                  ("aqua_world_gen", "Seeded scenario creation", "Placement, bounds/overlap checks, grid reachability and YAML truth."),
                  ("aqua_perception", "Object detection and fusion", "HSV baseline, detector adapter, lidar association and debug image."),
                  ("aqua_navigation", "Nav2 configuration", "Frames, costmaps, planner/controller parameters and recovery tree."),
                  ("aqua_mission", "Autonomy and collection", "FSM, target selector, collection model, battery/bin and fault injector."),
                  ("aqua_dashboard", "Operator monitoring", "Local API, WebSocket events and browser dashboard."),
                  ("aqua_eval / aqua_bringup", "Batch evaluation and system launch", "Run harness, metric scripts, launch composition and profiles."),
              ], widths=[1.55, 1.75, 2.8], font_size=7.8)

    add_heading(doc, "4.1.1 Pond world and surface robot", level=2)
    add_body(doc, "The pond is represented as a flat bounded workspace with walls, a dock region, weed patches, floating waste and non-collectable obstacles. Objects are spawned from a scenario manifest containing fixed identifiers and poses. Difficulty levels vary density, clustering, occlusion and obstacle placement while preserving a known free start-to-target route when the scenario is marked valid. The world is intentionally not a fluid simulation: the flat surface is a convenient reference plane and the vehicle is driven by a simplified velocity interface.")
    add_body(doc, "The catamaran model uses two hull primitives, a base frame, a camera mast, a planar lidar and an intake assembly. Sensor plugins publish at documented rates and use stable frame IDs. The commanded motion is limited by maximum linear and angular velocity. A simulated battery drains as a function of elapsed time and commanded effort; the bin fill is a class-weighted capacity value. These models provide control-flow and resource-limit behaviour, not validated estimates of real vessel energy or payload.")
    add_figure(doc, "Figure 4.1", "Gazebo pond simulation view (illustrative mock-up)", "fig_gazebo.png")

    add_heading(doc, "4.2 PERCEPTION PIPELINE", level=1)
    add_body(doc, "The perception node accepts RGB frames and a LaserScan stream. The baseline detector converts pixels to HSV, thresholds candidate green vegetation or neutral waste regions, performs morphological cleanup, extracts connected components and applies minimum-area and aspect-ratio filters. The learned detector adapter exposes the same output schema and can load a YOLOv8n-compatible ONNX model when weights and labelled validation data are available. Runtime parameters include detector mode, confidence threshold, class map and image topic.")
    add_body(doc, "For each bounding box, the detector estimates a horizontal bearing using the camera intrinsics. Range fusion selects lidar returns in a configurable angular window around that bearing and rejects invalid or distant samples. A median or trimmed mean reduces sensitivity to a single outlier. The result is associated with a timestamp and confidence; the mission manager rejects stale detections and does not treat the optional ground-truth entity pose as a sensor input. Figure 4.2 shows the intended Nav2 visualisation, while Figure 4.3 illustrates the detection overlay. Both are explicitly mock-ups.")
    add_figure(doc, "Figure 4.2", "RViz2 navigation view (illustrative mock-up)", "fig_rviz.png")
    add_figure(doc, "Figure 4.3", "Perception and detection overlay (illustrative mock-up)", "fig_perception.png")

    add_heading(doc, "4.3 NAVIGATION AND MISSION CONTROL", level=1)
    add_body(doc, "Nav2 is configured with the map and odometry frames, a global planner, a local controller, global and rolling costmaps, obstacle sources and bounded recovery behaviour. The robot footprint approximates the catamaran hull and intake clearance. Weed targets are not indiscriminately inflated as lethal obstacles: the mission planner computes a safe approach pose and the custom layer distinguishes target attraction or traversability costs from collision hazards. Controller limits are kept conservative so that a target approach can be cancelled if the perception estimate changes.")
    add_body(doc, "The mission manager is a finite-state machine. It begins in INIT, validates the world and waits for sensors, then SCAN collects detections. SELECT scores and orders candidates; NAVIGATE sends a Nav2 action; ALIGN positions the intake; COLLECT performs a bounded attempt; and UPDATE records the event and resource state. RECOVERY handles blocked paths, stale detections and failed collection. RETURN navigates to the dock when the bin or battery crosses a configured limit, after which the mission may unload, charge or terminate. Table 4.2 defines the state transitions.")
    add_table(doc, "Table 4.2", "Mission finite-state machine",
              ["State", "Entry / action", "Exit condition"], [
                  ("INIT", "Check parameters, services and sensor readiness.", "Ready → SCAN; otherwise bounded wait then ERROR."),
                  ("SCAN", "Refresh detections and update target queue.", "Candidates → SELECT; none → COVERAGE or DONE."),
                  ("COVERAGE", "Sweep reachable unvisited cells when object detections are absent.", "New targets → SELECT; sweep complete → SCAN or DONE."),
                  ("SELECT", "Score candidates and choose a feasible target.", "Target → NAVIGATE; no target → SCAN / DONE."),
                  ("NAVIGATE", "Send NavigateToPose and monitor feedback.", "Reached → ALIGN; blocked/timeout → RECOVERY."),
                  ("ALIGN / COLLECT", "Align intake, activate it, run one attempt.", "Event → UPDATE; invalid target → RECOVERY."),
                  ("UPDATE", "Write event, update bin/battery and target history.", "Limits reached → RETURN; otherwise SELECT."),
                  ("RECOVERY", "Cancel, clear/replan, back off or retry at new angle.", "Retry budget available → SELECT; exhausted → mark target and continue."),
                  ("RETURN / DONE", "Navigate to dock, unload/charge, or end mission.", "Resource restored and work remains → SCAN; else terminal state."),
              ], widths=[1.25, 2.6, 2.25], font_size=7.9)

    add_heading(doc, "4.3.1 Collection and fault handling", level=2)
    add_body(doc, "Collection is an explicit event rather than an assumption that reaching a waypoint equals success. The attempt model checks target range, heading error, intake state and bin capacity; a seeded random draw determines success according to the configured target-class probability. On success, the entity is removed from the simulated world and a CollectionEvent is written. On failure, the reason is retained and a limited recovery is attempted. A target that exceeds its retry budget is marked unavailable for the current run so that the robot can make progress elsewhere.")
    add_table(doc, "Table 4.3", "Fault-injection scenarios",
              ["Scenario", "Injection", "Expected safe behaviour"], [
                  ("Tangled weed", "Reduce collection probability or force first attempt to fail.", "Log failure, adjust approach angle, retry within budget."),
                  ("Blocked path", "Insert an obstacle into the planned corridor.", "Cancel stale goal, replan or mark target temporarily unreachable."),
                  ("Stale detection", "Delay or suppress updates for the active target.", "Stop approach, rescan, and avoid using expired pose data."),
                  ("Full bin", "Set bin fill to capacity before a collection attempt.", "Reject collection and transition to RETURN / unload."),
                  ("Low battery", "Drain below configured return threshold.", "Cancel new targets and return to the dock using a feasible route."),
                  ("Bridge/service loss", "Stop a required Gazebo service or bridge topic.", "Report degraded state, pause safely and fail the run with reason."),
              ], widths=[1.35, 2.25, 2.5], font_size=7.9)

    add_heading(doc, "4.4 DASHBOARD AND EVALUATION", level=1)
    add_body(doc, "The dashboard is a local operator view rather than a second mission controller. It displays the current state, target, progress, battery, bin fill, detections, path summary, recent events and simulator status. A WebSocket carries updates; a small HTTP API serves the page and run metadata. The browser does not publish velocity commands. Mission control remains in ROS 2, which keeps the interface read-only except for explicit start, stop and configuration requests.")
    add_body(doc, "The batch evaluator launches N seeded runs for each difficulty, records configuration and software versions, and aggregates metrics only after a run terminates. The metric definitions in Table 4.4 are intended to prevent ambiguous claims such as ‘cleaned area’ without a stated denominator. Before an actual evaluation, thresholds, object weights and map resolution should be frozen and reported. Figure 4.4 is a dashboard mock-up and Figure 4.5 uses synthetic example values to demonstrate the analysis layout, not to assert measured performance.")
    add_table(doc, "Table 4.4", "Evaluation metrics and operational definitions",
              ["Metric", "Definition", "Interpretation"], [
                  ("Area coverage", "Visited free-grid area ÷ reachable free-grid area × 100%.", "Measures exploration/coverage, not removal."),
                  ("Collection rate", "Successfully removed collectable entities ÷ collectable entities × 100%.", "Report by class and difficulty."),
                  ("Detection precision / recall", "TP/(TP+FP) and TP/(TP+FN), matched to time-aligned truth.", "Report confidence threshold and matching radius."),
                  ("Path efficiency", "Reference shortest feasible path length ÷ executed distance.", "A value near 1 indicates less detour under the chosen map."),
                  ("Recovery count / completion", "Number of recovery events and fraction of runs reaching a terminal goal.", "Separate recoverable events from run failures."),
                  ("Real-time factor", "Simulated elapsed time ÷ wall-clock elapsed time.", "Report host, rendering mode and entity count."),
              ], widths=[1.3, 3.0, 1.8], font_size=7.9)
    add_figure(doc, "Figure 4.4", "Mission-control dashboard (illustrative mock-up)", "fig_dashboard.png")
    add_figure(doc, "Figure 4.5", "Representative evaluation charts using synthetic example data", "fig_eval.png")

    add_heading(doc, "4.5 REPRESENTATIVE RESULTS", level=1)
    add_body(doc, "The figures in this chapter are generated from vector artwork and chart scripts for report layout and design review. The dashboard numbers, detector rows, simulated timestamps and terminal output are deliberately illustrative. The evaluation plot is generated from a seeded synthetic distribution to show the intended comparison across difficulty groups. It is not a simulator run, a trained-model benchmark or evidence that a target acceptance threshold has been met.")
    add_body(doc, "An empirical result set should include a manifest with the commit identifier, package versions, host configuration, scenario seeds, difficulty parameters, detector weights and Nav2 configuration. For each difficulty, at least 20 independent seeds are proposed as a starting point, with median, interquartile range and failure count reported. Detection metrics should be computed on held-out frames, while mission metrics should use complete runs. These two forms of evidence answer different questions and should not be combined into one score without a defined weighting scheme.")
    add_body(doc, "The expected qualitative outcome is a system that can complete simple seeded scenes, detect and navigate to selected targets, record both successful and failed collection attempts, and enter a safe return state when resources are low. Whether those behaviours are reliable, how they scale with scene density and which detector performs better remain empirical questions for execution of the test plan in Chapter 5.")


def add_chapter_5(doc):
    doc.add_page_break()
    add_chapter_title(doc, 5, "Testing")
    add_heading(doc, "5.1 TESTING APPROACH", level=1)
    add_body(doc, "Testing is organised from isolated algorithm checks to complete seeded missions. Unit tests cover deterministic logic such as coordinate transforms, score ordering, state transitions, capacity limits, retry budgets and metric calculations. Package tests verify ROS message contracts, launch parameters and scenario parsing. Integration tests start Gazebo, the bridge, perception, Nav2 and mission control, then exercise a small set of known targets. System tests use repeated seeds and fault injection to examine completion, recovery and resource handling.")
    add_body(doc, "A test is considered reproducible only when its scenario seed, software versions, parameters and expected outcome are recorded. Randomized collection uses a per-run pseudo-random generator rather than global process state. Tests should assert invariants and reason codes rather than overfit to exact wall-clock timing. For simulator integration, tolerances are required for path length, detection association and state transition timing. A failed test should preserve the launch log, ROS bag where useful and run manifest.")
    add_body(doc, "The terminal image in Figure 5.1 is a designed mock-up for explaining the intended output format. Its test counts, durations and fault-injection messages are not evidence of an executed test run. The test matrices below define expected checks; execution records must be attached before reporting pass rates.")
    add_figure(doc, "Figure 5.1", "Illustrative test and fault-injection terminal output (mock-up)", "fig_test_output.png")

    add_heading(doc, "5.2 TEST CASES AND ACCEPTANCE", level=1)
    add_heading(doc, "5.2.1 Unit and component tests", level=2)
    add_table(doc, "Table 5.1", "Unit-test inventory and expected checks",
              ["Group", "Example tests", "Expected assertion"], [
                  ("Scenario generator", "Seed determinism; bounds; overlap; flood-fill reachability.", "Same seed yields same manifest; invalid placement is rejected with a reason."),
                  ("Perception fusion", "Bearing projection; lidar window; invalid ranges; stale frame.", "Range and bearing within tolerance; invalid/stale data is excluded."),
                  ("Target selector", "Score ordering; type priority; blocked target; 2-opt cost.", "Stable ordering for fixed input; accepted swap never increases tour cost."),
                  ("Mission FSM", "Valid transitions; timeout; cancel; retry exhaustion.", "Only allowed transitions occur; exhausted target is marked and skipped."),
                  ("Collection/resource model", "Capacity, seeded probability, battery threshold and unload.", "Bin never exceeds capacity; outcomes reproduce under fixed seed."),
                  ("Metric evaluator", "Coverage denominator; class counts; missing event fields.", "Hand-computed fixture matches output; malformed record is flagged."),
              ], widths=[1.4, 2.55, 2.15], font_size=7.8)

    add_heading(doc, "5.2.2 Integration and system tests", level=2)
    add_table(doc, "Table 5.2", "Representative integration and system test cases",
              ["ID", "Setup / action", "Expected outcome"], [
                  ("INT-01", "Launch empty valid pond and start mission.", "Nodes become active; status reports SCAN and mission terminates cleanly."),
                  ("INT-02", "Spawn one visible weed in a free corridor.", "Detection is published, a goal is sent and one collection event is recorded."),
                  ("INT-03", "Place waste behind a non-collectable obstacle.", "Obstacle is not selected for intake; planner finds a feasible approach or reports blocked."),
                  ("INT-04", "Force one collection failure then permit retry.", "Failure and retry are logged; target is removed only after success."),
                  ("SYS-01", "Fill bin or lower battery during a multi-target mission.", "New targets are paused and robot enters return/unload workflow."),
                  ("SYS-02", "Run fixed seeds at easy/medium/hard density.", "Metrics include all run IDs; failure and timeout runs are retained."),
                  ("SYS-03", "Stop bridge or suppress a required sensor stream.", "Mission reports degraded input and stops safely instead of using stale state."),
              ], widths=[0.72, 2.7, 2.68], font_size=7.7)

    add_heading(doc, "5.2.3 Acceptance checks", level=2)
    add_table(doc, "Table 5.3", "Acceptance criteria",
              ["Criterion", "Acceptance target", "Evidence required"], [
                  ("Repeatability", "Identical seed/config produces identical entity manifest.", "Manifest comparison across two launches."),
                  ("Perception interface", "Both detector modes publish the agreed DetectionArray schema.", "Recorded message sample and per-class validation report."),
                  ("Mission safety", "No unbounded retry; low battery/full bin causes return or safe terminal state.", "State/event log for injected resource conditions."),
                  ("Collection accounting", "Every target ends as collected, unavailable or not attempted with a reason.", "Ground-truth-to-event reconciliation report."),
                  ("Navigation", "Robot respects footprint and configured speed limits in tested scenes.", "Pose, cmd_vel and costmap evidence for representative runs."),
                  ("Evaluation integrity", "Run metadata and raw outcomes retained; illustrative values excluded.", "Manifest, event files, metric script version and plots."),
                  ("Dashboard consistency", "Displayed status agrees with the latest ROS MissionStatus and event stream.", "Timestamped topic/UI comparison."),
              ], widths=[1.3, 2.7, 2.1], font_size=7.6)

    add_heading(doc, "5.3 TEST LIMITATIONS", level=1)
    add_body(doc, "No captured simulator logs, executed test reports, detector weights or hardware measurements are included with this report package. Therefore, test cases and acceptance criteria are specified but not marked as passed. The test-terminal mock-up intentionally resembles a successful run for layout purposes; its counts and durations are fabricated. Likewise, the evaluation charts use synthetic examples. These artifacts must be replaced with actual outputs before they can support claims about reliability, detection accuracy, mission success or simulation throughput.")
    add_body(doc, "Even after simulation tests are executed, results will be limited by the simplified flat-water world and probabilistic collection model. A Gazebo robot may have perfect ground-truth pose while a physical vessel experiences drift, waves, current, wind, GPS error, camera glare, entangled vegetation and actuator variation. Simulation-to-reality transfer requires sensor calibration, hardware-in-the-loop tests, safe pond trials and an independent emergency-stop mechanism. The present report does not establish readiness for unsupervised field operation.")


def add_chapter_6(doc):
    doc.add_page_break()
    add_chapter_title(doc, 6, "Conclusion and Future Scope")
    add_heading(doc, "6.1 CONCLUSION", level=1)
    add_body(doc, "AquaClean presents a complete end-to-end ROS 2 implementation architecture for a simulated autonomous surface-cleaning robot. The system combines a seeded pond world, a sensor-equipped catamaran model, swappable object detection, lidar-assisted range estimation, Nav2 navigation, target ordering, an explicit collection state, resource limits, recovery behaviour, a dashboard and batch evaluation. The report details the modules, interfaces, data artifacts, algorithms, test strategy and risk controls that define the major-project implementation.")
    add_body(doc, "The key engineering decision is to treat collection and evaluation as first-class system behaviours. Navigation to a target is not conflated with successful removal; a collection event records outcome and reason, while battery and capacity constraints alter mission progression. Scenario seeds and ground truth make outcomes comparable, and explicit mock-up labelling prevents illustrative material from being misrepresented as empirical evidence.")
    add_body(doc, "This report does not claim measured detector accuracy, mission completion rate, coverage, real-time factor or field performance. The figures and numeric examples are illustrative, and the proposed validation remains to be executed against a pinned ROS 2 Jazzy/Gazebo Harmonic environment. Once those runs are available, the results chapter should be updated with raw evidence, repeated-seed statistics and observed limitations.")

    add_heading(doc, "6.2 FUTURE SCOPE", level=1)
    for item in [
        "Implement and validate the described packages in a pinned Ubuntu 24.04 / ROS 2 Jazzy / Gazebo Harmonic workspace, then publish the source revision and build instructions.",
        "Create a labelled synthetic dataset with domain randomisation, measure detector precision/recall on held-out scenes and compare the learned detector with the OpenCV baseline.",
        "Improve the world model with wind/current disturbance, wave response, moving debris and sensor noise; validate parameter choices against collected observations.",
        "Replace the simplified collection probability with an actuator and intake model that represents capture geometry, entanglement, payload mass and repeated contact.",
        "Add localization uncertainty, GPS-denied operation and online map updates; quantify their effect on approach safety and route efficiency.",
        "Conduct hardware-in-the-loop and supervised pond trials only after waterproofing, propulsion, emergency stop, geofencing and environmental impact reviews.",
        "Extend to cooperative surface vehicles with collision avoidance, shared target allocation and communication-loss recovery after the single-robot baseline is validated.",
    ]:
        add_bullet(doc, item)


REFERENCES = [
    "Macenski, S., Foote, T., Gerkey, B., Lalancette, C. and Woodall, W., “Robot Operating System 2: Design, architecture, and uses in the wild,” Science Robotics, vol. 7, no. 66, eabm6074, 2022. doi: 10.1126/scirobotics.abm6074.",
    "Open Robotics, “Gazebo Harmonic Documentation,” Gazebo Sim documentation. Available: https://gazebosim.org/docs/harmonic/ (accessed 8 December 2026).",
    "Open Robotics, “ros_gz: ROS 2 integration for Gazebo,” ROS Index / package documentation. Available: https://github.com/gazebosim/ros_gz (accessed 8 December 2026).",
    "Open Navigation, “Nav2 Documentation,” Navigation2. Available: https://docs.nav2.org/ (accessed 8 December 2026).",
    "Ultralytics, “YOLOv8 Documentation,” Ultralytics. Available: https://docs.ultralytics.com/models/yolov8/ (accessed 8 December 2026).",
    "OpenCV team, “OpenCV Documentation,” OpenCV 4.x. Available: https://docs.opencv.org/4.x/ (accessed 8 December 2026).",
    "Dunbabin, M. and Marques, L., “Robots for environmental monitoring: Significant advancements and applications,” IEEE Robotics & Automation Magazine, vol. 19, no. 1, pp. 24–39, 2012. doi: 10.1109/MRA.2011.2181683.",
    "Hart, P. E., Nilsson, N. J. and Raphael, B., “A formal basis for the heuristic determination of minimum cost paths,” IEEE Transactions on Systems Science and Cybernetics, vol. 4, no. 2, pp. 100–107, 1968. doi: 10.1109/TSSC.1968.300136.",
    "Croes, G. A., “A method for solving traveling-salesman problems,” Operations Research, vol. 6, no. 6, pp. 791–812, 1958. doi: 10.1287/opre.6.6.791.",
    "Open Robotics, “ROS 2 Concepts: About Quality of Service settings,” ROS 2 Jazzy documentation. Available: https://docs.ros.org/en/jazzy/Concepts/Intermediate/About-Quality-of-Service-Settings.html (accessed 8 December 2026).",
]


def add_references(doc):
    doc.add_page_break()
    add_center_title(doc, "References")
    for i, reference in enumerate(REFERENCES, 1):
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.LEFT
        p.paragraph_format.left_indent = Inches(0.45)
        p.paragraph_format.first_line_indent = Inches(-0.45)
        p.paragraph_format.tab_stops.add_tab_stop(Inches(0.45))
        p.paragraph_format.space_after = Pt(6)
        p.paragraph_format.line_spacing = 1.3
        r = p.add_run(f"[{i}]")
        set_run_font(r, size=12, color=INK)
        r = p.add_run("\t")
        set_run_font(r, size=12, color=INK)
        r = p.add_run(reference)
        set_run_font(r, size=12, color=INK)


def build_document(page_map: dict | None = None):
    page_map = page_map or {}
    doc = setup_document()
    add_title_page(doc)

    front = doc.add_section(WD_SECTION.NEW_PAGE)
    configure_header_footer(front, running_header=False, footer_text=False)
    set_page_numbering(front, "lowerRoman", 1)
    add_certificate(doc)
    add_declaration(doc)
    add_acknowledgement(doc)
    add_institutional_front_matter(doc)
    add_abstract(doc)

    lists_section = doc.add_section(WD_SECTION.NEW_PAGE)
    configure_header_footer(lists_section)
    set_page_numbering(lists_section, "lowerRoman", 10)
    add_front_matter_lists(doc, page_map)

    main = doc.add_section(WD_SECTION.NEW_PAGE)
    configure_header_footer(main)
    set_page_numbering(main, "decimal", 1)
    add_chapter_1(doc)
    add_chapter_2(doc)
    add_chapter_3(doc)
    add_chapter_4(doc)
    add_chapter_5(doc)
    add_chapter_6(doc)
    add_references(doc)
    doc.save(OUTPUT_DOCX)
    return doc


def normalized(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip().casefold()


def extract_page_map(pdf_path: Path) -> tuple[dict, list[str]]:
    result = subprocess.run(["pdftotext", "-layout", str(pdf_path), "-"],
                            check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                            text=True)
    pages = result.stdout.split("\f")
    while pages and not pages[-1].strip():
        pages.pop()
    chapter1_idx = next((i for i, page in enumerate(pages)
                         if "chapter - 1" in normalized(page)
                         and "1.1 problem statement" in normalized(page)
                         and "freshwater ponds" in normalized(page)), None)
    if chapter1_idx is None:
        raise RuntimeError("Could not find the start of Chapter 1 in the exported PDF")

    def find_page(needle: str, start=0):
        target = normalized(needle)
        for i in range(start, len(pages)):
            if target in normalized(pages[i]):
                return i
        return None

    def roman(value: int) -> str:
        pairs = [(1000, "m"), (900, "cm"), (500, "d"), (400, "cd"),
                 (100, "c"), (90, "xc"), (50, "l"), (40, "xl"),
                 (10, "x"), (9, "ix"), (5, "v"), (4, "iv"), (1, "i")]
        out = ""
        for amount, symbol in pairs:
            while value >= amount:
                out += symbol
                value -= amount
        return out

    page_map: dict[str, str] = {}
    front_markers = {
        "front_certificate": "This is to certify",
        "front_declaration": "We hereby declare",
        "front_ack": "ACKNOWLEDGEMENT",
        "front_vision": "VISION & MISSION",
        "front_peo": "PROGRAM EDUCATIONAL OBJECTIVES",
        "front_po": "PROGRAM OUTCOMES (POS)",
        "front_course": "COURSE OBJECTIVES & COURSE OUTCOMES",
        "front_project": "PROJECT OBJECTIVES & PROJECT OUTCOMES",
        "front_abstract": "ABSTRACT",
    }
    for key, marker in front_markers.items():
        idx = find_page(marker, 1)
        page_map[key] = roman(idx) if idx is not None else "—"

    toc_entries = TOC_MAIN_1 + TOC_MAIN_2
    for label, key, _indent, _bold in toc_entries:
        idx = find_page(key, chapter1_idx)
        page_map[key] = str(idx - chapter1_idx + 1) if idx is not None else "—"
    idx = find_page("REFERENCES", chapter1_idx)
    page_map["REFERENCES"] = str(idx - chapter1_idx + 1) if idx is not None else "—"

    for number, _title in TABLES:
        idx = find_page(f"{number}:", chapter1_idx)
        page_map[f"{number}_page"] = str(idx - chapter1_idx + 1) if idx is not None else "—"
    for number, _title, _file in FIGURES:
        idx = find_page(f"{number}:", chapter1_idx)
        page_map[f"{number}_page"] = str(idx - chapter1_idx + 1) if idx is not None else "—"
    for number, _title in ALGORITHMS:
        idx = find_page(f"{number}:", chapter1_idx)
        page_map[f"{number}_page"] = str(idx - chapter1_idx + 1) if idx is not None else "—"

    missing = [key for key, value in page_map.items() if value == "—"]
    return page_map, missing


def export_pdf(docx_path: Path, destination: Path):
    destination.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="aquaclean-lo-") as temp_dir:
        profile = Path(temp_dir) / "lo-profile"
        out_dir = Path(temp_dir) / "out"
        out_dir.mkdir()
        command = ["soffice", "--headless", f"-env:UserInstallation=file://{profile}",
                   "--convert-to", "pdf", "--outdir", str(out_dir), str(docx_path)]
        subprocess.run(command, check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                       text=True, timeout=180)
        generated = out_dir / f"{docx_path.stem}.pdf"
        if not generated.exists():
            raise RuntimeError("LibreOffice did not create the expected PDF")
        shutil.copy2(generated, destination)


def main():
    build_document({})
    export_pdf(OUTPUT_DOCX, OUTPUT_PDF)
    page_map, missing = extract_page_map(OUTPUT_PDF)
    build_document(page_map)
    export_pdf(OUTPUT_DOCX, OUTPUT_PDF)
    final_map, final_missing = extract_page_map(OUTPUT_PDF)
    if final_map != page_map:
        build_document(final_map)
        export_pdf(OUTPUT_DOCX, OUTPUT_PDF)
        final_map, final_missing = extract_page_map(OUTPUT_PDF)
    print(f"DOCX: {OUTPUT_DOCX} ({OUTPUT_DOCX.stat().st_size:,} bytes)")
    print(f"PDF:  {OUTPUT_PDF} ({OUTPUT_PDF.stat().st_size:,} bytes)")
    print(f"PDF pages: {_pdf_page_count(OUTPUT_PDF)}")
    if missing or final_missing:
        print("Unresolved page-map keys:", ", ".join(sorted(set(missing + final_missing))))
    else:
        print("All static contents and list references resolved.")


def _pdf_page_count(path: Path) -> int:
    info = subprocess.run(["pdfinfo", str(path)], check=True, capture_output=True, text=True).stdout
    match = re.search(r"^Pages:\s+(\d+)", info, re.MULTILINE)
    return int(match.group(1)) if match else -1


if __name__ == "__main__":
    main()
