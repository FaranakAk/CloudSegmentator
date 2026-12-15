"""Cross-link IMPACT-Seg's TotalSegmentator-MRI training cases with TS-MRI v2.0.0 meta.csv.

Joins IMPACT-Seg case IDs of the form 'Totalsegmentator_MRICADS__sNNNN' (from the
released split files) to the TotalSegmentator MRI dataset v2.0.0 meta.csv by
image_id sNNNN. The link is by dataset case ID only (IMPACT-Seg's crosswalk maps
these to 'MRI/TotalSegMR/sNNNN'); it assumes IMPACT-Seg used the v2.0.0 numbering,
which is an inference that should be confirmed (e.g. by file SHA-256).

Usage:
    python -I crosslink_impactseg_tsmri.py <splits_dir> <meta.csv> <output_csv> <output_summary_md>
"""
import csv
import glob
import os
import re
import sys
from collections import Counter, defaultdict

PAT = re.compile(r"^Totalsegmentator_MRICADS__(s\d{4})$")


def main():
    splits_dir, meta_path, out_csv, out_md = sys.argv[1:5]
    with open(meta_path, encoding="utf-8-sig") as f:
        meta = {r["image_id"]: r for r in csv.DictReader(f, delimiter=";")}
    membership = defaultdict(dict)  # sid -> {fold: partition}
    for path in sorted(glob.glob(os.path.join(splits_dir, "fold*_*.txt"))):
        fold, part = os.path.basename(path)[:-4].split("_", 1)
        if part == "fit":  # 'fit' is reported separately by the authors; keep train/validation/test
            continue
        for line in open(path, encoding="utf-8"):
            m = PAT.match(line.strip())
            if m:
                membership[m.group(1)][fold] = part
    rows = []
    for sid in sorted(membership):
        mrow = meta.get(sid, {})
        rows.append({"ts_mri_image_id": sid,
                     "in_tsmri_v200_meta": sid in meta,
                     "tsmri_split": mrow.get("split", ""),
                     "tsmri_source": mrow.get("source", ""),
                     "tsmri_study_type": mrow.get("study_type", ""),
                     "tsmri_manufacturer": mrow.get("manufacturer", ""),
                     "tsmri_scanning_sequence": mrow.get("scanning_sequence", ""),
                     "tsmri_field_strength": mrow.get("magnetic_field_strength", ""),
                     **{f"impactseg_{k}": v for k, v in sorted(membership[sid].items())}})
    keys = sorted({k for r in rows for k in r}, key=lambda k: (not k.startswith("ts"), k))
    with open(out_csv, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=keys)
        w.writeheader()
        w.writerows(rows)
    src = Counter(r["tsmri_source"] or "<blank/absent>" for r in rows)
    split = Counter((r["tsmri_split"], r["tsmri_source"]) for r in rows)
    idc = [r for r in rows if r["tsmri_source"] == "idc"]
    idc_parts = Counter(tuple(sorted(v for k, v in r.items() if k.startswith("impactseg_")))
                        for r in idc)
    meta_idc_total = sum(1 for r in meta.values() if r["source"] == "idc")
    lines = ["# IMPACT-Seg x TotalSegmentator-MRI v2.0.0 cross-link", "",
             f"- IMPACT-Seg TS-MRI case IDs found in split files: {len(rows)}",
             f"- Of these, present in TS-MRI v2.0.0 meta.csv: {sum(r['in_tsmri_v200_meta'] for r in rows)}",
             f"- By TS-MRI source: {dict(src)}",
             f"- By (TS-MRI split, source): {dict(split)}",
             f"- TS-MRI meta.csv IDC-sourced images in total: {meta_idc_total}; used by IMPACT-Seg: {len(idc)}",
             f"- Partition patterns across IMPACT-Seg folds for IDC-sourced cases: {dict(idc_parts)}",
             "", "Caveat: linkage by dataset case ID (sNNNN), not by file hash or DICOM UID."]
    with open(out_md, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
