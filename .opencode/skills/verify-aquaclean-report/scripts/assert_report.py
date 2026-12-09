#!/usr/bin/env python3
"""Build and verify the AquaClean major-project report (DOCX + PDF).

Run with the report's virtualenv so python-docx is importable:

    report/.venv/bin/python .opencode/skills/verify-aquaclean-report/scripts/assert_report.py --build

The script rebuilds through the real user path (`report/build_report.py`), then
asserts the produced document: artifacts exist, the two-pass page map resolved,
every contents/list page reference points at the page holding its caption, all
figures/tables/algorithms appear, and mock-up disclosures are intact.

Evidence is written to `report/.verify/evidence/<UTC stamp>-<pid>/` and is never
removed by cleanup. `--cleanup` removes only `report/.verify/scratch/`.
"""

from __future__ import annotations

import argparse
import importlib
import json
import os
import re
import shutil
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

SKILL_DIR = Path(__file__).resolve().parent.parent
REPO = SKILL_DIR.parents[2]
REPORT = REPO / "report"
VENV_PY = REPORT / ".venv" / "bin" / "python"
SCRATCH = REPORT / ".verify" / "scratch"
EVIDENCE_ROOT = REPORT / ".verify" / "evidence"

TOOLS = ("soffice", "pdftotext", "pdfinfo", "pdftoppm")
DISCLAIMER = "not results from a recorded simulator batch or a field trial"

checks: list[dict] = []


def record(name: str, ok: bool, detail: str = "") -> None:
    checks.append({"name": name, "ok": bool(ok), "detail": detail})
    print(f"{'PASS' if ok else 'FAIL'}  {name}" + (f" — {detail}" if detail else ""))


def run(cmd: list[str], cwd: Path | None = None, timeout: int = 300) -> subprocess.CompletedProcess:
    return subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, timeout=timeout)


def doctor(report: Path) -> bool:
    ok = True
    for tool in TOOLS:
        found = shutil.which(tool)
        record(f"doctor.tool.{tool}", bool(found), found or "not on PATH")
        ok &= bool(found)
    record("doctor.venv", VENV_PY.exists(), str(VENV_PY))
    ok &= VENV_PY.exists()
    if VENV_PY.exists():
        probe = run([str(VENV_PY), "-c", "import docx; print(docx.__version__)"], timeout=60)
        record(
            "doctor.python_docx",
            probe.returncode == 0,
            (probe.stdout or probe.stderr).strip().splitlines()[-1] if (probe.stdout or probe.stderr).strip() else "no output",
        )
        ok &= probe.returncode == 0
    record("doctor.builder", (report / "build_report.py").exists(), str(report / "build_report.py"))
    record("doctor.assets", (report / "assets").is_dir(), str(report / "assets"))
    ok &= (report / "build_report.py").exists() and (report / "assets").is_dir()
    return ok


def build(work: Path, log_path: Path) -> bool:
    if not work.is_dir():
        record("build.workdir", False, f"missing {work}")
        return False
    python = str(VENV_PY) if VENV_PY.exists() else sys.executable
    started = datetime.now(timezone.utc)
    try:
        proc = run([python, "build_report.py"], cwd=work, timeout=300)
    except subprocess.TimeoutExpired as exc:
        log_path.write_text(f"TIMEOUT after {exc.timeout}s\n{exc.stdout or ''}\n{exc.stderr or ''}")
        record("build.exit", False, "build timed out after 300s")
        return False
    log = (
        f"command: {python} build_report.py\ncwd: {work}\n"
        f"started_utc: {started.isoformat()}\n"
        f"exit: {proc.returncode}\n\n--- stdout ---\n{proc.stdout}\n--- stderr ---\n{proc.stderr}\n"
    )
    log_path.write_text(log)
    print(proc.stdout.rstrip())
    if proc.stderr.strip():
        print("stderr:\n" + proc.stderr.rstrip())
    record("build.exit", proc.returncode == 0, f"exit {proc.returncode}, log {log_path.name}")
    record(
        "build.references_resolved",
        "All static contents and list references resolved." in proc.stdout
        and "Unresolved page-map keys" not in proc.stdout,
        "page-map stdout markers",
    )
    return proc.returncode == 0


def load_model(work: Path):
    sys.path.insert(0, str(work))
    try:
        mod = importlib.import_module("build_report")
    finally:
        sys.path.pop(0)
    return mod


def pdf_pages(pdf: Path, text_path: Path) -> tuple[str, list[str]]:
    proc = subprocess.run(
        ["pdftotext", "-layout", str(pdf), "-"], capture_output=True, text=True, check=True
    )
    text = proc.stdout
    text_path.write_text(text)
    pages = text.split("\f")
    if pages and not pages[-1].strip():
        pages.pop()
    return text, pages


def parse_list_refs(text: str, kind: str) -> dict[str, int]:
    pattern = re.compile(rf"^{kind} ([0-9]+(?:\.[0-9]+)?): .*?\.{{2,}}\s*(\d+)\s*$", re.M)
    return {number: int(page) for number, page in pattern.findall(text)}


def normalize(text: str) -> str:
    return re.sub(r"\s+", " ", text)


def render(pdf: Path, page_number: int, out: Path, name: str) -> Path | None:
    prefix = out / f"page-{page_number:02d}-{name}"
    proc = run(
        [
            "pdftoppm", "-png", "-r", "96", "-f", str(page_number), "-l", str(page_number),
            "-singlefile", str(pdf), str(prefix),
        ],
        timeout=120,
    )
    produced = Path(str(prefix) + ".png")
    return produced if proc.returncode == 0 and produced.exists() else None


def write_evidence(
    out: Path,
    *,
    work: Path,
    page_count: int,
    body_start: int,
    renders: list[Path],
    text_path: Path | None,
    log_path: Path | None,
) -> None:
    payload = {
        "generated_utc": datetime.now(timezone.utc).isoformat(),
        "report_dir": str(work),
        "pdf_pages": page_count,
        "body_start_pdf_index": body_start,
        "checks": checks,
        "passed": sum(1 for c in checks if c["ok"]),
        "failed": sum(1 for c in checks if not c["ok"]),
    }
    (out / "checks.json").write_text(json.dumps(payload, indent=2) + "\n")
    lines = [
        "# AquaClean report verification",
        "",
        f"- Generated: {payload['generated_utc']}",
        f"- Report dir: `{work}`",
        f"- PDF pages: {page_count} (chapter 1 at PDF page {body_start + 1})",
        f"- Result: {payload['passed']} passed, {payload['failed']} failed",
        "",
        "| Check | Result | Detail |",
        "|---|---|---|",
    ]
    for check in checks:
        lines.append(
            f"| `{check['name']}` | {'PASS' if check['ok'] else 'FAIL'} | {check['detail'].replace('|', '/')} |"
        )
    lines += ["", "## Artifacts", ""]
    if text_path:
        lines.append(f"- `{text_path.name}` — `pdftotext -layout` output")
    if log_path:
        lines.append(f"- `{log_path.name}` — build log")
    lines.append("- `checks.json` — machine-readable results")
    for rendered in renders:
        lines.append(f"- `{rendered.name}` — rendered page")
    (out / "summary.md").write_text("\n".join(lines) + "\n")


def main() -> int:
    try:
        import docx  # noqa: F401  - required to read the DOCX artifacts
    except ImportError:
        print("python-docx is not importable by this interpreter.")
        print(f"rerun with: {VENV_PY} {Path(__file__).resolve()}")
        return 2

    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--build", action="store_true", help="run report/build_report.py before verifying")
    parser.add_argument("--isolate", action="store_true", help="build in report/.verify/scratch copy, leaving deliverables untouched")
    parser.add_argument("--no-artifacts", action="store_true", help="do not render evidence PNGs")
    parser.add_argument("--doctor", action="store_true", help="only check toolchain and builder, then exit")
    parser.add_argument("--cleanup", action="store_true", help="remove report/.verify/scratch, keep evidence")
    parser.add_argument("--evidence-root", type=Path, default=EVIDENCE_ROOT)
    args = parser.parse_args()

    if args.cleanup:
        if SCRATCH.exists():
            shutil.rmtree(SCRATCH)
            print(f"removed {SCRATCH}")
        else:
            print(f"nothing to remove at {SCRATCH}")
        print("evidence retained under .verify/evidence")
        return 0

    if args.doctor:
        return 0 if doctor(REPORT) else 1

    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    evidence = args.evidence_root / f"{stamp}-{os.getpid()}"
    evidence.mkdir(parents=True, exist_ok=True)
    log_path = evidence / "build.log"
    text_path = evidence / "report.txt"
    renders: list[Path] = []
    page_count = -1
    body_start = -1

    if not doctor(REPORT):
        write_evidence(evidence, work=REPORT, page_count=page_count, body_start=body_start,
                       renders=renders, text_path=text_path, log_path=None)
        print(f"\nEvidence: {evidence}")
        return 1

    work = REPORT
    if args.build:
        if args.isolate:
            SCRATCH.mkdir(parents=True, exist_ok=True)
            work = SCRATCH / f"report-{stamp}-{os.getpid()}"
            if work.exists():
                shutil.rmtree(work)
            shutil.copytree(REPORT, work, ignore=shutil.ignore_patterns(".venv", "__pycache__", ".verify"))
            print(f"isolated build dir: {work}")
        if not build(work, log_path):
            write_evidence(evidence, work=work, page_count=page_count, body_start=body_start,
                           renders=renders, text_path=None, log_path=log_path)
            print(f"\nEvidence: {evidence}")
            return 1
    else:
        record("build.skipped", True, "verifying existing artifacts (no --build)")

    docx_path = work / "AquaClean_Major_Project_Report.docx"
    pdf_path = work / "AquaClean_Major_Project_Report.pdf"
    record("build.docx_artifact", docx_path.exists() and docx_path.stat().st_size > 1_000_000,
           f"{docx_path.name} {docx_path.stat().st_size:,} bytes" if docx_path.exists() else "missing")
    record("build.pdf_artifact", pdf_path.exists() and pdf_path.stat().st_size > 1_000_000,
           f"{pdf_path.name} {pdf_path.stat().st_size:,} bytes" if pdf_path.exists() else "missing")
    if not (docx_path.exists() and pdf_path.exists()):
        write_evidence(evidence, work=work, page_count=page_count, body_start=body_start,
                       renders=renders, text_path=None, log_path=log_path if args.build else None)
        print(f"\nEvidence: {evidence}")
        return 1
    record("build.artifact_order", pdf_path.stat().st_mtime >= docx_path.stat().st_mtime - 2,
           "PDF export is not older than the DOCX")

    info = run(["pdfinfo", str(pdf_path)], timeout=60)
    match = re.search(r"^Pages:\s+(\d+)", info.stdout, re.M)
    page_count = int(match.group(1)) if match else -1
    record("build.page_count", page_count > 0, f"{page_count} pages")

    try:
        model = load_model(work)
    except Exception as exc:  # noqa: BLE001 - surface import failure as a check
        record("figures.model", False, f"cannot import build_report: {exc}")
        write_evidence(evidence, work=work, page_count=page_count, body_start=body_start,
                       renders=renders, text_path=None, log_path=log_path if args.build else None)
        print(f"\nEvidence: {evidence}")
        return 1

    try:
        text, pages = pdf_pages(pdf_path, text_path)
    except subprocess.CalledProcessError as exc:
        record("build.pdf_text", False, f"pdftotext failed: {exc.stderr.strip()}")
        write_evidence(evidence, work=work, page_count=page_count, body_start=body_start,
                       renders=renders, text_path=None, log_path=log_path if args.build else None)
        print(f"\nEvidence: {evidence}")
        return 1

    body_start = next(
        (i for i, page in enumerate(pages) if re.search(r"^\s*CHAPTER - 1\s*$", page, re.M)),
        -1,
    )
    record("build.body_start", body_start >= 0, f"chapter 1 at PDF page {body_start + 1} of {page_count}")
    if body_start < 0:
        write_evidence(evidence, work=work, page_count=page_count, body_start=body_start,
                       renders=renders, text_path=text_path, log_path=log_path if args.build else None)
        print(f"\nEvidence: {evidence}")
        return 1

    # --- contents and lists -------------------------------------------------
    front = "\f".join(pages[:body_start])
    for header in ("TABLE OF CONTENTS", "TABLE OF CONTENTS (CONTINUED)", "LIST OF FIGURES",
                   "LIST OF TABLES", "LIST OF ALGORITHMS"):
        record(f"lists.header.{header.lower().replace(' ', '_')}", header in front, header)
    record("lists.no_placeholders", not re.search(r"\.{2,}\s*—", front), "no dotted leader ends in an em dash")

    figure_refs = parse_list_refs(text, "Figure")
    table_refs = parse_list_refs(text, "Table")
    algorithm_refs = parse_list_refs(text, "Algorithm")

    chapter_refs = {n: int(page) for n, page in re.findall(r"^CHAPTER - (\d+) .*?\.{2,}\s*(\d+)\s*$", text, re.M)}
    body_pages = len(pages) - body_start
    bad = [n for n, ref in chapter_refs.items()
           if not (1 <= ref <= body_pages and f"CHAPTER - {n}" in pages[body_start + ref - 1])]
    record("contents.chapter_refs", bool(chapter_refs) and not bad,
           f"{len(chapter_refs)} chapters; bad: {bad or 'none'}")

    def check_refs(kind: str, refs: dict[str, int], labels: list[str]) -> None:
        missing, bad = [], []
        for label in labels:
            number = label.split(" ", 1)[1]
            if number not in refs:
                missing.append(label)
            elif not (1 <= refs[number] <= body_pages
                      and f"{label}:" in pages[body_start + refs[number] - 1]):
                bad.append(f"{label} -> {refs[number]}")
        record(f"contents.{kind.lower()}_refs", not missing and not bad,
               f"{len(labels)} entries; missing: {missing or 'none'}; wrong page: {bad or 'none'}")

    check_refs("Figure", figure_refs, [n for n, _t, _f in model.FIGURES])
    check_refs("Table", table_refs, [n for n, _t in model.TABLES])
    check_refs("Algorithm", algorithm_refs, [n for n, _t in model.ALGORITHMS])

    # --- figures ------------------------------------------------------------
    missing_assets = [f for _n, _t, f in model.FIGURES
                      if not (work / "assets" / f).is_file() or (work / "assets" / f).stat().st_size < 10_000]
    record("figures.assets", not missing_assets, f"{len(model.FIGURES)} referenced; missing/small: {missing_assets or 'none'}")

    from docx import Document  # noqa: PLC0415 - venv dependency, checked by doctor

    doc = Document(str(docx_path))
    record("figures.embedded", len(doc.inline_shapes) >= len(model.FIGURES),
           f"{len(doc.inline_shapes)} inline shapes, {len(model.FIGURES)} figure files")
    record("tables.docx_count", len(doc.tables) >= len(model.TABLES),
           f"{len(doc.tables)} DOCX tables, {len(model.TABLES)} numbered")
    record("build.sections", len(doc.sections) >= 3, f"{len(doc.sections)} sections")

    missing_captions = [f"{label}" for label, _t, _f in model.FIGURES if f"{label}:" not in text]
    record("figures.captions", not missing_captions, f"missing: {missing_captions or 'none'}")
    missing_table_captions = [label for label, _t in model.TABLES if f"{label}:" not in text]
    record("tables.captions", not missing_table_captions, f"missing: {missing_table_captions or 'none'}")
    missing_alg_captions = [label for label, _t in model.ALGORITHMS if f"{label}:" not in text]
    record("algorithms.captions", not missing_alg_captions, f"missing: {missing_alg_captions or 'none'}")

    mockup_figures = {label: title for label, title, _f in model.FIGURES}
    label_problems = []
    for label in ("Figure 4.1", "Figure 4.2", "Figure 4.3", "Figure 4.4", "Figure 5.1"):
        if label in mockup_figures and "mock-up" not in mockup_figures[label]:
            label_problems.append(f"{label} lacks 'mock-up' in caption")
    if "Figure 4.5" in mockup_figures and "synthetic" not in mockup_figures["Figure 4.5"]:
        label_problems.append("Figure 4.5 lacks 'synthetic' in caption")
    flat = normalize(text)
    record("figures.mockup_labels", not label_problems and DISCLAIMER in flat,
           f"caption issues: {label_problems or 'none'}; abstract disclaimer: {DISCLAIMER in flat}")

    # --- evidence renders ---------------------------------------------------
    if not args.no_artifacts:
        wanted = [(1, "cover")]
        toc_page = next((i for i, p in enumerate(pages[:body_start]) if "TABLE OF CONTENTS" in p), -1)
        if toc_page >= 0:
            wanted.append((toc_page + 1, "contents"))
        figures_page = next((i for i, p in enumerate(pages[:body_start]) if "LIST OF FIGURES" in p), -1)
        if figures_page >= 0:
            wanted.append((figures_page + 1, "list-of-figures"))
        wanted.append((body_start + 1, "chapter-1"))
        if "4.1" in figure_refs:
            wanted.append((body_start + figure_refs["4.1"], "figure-4.1"))
        for number, name in wanted:
            rendered = render(pdf_path, number, evidence, name)
            if rendered:
                renders.append(rendered)
        record("evidence.renders", len(renders) == len(wanted),
               f"{len(renders)}/{len(wanted)} pages rendered")

    failed = [c for c in checks if not c["ok"]]
    write_evidence(evidence, work=work, page_count=page_count, body_start=body_start,
                   renders=renders, text_path=text_path, log_path=log_path if args.build else None)
    print(f"\n{len(checks) - len(failed)} passed, {len(failed)} failed")
    print(f"Evidence: {evidence}")
    return 1 if failed else 0


def os_pid() -> int:
    import os

    return os.getpid()


if __name__ == "__main__":
    sys.exit(main())
