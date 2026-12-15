"""Union of IDC-sourced TotalSegmentator-MRI v2 dataset images used in training
by TotalSegmentator MRI (pinned v2 weights) and/or IMPACT-Seg (fine-3d).

Inputs (standard library only):
  meta_csv       TotalSegmentator-MRI dataset v2.0.0 meta.csv (semicolon-separated)
  crosslink_csv  output of crosslink_impactseg_tsmri.py
Outputs:
  out_csv        one row per IDC-sourced image (source == 'idc')
  out_md         counts summary

Definitions:
  trained_by_ts      TS-MRI split == 'train' (the pinned total_mr weights' 1088 training
                     subjects = 561 train MRI + 527 CT; internal test images are not training)
  trained_by_impact  case ID appears in an IMPACT-Seg 'train' partition in >= 1 fold
Caveat: linkage is by dataset case ID (sNNNN), not by file hash or DICOM UID.
No IDC SeriesInstanceUID is available for any of these images.

Usage: python -I compute_idc_training_union.py <meta_csv> <crosslink_csv> <out_csv> <out_md>
"""
import csv
import hashlib
import sys


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def main(meta_csv, crosslink_csv, out_csv, out_md):
    with open(meta_csv, encoding="utf-8-sig", newline="") as f:
        meta = list(csv.DictReader(f, delimiter=";"))
    idc = {r["image_id"]: r for r in meta if r.get("source", "").strip() == "idc"}

    with open(crosslink_csv, encoding="utf-8-sig", newline="") as f:
        xl = {r["ts_mri_image_id"]: r for r in csv.DictReader(f)}
    fold_cols = [f"impactseg_fold{i}" for i in range(1, 6)]

    rows = []
    for image_id in sorted(idc):
        split = idc[image_id]["split"].strip()
        x = xl.get(image_id)
        parts = [x[c] for c in fold_cols] if x else [""] * 5
        n_train_folds = sum(p == "train" for p in parts)
        trained_ts = split == "train"
        trained_imp = n_train_folds >= 1
        rows.append({
            "ts_mri_image_id": image_id,
            "tsmri_v200_split": split,
            "in_impactseg": bool(x),
            "impactseg_train_fold_count": n_train_folds if x else "",
            "impactseg_partitions_f1_f5": "|".join(parts) if x else "",
            "trained_by_totalseg_mri_v2_weights": trained_ts,
            "trained_by_impactseg_fine3d": trained_imp,
            "trained_by_either": trained_ts or trained_imp,
            "idc_series_instance_uid": "UNAVAILABLE",
        })

    with open(out_csv, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)

    n = len(rows)
    ts_train = sum(r["trained_by_totalseg_mri_v2_weights"] for r in rows)
    ts_test = sum(r["tsmri_v200_split"] == "test" for r in rows)
    imp = sum(r["trained_by_impactseg_fine3d"] for r in rows)
    both = sum(r["trained_by_totalseg_mri_v2_weights"] and r["trained_by_impactseg_fine3d"] for r in rows)
    imp_only = sum(r["trained_by_impactseg_fine3d"] and not r["trained_by_totalseg_mri_v2_weights"] for r in rows)
    union = sum(r["trained_by_either"] for r in rows)
    neither = n - union
    min_folds = min((r["impactseg_train_fold_count"] for r in rows if r["in_impactseg"]), default="")

    lines = [
        "# IDC-sourced TotalSegmentator-MRI v2 images used in training (TS MRI and/or IMPACT-Seg)",
        "",
        f"- Input meta.csv sha256 (current identity): `{sha256(meta_csv)}`",
        f"- Input crosslink sha256 (current identity): `{sha256(crosslink_csv)}`",
        f"- IDC-sourced dataset images (`source=idc`): {n} (TS-MRI train {ts_train}, internal test {ts_test})",
        f"- Used in IMPACT-Seg training (>= 1 fold): {imp}; minimum train-fold count among them: {min_folds} of 5",
        f"- Trained on by both models: {both}",
        f"- IMPACT-Seg training only (TS-MRI internal-test images): {imp_only}",
        f"- **Union, trained on by at least one model: {union}** (= {ts_train} + {imp} - {both})",
        f"- In neither training set (TS-MRI internal test, not used by IMPACT-Seg): {neither}",
        "",
        "Caveat: linkage by dataset case ID (sNNNN) only, not by file hash or DICOM UID. "
        "No IDC SeriesInstanceUID is available for any image (see "
        "`evidence/idc_training_series_uid_mapping_search.md`).",
        "",
    ]
    with open(out_md, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))
    print("\n".join(lines))


if __name__ == "__main__":
    if len(sys.argv) != 5:
        sys.exit(__doc__)
    main(*sys.argv[1:])
