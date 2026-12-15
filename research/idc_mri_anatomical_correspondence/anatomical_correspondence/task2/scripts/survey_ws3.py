"""Survey WS3 cases: geometry agreement and presence of pelvic/spine labels per model."""
import os, csv, sys
import numpy as np, SimpleITK as sitk
from common import *

CASES = sorted(os.listdir(os.path.join(ROOT, "results", "ws3_mrseg200_base_v12")))
TS_NAMES = ["iliac_artery_left","iliac_artery_right","iliac_vena_left","iliac_vena_right","hip_left","sacrum",
            "vertebrae","spinal_cord","heart","liver","aorta","inferior_vena_cava"]
IMP = {"common_iliac_artery_left":50,"common_iliac_artery_right":51,"common_iliac_vein_left":52,"common_iliac_vein_right":53,
       "sacrum":68,"vertebrae_any":list(range(18,42)),"spinal_canal":103,"myocardium":44}
rows = []
for c in CASES:
    p = ws3_paths(c)
    if not os.path.exists(p["image"]):
        rows.append({"case": c, "note": "image missing"}); continue
    try:
        img = sitk.ReadImage(p["image"])
    except RuntimeError as e:
        rows.append({"case": c, "note": "EXCLUDED: image not readable by ITK (non-orthonormal/sheared affine); not resampled"}); print(c, "excluded"); continue
    r = {"case": c, "size": "x".join(map(str, img.GetSize())), "spacing": "x".join("%.2f" % s for s in img.GetSpacing())}
    ax, sg, cosv = physical_si_axis(img); r["si_axis"] = ax; r["si_cos"] = round(cosv, 3)
    for name in TS_NAMES:
        f = os.path.join(p["TS_dir"], name + ".nii.gz")
        if not os.path.exists(f): r["TS_" + name] = "missing"; continue
        m = sitk.ReadImage(f); ok, why = same_grid(img, m)
        r["TS_grid"] = why if not ok else "match"
        r["TS_" + name] = int(to_array(m).astype(bool).sum())
    f = first_file(p["MRS"])
    if f:
        m = sitk.ReadImage(f); ok, why = same_grid(img, m); r["MRS_grid"] = why
        a = to_array(m)
        for k, n in [(16,"lia"),(17,"ria"),(18,"liv"),(19,"riv"),(25,"spine")]:
            r["MRS_" + n] = int((a == k).sum())
    if os.path.exists(p["IMPACT"]):
        m = sitk.ReadImage(p["IMPACT"]); ok, why = same_grid(img, m); r["IMP_grid"] = why
        a = to_array(m)
        for n, k in IMP.items():
            r["IMP_" + n] = int(np.isin(a, k).sum()) if isinstance(k, list) else int((a == k).sum())
    else:
        r["IMP_grid"] = "no ens5mean output"
    rows.append(r); print(r, flush=True)
keys = []
for r in rows:
    for k in r:
        if k not in keys: keys.append(k)
os.makedirs(os.path.join(T2, "investigation"), exist_ok=True)
with open(os.path.join(T2, "investigation", "ws3_case_survey.csv"), "w", newline="", encoding="utf-8") as fh:
    w = csv.DictWriter(fh, keys); w.writeheader(); w.writerows(rows)
