# Build and export the report

Building the report turns the report builder and its assets into two user-facing deliverables: an editable Word document and a paginated A4 PDF whose contents and lists carry real page numbers. A user judges this feature by running the documented rebuild command and receiving both files with every reference resolved.

## Sub-features

- `build-docx` writes `report/AquaClean_Major_Project_Report.docx` with python-docx.
- `build-pdf` exports an A4 PDF through headless LibreOffice.
- `build-refs` performs the two-pass page-map fill and rebuild until contents/list references stabilise.
- `build-output` rewrites both deliverables in `report/` in place and reports their sizes and page count.

## How to get to it (user POV)

- Follow the rebuild section of `report/README.md`: `cd report && .venv/bin/python build_report.py`.
- Or run the helper with `--build` / `--build --isolate`.
- Read the deliverables from `report/` after the command returns.

## Driving it with assert_report.py

Preconditions:

- `assert_report.py --doctor` passes.
- About 300 MB of free space for the isolated copy and LibreOffice temp files.
- No other in-place build is writing the same `report/` directory.

- **Build.** Run `report/.venv/bin/python .opencode/skills/verify-aquaclean-report/scripts/assert_report.py --build --isolate`. Expect `PASS build.exit`, `isolated build dir: …`, and builder stdout with `DOCX:`, `PDF:`, `PDF pages:`, and `All static contents and list references resolved.`
- **Confirm the PDF is the export of this DOCX.** Read `PASS build.artifact_order` and the sizes in `PASS build.docx_artifact` / `PASS build.pdf_artifact`; both must exceed 1 MB. A new DOCX beside a stale PDF fails this ordering check.
- **Confirm pagination.** Read `PASS build.page_count` (47 pages at baseline) and `PASS build.body_start` (chapter 1 at PDF page 15, printed page 1).
- **Confirm references stabilised.** Read `PASS build.references_resolved` and `PASS lists.no_placeholders`; stdout must not contain `Unresolved page-map keys:`.
- **Inspect the products.** Open `report.txt` and `summary.md` in the evidence directory, plus `page-01-cover.png` and `page-15-chapter-1.png`.
- **Refresh deliverables (optional).** Run the same command without `--isolate` and confirm the two files in `report/` get new timestamps.

## Gotchas

- `report/CSIT-Batch-12.pdf` is a renamed copy of an earlier export of this same report (same creation time and byte size as the current PDF). Never verify against it and never treat it as a template input; it will drift silently.
- The build writes the DOCX before the PDF. If the second export fails, a fresh DOCX sits next to an old PDF; rely on `build.artifact_order` and the build log rather than file presence alone.
- LibreOffice exports use a throwaway profile, so the first conversion can be slower; a 20-second run is normal, 300 seconds is a failure.
- Two in-place builds race on the same output filenames. Use `--isolate` for parallel or repeated proof runs.
- A successful build rewrites the deliverables even when the content did not change; new mtimes alone are not evidence of changed content.
- Absolute paths in the builder's stdout follow the isolation mode: scratch paths are expected under `report/.verify/scratch/`.
