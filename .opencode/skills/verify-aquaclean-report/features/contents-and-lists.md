# Contents and lists

The front matter lets a reader jump from a printed page number to the right page. It contains the table of contents (two pages), the list of tables, the list of figures, and the list of algorithms. Because the numbers are static text filled by a second build pass, the feature is only working when every printed number lands on the page that actually holds that heading or caption.

## Sub-features

- `toc` lists front matter, six chapter titles, and their printed page numbers.
- `toc-continued` carries the table of contents onto its second page under `TABLE OF CONTENTS (CONTINUED)`.
- `list-tables` lists all 17 numbered tables with page numbers.
- `list-figures` lists all 15 figures with page numbers.
- `list-algorithms` lists all 3 algorithms with page numbers.
- `static-page-map` resolves every dotted leader; an unresolved entry shows `—`.

## How to get to it (user POV)

- Open the PDF and read the pages printed `x` through `xiii` (PDF pages 11–14 at baseline).
- Or extract them: `pdftotext -f 11 -l 14 -layout report/AquaClean_Major_Project_Report.pdf -`.

## Driving it with assert_report.py

Preconditions:

- A fresh build was verified in this run (`--build` or `--build --isolate`).
- `build.body_start` passed, so the printed-to-PDF page offset is known.

- **All four front-matter headers exist.** Run the helper and read `PASS lists.header.table_of_contents`, `PASS lists.header.table_of_contents_(continued)`, `PASS lists.header.list_of_figures`, `PASS lists.header.list_of_tables`, and `PASS lists.header.list_of_algorithms`.
- **No unresolved leaders.** Read `PASS lists.no_placeholders`; the front matter must contain no dotted leader ending in `—`.
- **Chapters land.** Read `PASS contents.chapter_refs`. The helper parses each `CHAPTER - n …<dots> page` line and requires that page to contain the `CHAPTER - n` heading. Baseline: chapters 1–6 on printed pages 1, 6, 9, 19, 27, 31.
- **Figures land.** Read `PASS contents.figure_refs`; all 15 entries must resolve and their target page must contain the matching `Figure n.n:` caption.
- **Tables land.** Read `PASS contents.table_refs`; all 17 entries must resolve to their caption pages.
- **Algorithms land.** Read `PASS contents.algorithm_refs`; all 3 entries must resolve. All three currently sit on printed page 16.
- **Eyeball the layout.** Open `page-11-contents.png` and `page-14-list-of-figures.png` from the evidence directory; entries, dot leaders, and numbers must be aligned, with no `—` and no overflow.

## Gotchas

- The printed body page number is not the PDF page index. At baseline chapter 1 is printed page 1 but PDF page 15, because 14 front-matter pages precede it. The helper derives the offset from the `CHAPTER - 1` heading instead of hardcoding 14.
- Page numbers are static text. Editing content without rebuilding leaves stale numbers; always `--build` before proving this feature.
- A bare `—` in a leader means the page map did not resolve that key. Do not patch the number by hand; fix content/labels and rebuild.
- The continuation heading is uppercase on the page (`TABLE OF CONTENTS (CONTINUED)`), not title case as in the builder source.
- Long entries wrap and can break a dotted-leader line; the helper requires the leader and number on one line. If a title grows long enough to wrap, confirm the page visually before changing the check.
- Rebuilding can legitimately shift page numbers; compare against the live `build.page_count`, not the 47-page baseline.
