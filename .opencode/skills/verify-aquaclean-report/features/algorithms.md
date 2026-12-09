# Algorithms

Chapter 3 prints three numbered pseudocode algorithms: target scoring and route ordering, reachability validation by grid flood-fill, and the probabilistic collection attempt. Each has a caption, a monospaced block, and an entry in the list of algorithms. A reader judges this feature by finding all three on the page the list points to and confirming the block content sits under the caption.

## Sub-features

- `algorithm-1` prints `Algorithm 1: Target scoring and route ordering`.
- `algorithm-2` prints `Algorithm 2: Reachability validation by grid flood-fill`.
- `algorithm-3` prints `Algorithm 3: Probabilistic collection attempt`.
- `algorithm-list` the list of algorithms has one entry per algorithm whose page number lands on the caption.
- `algorithm-block` each caption is followed by its pseudocode lines.

## How to get to it (user POV)

- Read the list of algorithms on PDF page 14 (printed `xiii` at baseline).
- Jump to printed page 16 (PDF page 30), where all three algorithms are printed.
- Or open the DOCX and scroll to section 3.5, `PROPOSED ALGORITHMS`.

## Driving it with assert_report.py

Preconditions:

- A fresh build was verified in this run.
- `ALGORITHMS` in `report/build_report.py` is the source of the numbered set.

- **Captions printed.** Read `PASS algorithms.captions`; all three labels must appear as `Algorithm n:` in the PDF text. The helper reads the labels from `ALGORITHMS`, so renumbering there changes the expectation.
- **List references land.** Read `PASS contents.algorithm_refs`; each entry's page must contain that caption. Baseline: all three entries point to printed page 16 (PDF page 30).
- **Inspect the blocks.** Run `pdftotext -f 30 -l 30 -layout report/AquaClean_Major_Project_Report.pdf -` and confirm each caption is followed by its numbered steps and the block stays within the text width.
- **Check the list page.** Open `page-14-list-of-figures.png` from the evidence directory; the list of algorithms shares that page at baseline and must show all three entries with resolvable numbers.
- **Confirm the DOCX view.** Open the DOCX in LibreOffice, go to section 3.5, and confirm the monospaced blocks are not split across pages in a way that separates a caption from its steps.

## Gotchas

- Algorithm labels have no chapter prefix: `Algorithm 1`, not `Algorithm 3.1`. Do not renumber them into the chapter scheme without updating `ALGORITHMS` and rebuilding.
- All three algorithms currently share one page; a fourth or longer block will move later blocks and all list page numbers.
- The blocks are monospaced paragraphs, not DOCX tables. A table count check will not see them.
- The list of algorithms shares PDF page 14 with the list of figures, after the list of tables on page 13.
- Searching for `Algorithm` alone matches prose and captions; require the `n:` label and its landing page.
