"""Verify the Action Item 4 package (stdlib only; nothing in the package is modified).

    python -I -B tools/verify_package.py                    # all checks except figures
    python -I -B tools/verify_package.py --figures PYTHON   # also rebuild F1-F3 with an interpreter that has matplotlib
    python -I -B tools/verify_package.py --write-manifest   # maintainers only: rewrite package_manifest.sha256

Checks:
  1. every file matches package_manifest.sha256, and no unlisted file is present;
  2. withheld files (AMOS-image evidence sheets, full Word summary, study-edition workbook, review ZIPs, v2.0 files) are absent;
  3. the refined tables and build checks are rebuilt byte-identically from the Task 1 tables and Task 2 curation
     (task2/scripts/build_refined.py, run in a temporary copy);
  4. the workbook is rebuilt with identical content (all members except the creation timestamp in docProps/core.xml);
  5. optional: the figures are rebuilt byte-identically;
  6. the public Word summary contains the headline numbers and no AMOS images;
  7. no absolute user paths or e-mail addresses in text files;
  8. public edition without SNOMED CT code mappings: no snomed_existing column in any table or workbook sheet, no
     numeric concept codes in the terminology-qualification columns, and no "code meaning" cells in any CSV, the
     workbook or the Word summary.
"""
import argparse, csv, hashlib, re, shutil, subprocess, sys, tempfile, zipfile
from pathlib import Path

PKG = Path(__file__).resolve().parents[1]
AC = PKG / "anatomical_correspondence"
T2 = AC / "task2"
MANIFEST = PKG / "package_manifest.sha256"
XLSX = "task2/deliverables/IDC_MRI_anatomical_correspondence_v2.1_public.xlsx"  # public edition (no SNOMED CT mappings)
PUBLIC_DOCX = PKG / "docs" / "IDC_MRI_anatomical_correspondence_meeting_summary_v2.1_public.docx"
WITHHELD = ["task2/evidence_sheets/E3_vertebrae_body_vs_whole.png", "task2/evidence_sheets/E4_spinal_cord_vs_canal.png",
            "task2/evidence_sheets/E5_heart_laa_amos_0549.png",
            "task2/deliverables/IDC_MRI_anatomical_correspondence_meeting_summary_v2.1_2026-12-15.docx",
            "task2/deliverables/IDC_MRI_anatomical_correspondence_v2_2026-12-14.xlsx",
            "task2/deliverables/IDC_MRI_anatomical_correspondence_v2.1_2026-12-14.xlsx",
            "task2/deliverables/IDC_MRI_anatomical_correspondence_meeting_summary_2026-12-15.docx",
            "task2/versions", "task2/review", "review"]
HEADLINES = ["287 MRI output labels", "283 named anatomical output labels", "101 correspondence rows",
             "54 selected multi-model comparison targets", "20 provisional direct four-model candidates",
             "14 conditional four-model targets", "Public edition"]
RESULTS = []


def check(cid, ok, detail):
    RESULTS.append((cid, ok, detail))
    print("%-8s %s  %s" % (cid, "PASS" if ok else "FAIL", detail))


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def files():
    skip = {MANIFEST}
    return sorted(p for p in PKG.rglob("*") if p.is_file() and p not in skip and "__pycache__" not in p.parts and ".git" not in p.parts)


def write_manifest():
    MANIFEST.write_text("".join("%s  %s\n" % (sha(p), p.relative_to(PKG).as_posix()) for p in files()), encoding="utf-8", newline="\n")
    print("wrote", MANIFEST)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--figures", metavar="PYTHON")
    ap.add_argument("--write-manifest", action="store_true")
    a = ap.parse_args()
    if a.write_manifest:
        write_manifest()
        return 0

    # 1-2. manifest and withheld files
    rec = dict(reversed(l.split("  ", 1)) for l in MANIFEST.read_text(encoding="utf-8").splitlines() if l)
    have = {p.relative_to(PKG).as_posix(): p for p in files()}
    bad = [r for r, h in rec.items() if r not in have or sha(have[r]) != h]
    extra = sorted(set(have) - set(rec))
    check("MAN-01", not bad and not extra, "%d files match package_manifest.sha256 (mismatched or missing: %s; unlisted: %s)" % (len(rec), bad or "none", extra or "none"))
    present = [w for w in WITHHELD if (AC / w).exists()]
    check("WH-01", not present, "withheld files absent (present: %s)" % (present or "none"))

    # 3-5. rebuild in a temporary copy
    with tempfile.TemporaryDirectory() as tmp:
        cp = Path(tmp) / "pkg"
        shutil.copytree(PKG, cp, ignore=shutil.ignore_patterns("__pycache__", ".git"))
        tac = cp / "anatomical_correspondence"
        r = subprocess.run([sys.executable, "-I", "-B", str(tac / "task2/scripts/build_refined.py")], capture_output=True, text=True)
        outs = sorted((T2 / "refined").glob("*")) + [T2 / "validation/build_checks_v2.csv"]
        diff = [p.relative_to(AC).as_posix() for p in outs if sha(p) != sha(tac / p.relative_to(AC))]
        check("REB-01", r.returncode == 0 and not diff, "build_refined.py (%s) reproduces %d files byte-identically (different: %s)" % (r.stdout.strip().splitlines()[-1] if r.stdout.strip() else r.stderr[-200:], len(outs), diff or "none"))
        r = subprocess.run([sys.executable, "-I", "-B", str(tac / "task2/scripts/build_workbook.py")], capture_output=True, text=True)
        with zipfile.ZipFile(AC / XLSX) as za, zipfile.ZipFile(tac / XLSX) as zb:
            same_names = za.namelist() == zb.namelist()
            d = [n for n in za.namelist() if n != "docProps/core.xml" and za.read(n) != zb.read(n)]
        check("REB-02", r.returncode == 0 and same_names and not d, "build_workbook.py reproduces the workbook content (all members except the creation timestamp; different: %s)" % (d or "none"))
        if a.figures:
            r = subprocess.run([a.figures, "-B", str(tac / "task2/scripts/make_figures.py")], capture_output=True, text=True)
            figs = sorted((T2 / "figures").glob("*.png"))
            d = [p.name for p in figs if sha(p) != sha(tac / "task2/figures" / p.name)]
            check("REB-03", r.returncode == 0 and not d, "make_figures.py reproduces %d figures byte-identically (different: %s) %s" % (len(figs), d or "none", r.stderr[-300:] if r.returncode else ""))

    # 6. public Word summary
    with zipfile.ZipFile(PUBLIC_DOCX) as z:
        text = re.sub(r"<[^>]+>", "", z.read("word/document.xml").decode("utf-8"))
        media = sorted(n for n in z.namelist() if n.startswith("word/media/"))
    miss = [h for h in HEADLINES if h not in text]
    check("DOC-01", not miss and len(media) == 5 and text.count("is omitted from this public edition") == 3,
          "public summary: headline numbers present (missing: %s); %d images (F1-F3, E1, E2); 3 omission notes" % (miss or "none", len(media)))

    # 7. personal paths / addresses
    pat = re.compile(r"[A-Za-z]:\\Users\\|/Users/[a-z]|/home/[a-z]|[\w.+-]+@(?!users\.noreply)[\w-]+\.(?:com|org|edu|net)")
    hits = []
    for p in files():
        if p.suffix.lower() in {".md", ".csv", ".json", ".py", ".txt", ".sha256"}:
            for m in pat.finditer(p.read_text(encoding="utf-8", errors="replace")):
                hits.append("%s: %s" % (p.relative_to(PKG).as_posix(), m.group(0)))
    check("PRIV-01", not hits, "no absolute user paths or e-mail addresses in text files (found: %s)" % (hits[:5] or "none"))

    # 8. SNOMED CT code mappings excluded
    code = re.compile(r"(?<![\w.])\d{6,18}(?![\w.])")
    pair = re.compile(r"^\s*\d{6,18}\s+[A-Z]")  # "code Meaning"
    found = []
    for p in files():
        rel = p.relative_to(PKG).as_posix()
        if p.suffix.lower() == ".csv":
            with open(p, encoding="utf-8", newline="") as fh:
                rows = list(csv.reader(fh))
            if not rows:
                continue
            hdr = rows[0]
            if "snomed_existing" in hdr:
                found.append(rel + ": snomed_existing column")
            qcols = [i for i, h in enumerate(hdr) if h in ("snomed_qualification", "qualification")]
            for r in rows[1:]:
                if any(i < len(r) and code.search(r[i]) for i in qcols) or any(pair.match(c) for c in r):
                    found.append(rel + ": coded cell")
                    break
        elif p.suffix.lower() in (".xlsx", ".docx"):
            with zipfile.ZipFile(p) as z:
                for n in z.namelist():
                    if n.endswith(".xml"):
                        x = z.read(n).decode("utf-8", errors="replace")
                        cells = re.findall(r"<(?:t|w:t)(?:\s[^>]*)?>([^<]*)</(?:t|w:t)>", x)
                        if "snomed_existing" in x or "Existing SNOMED" in x or any(pair.match(c) for c in cells):
                            found.append(rel + "!" + n)
    check("SNO-01", not found, "no SNOMED CT code mappings in tables, workbook or Word summary (found: %s)" % (found[:5] or "none"))

    fails = sum(not ok for _, ok, _ in RESULTS)
    print("%d PASS, %d FAIL" % (len(RESULTS) - fails, fails))
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
