"""Survey AMOS VIBE (A6 gs10) outputs for heart / LAA / cord / vertebra labels (supplementary to WS3; no IMPACT on AMOS)."""
import os, csv, glob
import numpy as np, SimpleITK as sitk
from common import *
A = os.path.join(ROOT, "results", "AMOS", "s4_cloud_returned")
IM = os.path.join(ROOT, "data", "raw", "AMOS", "amos22_extracted_s2_2", "amos22")
rows = []
for d in sorted(glob.glob(os.path.join(A, "A6_vibe_recovery", "vibe", "vibeseg_d72826e_id100_amos_*_gs10"))):
    case = "amos_" + d.split("amos_")[1].split("_")[0]
    f = glob.glob(os.path.join(d, "*.nii.gz"))
    img_p = [p for p in (os.path.join(IM, "imagesTr", case + ".nii.gz"), os.path.join(IM, "imagesVa", case + ".nii.gz")) if os.path.exists(p)]
    ts = os.path.join(A, "A5_cohort", "totalseg", "totalseg_c59be95b_total_mr_1p5mm_%s_batch01" % case, "segmentations", "heart.nii.gz")
    r = {"case": case, "vibe": f[0] if f else "", "image": img_p[0] if img_p else "", "ts_heart_exists": os.path.exists(ts)}
    if not f or not img_p: rows.append(r); continue
    try:
        img = sitk.ReadImage(img_p[0]); v = sitk.ReadImage(f[0])
    except RuntimeError as e:
        r["note"] = "ITK read failure"; rows.append(r); continue
    ok, why = same_grid(img, v); r["vibe_grid"] = why
    a = to_array(v); sp = np.prod(v.GetSpacing()) / 1000
    for n, k in [("heart", 24), ("laa", 34), ("cord", 52), ("channel", 71), ("vbody", 69), ("vpost", 70)]:
        r[n + "_ml"] = round(float((a == k).sum() * sp), 2)
    r["si_cos"] = round(physical_si_axis(img)[2], 3)
    rows.append(r); print({k: r[k] for k in r if k not in ("vibe", "image")}, flush=True)
keys = []
for r in rows:
    for k in r:
        if k not in keys: keys.append(k)
with open(os.path.join(T2, "investigation", "amos_vibe_case_survey.csv"), "w", newline="", encoding="utf-8") as fh:
    w = csv.DictWriter(fh, keys); w.writeheader(); w.writerows(rows)
