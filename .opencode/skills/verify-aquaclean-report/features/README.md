# AquaClean report verification map

This directory is the maintained source for verifying the user-facing behavior of the generated AquaClean major-project report. Read this index before driving, then use the matching feature file as the recipe.

## Baseline preconditions

- Work from the repository root: `/home/ricky/Projects/rosweed`.
- `soffice`, `pdftotext`, `pdfinfo`, and `pdftoppm` are on `PATH`.
- `report/.venv/bin/python` imports python-docx (1.2.0 today).
- `report/build_report.py` and `report/assets/` exist.
- Verify a fresh build, not the files already on disk. Use the helper with `--build`.
- Today's baseline is 47 PDF pages, 15 figures, 17 numbered tables, and 3 algorithms. Counts may change with content; the invariants are that every contents/list reference lands on its target page and every asset is embedded.
- Run `assert_report.py --doctor` before driving if anything looks off.

## Driving conventions

- Treat every command as literal. Keep flags and quoted names unchanged.
- Launch the helper with the report venv:
  `report/.venv/bin/python .opencode/skills/verify-aquaclean-report/scripts/assert_report.py`
- Prefer `--build --isolate` for proof: it builds a real document in
  `report/.verify/scratch/` and leaves the checked-in deliverables alone.
- Use `--build` (in place) only when the point is to refresh the deliverables.
- Cite check names from `checks.json`; they are the stable vocabulary of this map.
- Every proof run gets its own `report/.verify/evidence/<stamp>-<pid>/` directory.
- Never run two in-place builds against the same `report/` directory.

## Proof and skip reporting

- Capture the action (`build.log`) and the resulting state (`report.txt`, page renders, `checks.json`), not only a final screen.
- A page reference counts as verified only when the target PDF page contains the matching heading or caption. "A number is printed" is not proof.
- Verify side effects in the DOCX (inline shapes, tables) as well as the PDF.
- Report an unreachable path with the command and the failing check name.
- Do not report a feature as verified through a different entry point.
- Do not delete evidence during cleanup. `--cleanup` removes scratch only.

## Feature entry contract

Each feature file starts with an H1 title and one paragraph describing the user-visible behavior. It then uses exactly four H2 sections in this order:

1. `Sub-features` lists short IDs with one line for each behavior.
2. `How to get to it (user POV)` lists every user entry point.
3. `Driving it with assert_report.py` starts with `Preconditions:` and uses labeled bullets pairing each user action with an exact command and observable result.
4. `Gotchas` lists traps that can waste or invalidate a verification run.

## Features

- [Build and export the report](./build-and-export.md) covers DOCX generation, PDF export, the two-pass page map, and artifact freshness.
- [Contents and lists](./contents-and-lists.md) covers the table of contents, its continuation, and the three lists with their static page numbers.
- [Figures](./figures.md) covers figure assets, embedding, captions, list entries, and mock-up labelling.
- [Tables](./tables.md) covers numbered tables, their captions, list entries, and the front-matter tables.
- [Algorithms](./algorithms.md) covers the three pseudocode blocks, their captions, and list entries.
