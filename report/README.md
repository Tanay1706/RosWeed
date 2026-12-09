# AquaClean Major Project Report

This folder contains the editable report source and its generated deliverables:

- `AquaClean_Major_Project_Report.docx` — editable Word document
- `AquaClean_Major_Project_Report.pdf` — A4 PDF export
- `build_report.py` — python-docx report builder with static page references
- `assets/` — diagrams, illustrative interface mock-ups, charts and template images
- `tools/` — figure and chart generators

## Rebuild

The report builder uses `python-docx` and LibreOffice. The diagrams and mock-ups
use the helper scripts in `tools/`; charts require system Python with matplotlib.

```bash
cd report
.venv/bin/python build_report.py
```

The builder exports a first PDF, reads page locations with `pdftotext`, fills the
contents and lists, then exports the final PDF. It expects `soffice`, `pdftotext`
and `pdfinfo` to be on `PATH`.

To regenerate figures before rebuilding:

```bash
cd report/tools
PYTHONPATH=. ../.venv/bin/python diagrams.py
PYTHONPATH=. ../.venv/bin/python mockups.py
PYTHONPATH=. ../.venv/bin/python terminal.py
python3 plots.py
cd ..
for name in fig_architecture fig_dfd0 fig_dfd1 fig_usecase fig_class fig_sequence fig_activity fig_deployment fig_gazebo fig_rviz fig_perception fig_dashboard fig_test_output; do
  rsvg-convert -z 2 -o "assets/${name}.png" "assets/${name}.svg"
done
```

The charts are representative illustrations. Dashboard screens, terminal output
and synthetic plot values are explicitly labelled as mock-ups; they are not
measurements from an executed simulator batch or a field trial. Replace them
with captured run evidence before making empirical performance claims.
