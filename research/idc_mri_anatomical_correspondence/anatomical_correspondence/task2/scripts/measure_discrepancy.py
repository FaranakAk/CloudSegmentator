"""Decompose liver and heart volume differences between models (descriptive output behaviour).

For a pair (A = narrower mask, B = wider mask), the voxels that B labels as the structure and A does
not ("B-only") are described by (i) their distance to A's mask surface and (ii) what model A labels
them instead. This separates boundary-convention differences from inclusion of adjacent structures
such as the intrahepatic IVC, portal vessels or great-vessel roots. Same geometry rules as measure.py.
"""
import os, csv
import numpy as np
from scipy import ndimage as ndi
from common import ROOT, AC, T2
import measure as M

INV = {}
for m, f in (("MRS", "mrs"), ("VIBE", "vibe"), ("IMPACT", "impact")):
    with open(os.path.join(AC, "inventories", f + "_native_labels.csv"), encoding="utf-8") as fh:
        INV[m] = {int(r["output_id"]): r["native_name"] for r in csv.DictReader(fh) if r["output_id"].strip().isdigit()}
TS_NEIGH = ["inferior_vena_cava", "portal_vein_and_splenic_vein", "gallbladder", "kidney_right", "stomach", "duodenum",
            "colon", "aorta", "lung_right", "lung_left", "heart", "liver", "esophagus", "pancreas", "spleen", "small_bowel",
            "adrenal_gland_right"]


def composition(model, region):
    out = {}
    n = int(region.sum())
    if n == 0:
        return out
    if model.kind == "multilabel":
        ids, cnt = np.unique(model.arr[region], return_counts=True)
        for i, c in zip(ids, cnt):
            out["background" if i == 0 else INV[model.name].get(int(i), str(i))] = int(c)
    else:
        used = np.zeros(n, dtype=bool)
        for lab in TS_NEIGH:
            m = model.mask(lab)
            if m is None:
                continue
            hit = m[region]
            c = int((hit & ~used).sum())
            if c:
                out[lab] = c
            used |= hit
        out["background_or_other"] = int((~used).sum())
    return out


def decompose(case, img, ms, label, a, b):
    A, B = ms[a].mask(label), ms[b].mask(label)
    if A is None or B is None or not A.any() or not B.any():
        return []
    vml = M.vox_ml(img)
    bonly = B & ~A
    sp = img.GetSpacing()[::-1]  # array order (z, y, x)
    dist = ndi.distance_transform_edt(~A, sampling=sp)
    d = dist[bonly]
    comp = composition(ms[a], bonly)
    top = sorted(comp.items(), key=lambda kv: -kv[1])[:6]
    row = {"case": case, "structure": label, "narrower_A": a, "wider_B": b,
           "A_ml": M.r(A.sum() * vml), "B_ml": M.r(B.sum() * vml), "B_only_ml": M.r(bonly.sum() * vml),
           "B_only_within_3mm_of_A_frac": M.r((d <= 3.0).mean(), 3),
           "B_only_3to10mm_frac": M.r(((d > 3.0) & (d <= 10.0)).mean(), 3),
           "B_only_beyond_10mm_frac": M.r((d > 10.0).mean(), 3),
           "B_only_labelled_by_A_as": "; ".join("%s %.1f ml" % (k, v * vml) for k, v in top)}
    if "VIBE" in ms and ms["VIBE"].ok and b != "VIBE" and a != "VIBE":
        vc = composition(ms["VIBE"], bonly)
        row["B_only_labelled_by_VIBE_as"] = "; ".join("%s %.1f ml" % (k, v * vml) for k, v in sorted(vc.items(), key=lambda kv: -kv[1])[:6])
    return [row]


def main():
    rows = []
    plan = {"C01": [("liver", "TS", x) for x in ("MRS", "VIBE", "IMPACT")] + [("heart", "TS", x) for x in ("MRS", "VIBE", "IMPACT")],
            "amos_0549": [("liver", "TS", x) for x in ("MRS", "VIBE")] + [("heart", "TS", x) for x in ("MRS", "VIBE")],
            "amos_0575": [("liver", "TS", x) for x in ("MRS", "VIBE")] + [("heart", "TS", x) for x in ("MRS", "VIBE")]}
    for c in ("s0996", "s1091", "s1119", "s1153"):
        plan[c] = [("liver", "TS", x) for x in ("MRS", "IMPACT", "REF")] + [("liver", "REF", x) for x in ("MRS", "IMPACT")] + \
                  [("heart", "TS", x) for x in ("MRS", "IMPACT")]
    for case, pairs in plan.items():
        print("case", case, flush=True)
        img, ms, _ = M.load_case(case)
        for lab, a, b in pairs:
            rows += decompose(case, img, ms, lab, a, b)
    M.write_csv("liver_heart_discrepancy_decomposition.csv", rows)


if __name__ == "__main__":
    main()
