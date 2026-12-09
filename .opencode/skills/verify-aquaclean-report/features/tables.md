# Tables

The report prints 17 numbered tables across chapters 1, 2, 3, 4, and 5, each with a caption above it and an entry in the list of tables. The DOCX also contains 5 unnumbered front-matter/layout tables, so the table count in the Word file is larger than the numbered set. A reader judges this feature by finding each `Table n.n:` caption, its content, and a list entry that lands on the same page.

## Sub-features

- `table-numbered` all 17 `Table n.n` captions are printed with the expected titles.
- `table-content` each caption is followed by its table body in the PDF.
- `table-list` the list of tables has one entry per numbered table whose page number lands on the caption.
- `table-docx` the DOCX contains the numbered tables plus the front-matter tables.

## How to get to it (user POV)

- Read the list of tables on PDF page 13 (printed `xii` at baseline).
- Jump to a caption, e.g. Table 1.1 on PDF page 17 (printed page 3).
- Or open the DOCX and scroll to the same captions.

## Driving it with assert_report.py

Preconditions:

- A fresh build was verified in this run.
- `TABLES` in `report/build_report.py` is the source of the numbered set.

- **Numbered captions printed.** Read `PASS tables.captions`; every label from `TABLES` must appear as `Table n.n:` in the PDF text.
- **List references land.** Read `PASS contents.table_refs`; each list entry's page must contain the matching caption. A number that points one page off fails.
- **DOCX table count.** Read `PASS tables.docx_count`; it requires at least 17 DOCX tables and currently reports 22 (17 numbered plus 5 front-matter/layout tables). Recount with `report/.venv/bin/python -c "from docx import Document; print(len(Document('report/AquaClean_Major_Project_Report.docx').tables))"`.
- **No unresolved leader.** Read `PASS lists.no_placeholders`; a `—` in the table list means the page map missed the caption.
- **Spot-check one table end to end.** Run `pdftotext -f 17 -l 17 -layout report/AquaClean_Major_Project_Report.pdf -` and confirm `Table 1.1: Project overview` sits directly above the overview rows. The caption includes the colon.
- **Check a dense table for overflow.** Open `page-34-figure-4.1.png` only for the mock-up; for tables, extract the page containing the widest table (Table 5.2 or 5.3) with `pdftotext -f 43 -l 44 -layout …` and confirm no cell text is cut or pushed off the page.

## Gotchas

- The DOCX table count is not 17. Five extra tables come from front matter and layout; do not assert equality with the numbered list.
- A table caption is emitted by `add_table`, which also sets borders and header repetition. Adding a table manually with `doc.add_table` skips the caption and the list entry.
- Page numbers in the list are static; rebuild after changing table content or row counts.
- Wide tables can overflow the 6.02-inch text width without failing the caption check; the page text extraction and a visual check are the only evidence for layout.
- The list-of-tables page is printed `xii` at baseline (PDF page 13), one page before the list of figures.
- Captions and list entries share the exact `Table n.n:` prefix; searching for the number alone matches cross-references in prose and is not proof the caption exists.
