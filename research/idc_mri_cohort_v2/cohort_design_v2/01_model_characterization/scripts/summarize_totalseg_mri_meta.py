"""Summarize the TotalSegmentator MRI dataset v2.0.0 meta.csv (616 MRI) by split and source.

Input: meta.csv extracted (CRC-verified) from Zenodo record 14710732 with
remote_zip_member.py. Output: a markdown summary of categorical distributions
and numeric ranges, stratified by source (idc vs other) and split.

Usage:
    python -I summarize_totalseg_mri_meta.py <meta.csv> <output_md>
"""
import csv
import statistics
import sys
from collections import Counter

CATEGORICAL = ["split", "source", "institute", "study_type", "manufacturer",
               "scanner_model", "scanning_sequence", "magnetic_field_strength", "gender"]
NUMERIC = ["slice_thickness", "repetition_time", "echo_time", "age"]


def num(v):
    try:
        return float(v)
    except ValueError:
        return None


def describe(rows, title):
    out = [f"### {title} (n = {len(rows)})", ""]
    for c in CATEGORICAL:
        cnt = Counter((r[c] or "<blank>") for r in rows)
        out.append(f"- **{c}**: " + "; ".join(f"{k}: {v}" for k, v in cnt.most_common()))
    for c in NUMERIC:
        vals = [x for x in (num(r[c]) for r in rows) if x is not None]
        if vals:
            q = statistics.quantiles(vals, n=4) if len(vals) > 1 else [vals[0]] * 3
            out.append(f"- **{c}**: n_reported={len(vals)}, min={min(vals):g}, "
                       f"Q1={q[0]:g}, median={q[1]:g}, Q3={q[2]:g}, max={max(vals):g}")
        else:
            out.append(f"- **{c}**: none reported")
    return out + [""]


def main():
    src, dst = sys.argv[1], sys.argv[2]
    with open(src, encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f, delimiter=";"))
    lines = ["# TotalSegmentator MRI dataset v2.0.0 — meta.csv summary", "",
             f"Source file: `{src}` (Zenodo record 14710732, member meta.csv, CRC-verified).",
             "Columns: " + ", ".join(rows[0].keys()), "",
             "Blank values are reported as `<blank>`; the file does not contain DICOM UIDs.", ""]
    lines += describe(rows, "All images")
    for s in sorted({r["source"] or "<blank>" for r in rows}):
        lines += describe([r for r in rows if (r["source"] or "<blank>") == s], f"source = {s}")
    for s in sorted({r["split"] for r in rows}):
        lines += describe([r for r in rows if r["split"] == s], f"split = {s}")
    cross = Counter((r["split"], r["source"] or "<blank>") for r in rows)
    lines += ["### split x source", ""] + [f"- {k[0]} / {k[1]}: {v}" for k, v in sorted(cross.items())]
    with open(dst, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    print(f"wrote {dst}")


if __name__ == "__main__":
    main()
