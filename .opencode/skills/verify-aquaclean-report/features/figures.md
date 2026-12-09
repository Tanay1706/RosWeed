# Figures

The report contains 15 numbered figures: design diagrams in chapter 3, simulation and interface mock-ups in chapter 4, and illustrative test output in chapter 5. Each must have its PNG embedded in the DOCX, its caption printed in the body, an entry in the list of figures, and — for the interface figures — an explicit mock-up or synthetic-data label so a reader cannot mistake illustration for measured evidence.

## Sub-features

- `figure-assets` all 15 referenced PNGs exist in `report/assets/` and are non-trivial in size.
- `figure-embed` every figure image is embedded in the DOCX.
- `figure-captions` every `Figure n.n:` caption is printed in the body.
- `figure-list` every figure has a list-of-figures entry whose page number lands on its caption page.
- `figure-mockup-labels` Figures 4.1–4.4 and 5.1 say `mock-up`, Figure 4.5 says `synthetic`, and the abstract disclaimer survives.

## How to get to it (user POV)

- Read the list of figures on PDF page 14 (printed `xiii` at baseline).
- Jump to any caption: Figure 3.1 on PDF page 23, Figure 3.9 on PDF page 32, Figure 4.1 on PDF page 34, Figure 4.5 on PDF page 39, Figure 5.1 on PDF page 42.
- Or view the DOCX in Word/LibreOffice and scroll the same captions.

## Driving it with assert_report.py

Preconditions:

- A fresh build was verified in this run.
- `report/assets/` still contains the PNGs; SVG sources alone are not embedded.

- **Assets exist.** Read `PASS figures.assets`; it checks all 15 PNG paths and a 10 KB minimum, matching the `FIGURES` table in `build_report.py`.
- **Images are embedded.** Read `PASS figures.embedded`; the DOCX currently has 18 inline shapes (15 figures plus front-matter template images), so the check requires at least 15. Recount with `report/.venv/bin/python -c "from docx import Document; print(len(Document('report/AquaClean_Major_Project_Report.docx').inline_shapes))"`.
- **Captions printed.** Read `PASS figures.captions`; every `Figure n.n:` label from `FIGURES` must appear in the PDF text.
- **List references land.** Read `PASS contents.figure_refs`; each list entry's page must contain that caption.
- **Mock-up disclosures.** Read `PASS figures.mockup_labels`; it requires `mock-up` in the caption titles for 4.1–4.4 and 5.1, `synthetic` for 4.5, and the normalised abstract sentence `not results from a recorded simulator batch or a field trial`.
- **Look at a figure page.** Render and open the mock-up page: `pdftoppm -png -r 96 -f 34 -l 34 -singlefile report/AquaClean_Major_Project_Report.pdf /tmp/opencode/figure-4.1` then inspect `/tmp/opencode/figure-4.1.png`. The image must sit above the caption inside the text block, and the caption must include `(illustrative mock-up)`.

## Gotchas

- The PDF embeds PNGs, not the SVG sources. After editing an SVG, regenerate its PNG with `rsvg-convert -z 2 -o assets/<name>.png assets/<name>.svg`; otherwise the old picture stays embedded.
- 18 inline shapes does not mean 3 extra figures; the front-matter template contributes images. Do not "fix" the count down to 15.
- The mock-up labels are a stated content requirement in `report/README.md` and the abstract. Removing or renaming them is a failure, not a style change.
- Figure captions are centred and indented in the PDF text; search by `Figure n.n:` without anchoring to the line start.
- A tall replacement image can overflow the text block even though the caption check still passes; the rendered page is the proof for layout.
- The abstract disclaimer wraps across lines, so a raw substring search fails; the helper normalises whitespace before matching.
