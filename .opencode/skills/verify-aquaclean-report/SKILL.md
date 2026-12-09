---
name: verify-aquaclean-report
description: Drive and verify the AquaClean major-project report generator. Builds the real DOCX and PDF through report/build_report.py, then proves pagination, contents/list page references, figures, tables, algorithms, and mock-up disclosures from the produced files. Use when changing build_report.py, report assets, or the generated document, or when asked to prove the report builds and paginates correctly.
---

# Verify the AquaClean report

The project's user-facing surface is the generated report, not a server or UI.
`report/build_report.py` writes a DOCX with python-docx, exports a PDF with
headless LibreOffice, reads page positions from that PDF, writes static page
numbers into the contents and lists, and exports again. Verification therefore
means: run the real builder, then prove the delivered PDF's page map, content,
and disclosures.

Everything runs from the repository root (`rosweed/`). The helper below resolves
its own paths, so it works from any directory.

## Launch

```bash
cd report
.venv/bin/python build_report.py
```

Ready means exit code `0` and stdout ending with:

```
DOCX: /…/AquaClean_Major_Project_Report.docx (4,411,789 bytes)
PDF:  /…/AquaClean_Major_Project_Report.pdf (2,829,298 bytes)
PDF pages: 47
All static contents and list references resolved.
```

The run takes about 20 seconds (LibreOffice conversion dominates). It rewrites
both deliverables in `report/` in place. A first run on a cold LibreOffice
profile can take longer.

There is no server to keep alive and no teardown beyond scratch removal; the
build is synchronous. To build without touching the checked-in deliverables,
use the helper's `--isolate` mode, which copies `report/` into
`report/.verify/scratch/` and builds there.

## Doctor

```bash
report/.venv/bin/python .opencode/skills/verify-aquaclean-report/scripts/assert_report.py --doctor
```

Read-only. Requires `soffice`, `pdftotext`, `pdfinfo`, and `pdftoppm` on `PATH`;
`report/.venv` with python-docx (1.2.0 today); `report/build_report.py`; and
`report/assets/`. Prints one `PASS`/`FAIL` line per requirement, exits non-zero
on failure. Run it first whenever a build fails, page numbers look wrong, or the
PDF is missing.

## Drive

Real build, isolated from the deliverables (recommended for proof):

```bash
report/.venv/bin/python .opencode/skills/verify-aquaclean-report/scripts/assert_report.py --build --isolate
```

Real build, in place, exactly like a user (overwrites the deliverables):

```bash
report/.venv/bin/python .opencode/skills/verify-aquaclean-report/scripts/assert_report.py --build
```

Verify the existing DOCX/PDF without rebuilding:

```bash
report/.venv/bin/python .opencode/skills/verify-aquaclean-report/scripts/assert_report.py
```

The helper runs the doctor, builds when asked, parses the produced PDF, and
checks these names (the same names appear in `checks.json` and `summary.md`):

- `build.exit`, `build.references_resolved` — the builder resolved the page map.
- `build.docx_artifact`, `build.pdf_artifact`, `build.artifact_order` — both
  deliverables exist and the PDF is not older than the DOCX.
- `build.page_count`, `build.body_start` — the PDF paginates and chapter 1 is found.
- `lists.header.*`, `lists.no_placeholders` — all contents/lists pages exist and
  no dotted leader ends in an unresolved `—`.
- `contents.chapter_refs`, `contents.figure_refs`, `contents.table_refs`,
  `contents.algorithm_refs` — every printed page number lands on the PDF page
  that actually contains that heading or caption.
- `figures.assets` (files exist), `figures.embedded` (DOCX inline shapes),
  `figures.captions`, `figures.mockup_labels`.
- `tables.docx_count`, `tables.captions`.
- `algorithms.captions`.
- `evidence.renders` — page images were captured.

Manual spot checks:

```bash
pdfinfo report/AquaClean_Major_Project_Report.pdf | grep -E 'Pages|Page size'
pdftotext -layout report/AquaClean_Major_Project_Report.pdf - | grep -n 'LIST OF FIGURES'
pdftotext -f 14 -l 14 -layout report/AquaClean_Major_Project_Report.pdf -
```

Baseline on 2026-12-08: 47 PDF pages; 14 front-matter pages (cover, i–ix,
contents x–xiii); chapter 1 on PDF page 15 / printed page 1; 15 figures,
17 numbered tables, 3 algorithms; 18 DOCX inline shapes; 22 DOCX tables;
4 sections. Page totals legitimately change with content — the invariant is that
every contents/list reference lands on its target page, not that the count stays
47. The helper prints the live counts in its evidence summary.

## Evidence

Each run writes `report/.verify/evidence/<UTC stamp>-<pid>/`:

- `build.log` — command, working directory, exit code, stdout/stderr.
- `report.txt` — full `pdftotext -layout` output of the verified PDF.
- `checks.json` — machine-readable check results.
- `summary.md` — human-readable table plus artifact list.
- `page-*.png` — rendered cover, contents, list of figures, chapter 1, and the
  Figure 4.1 (mock-up) page.

Proof standards for this project:

- Prove from a fresh build, not only from files already on disk. The document is
  generated; stale deliverables prove nothing about the builder.
- Capture both the action (`build.log`) and the result (PDF text, renders,
  checks), not just a final "OK".
- A page reference passing means the target page text contains that caption; do
  not weaken this to "a number is printed".
- The report's mock-up disclosures are content, not decoration. Figure captions
  for 4.1–4.4 and 5.1 must say `mock-up`, Figure 4.5 must say `synthetic`, and
  the abstract disclaimer must survive.
- Keep evidence after cleanup. Report a failed run by its failing check name and
  its evidence directory.

## Cleanup

```bash
report/.venv/bin/python .opencode/skills/verify-aquaclean-report/scripts/assert_report.py --cleanup
```

Removes only `report/.verify/scratch/` (isolated build copies). It never removes
`report/.verify/evidence/`, the deliverables, or assets. There are no background
processes to kill. Do not run two in-place builds against the same `report/`
directory at once; use `--isolate` for concurrent runs.

## Helpers

`assert_report.py` is executable, but must be launched with the report venv
because its DOCX checks import python-docx:

```bash
report/.venv/bin/python .opencode/skills/verify-aquaclean-report/scripts/assert_report.py --build --isolate
```

| Flag | Effect |
|---|---|
| `--build` | Run `report/build_report.py` before verifying |
| `--isolate` | Build in `report/.verify/scratch/` copy; deliverables untouched |
| `--no-artifacts` | Skip page-image rendering |
| `--doctor` | Toolchain and builder check only |
| `--cleanup` | Remove scratch, keep evidence |
| `--evidence-root DIR` | Write evidence somewhere else |

Feature recipes: [features/README.md](features/README.md).
