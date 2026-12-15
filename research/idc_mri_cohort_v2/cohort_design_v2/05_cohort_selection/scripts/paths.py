"""Shared paths. Image data live in the project's ignored data/ folder."""
import sys, hashlib, csv; from pathlib import Path
STEP = Path(__file__).resolve().parents[1]; PROJECT = STEP.parents[1]; DESIGN = STEP.parent / "04_cohort_design"
RAW = PROJECT / "data/raw/idc_cohort_v2"; NII = PROJECT / "data/derived/idc_cohort_v2/nifti"; SEL = STEP / "selection"; QC = STEP / "technical_qc"; VIS = STEP / "visual_qc"
ACTIVE = SEL / "active_cohort_manifest.csv"  # initial selection with technical replacements applied; equals it if there are none


def sha256(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def read(p): return list(csv.DictReader(open(p, encoding="utf-8-sig", newline="")))
def write(p, rows):
    p.parent.mkdir(parents=True, exist_ok=True); keys = list(dict.fromkeys(k for r in rows for k in r))
    with open(p, "w", encoding="utf-8", newline="") as f: w = csv.DictWriter(f, keys, lineterminator="\n"); w.writeheader(); w.writerows(rows)
