"""Task 2 focused anatomical investigation: targeted mask measurements on EXISTING outputs.

No inference, no downloads. Every mask is reoriented to LPS with SimpleITK.DICOMOrient
(an exact axis permutation/flip: no interpolation) and then required to share the image grid
exactly; otherwise the model/case is excluded and logged. Nothing is resampled.

Cases
  C01        IDC TCGA-G3-A7M7 AX T1 VIBE FS PRE (liver-centred; four models).
  s0996, s1091, s1119, s1153   TotalSegmentator-MRI v3 dataset, test split, axial GRE, trunk to
             proximal thigh (TS, MRS, IMPACT + TS-v3 reference masks "REF"; no VIBE run on WS3).
  amos_0549, amos_0575   AMOS22 MRI (TS, MRS, VIBE; no IMPACT run on AMOS). Supplementary for
             VIBE heart/LAA and VIBE spinal cord/channel.

Outputs: task2/investigation/*.csv, geometry_log.csv, measurements_summary.json
"""
import os, csv, json, glob
import numpy as np
import SimpleITK as sitk
from scipy import ndimage as ndi
from common import ROOT, T2, ws3_paths, c01_paths, first_file, same_grid, write_json

OUT = os.path.join(T2, "investigation")
os.makedirs(OUT, exist_ok=True)

# ---- label dictionaries (native IDs from Task 1 inventories) --------------------------------
MRS = {"liver": [5], "heart": [12], "aorta": [13], "inferior_vena_cava": [14], "portal_vein_and_splenic_vein": [15],
       "iliac_artery_left": [16], "iliac_artery_right": [17], "iliac_vena_left": [18], "iliac_vena_right": [19],
       "vertebrae": [25], "sacrum": [26], "femur_left": [29], "femur_right": [30]}
VIBE = {"liver": [5], "heart": [24], "atrial_appendage_left": [34], "heart_plus_laa": [24, 34], "aorta": [25],
        "inferior_vena_cava": [36], "portal_vein_and_splenic_vein": [37],
        "iliac_artery_left": [38], "iliac_artery_right": [39], "iliac_vena_left": [40], "iliac_vena_right": [41],
        "spinal_cord": [52], "spinal_channel": [71], "cord_plus_channel": [52, 71], "inner_fat": [67],
        "vertebra_body": [69], "vertebra_posterior_elements": [70], "vertebrae": [69, 70],
        "sacrum": [23], "femur_left": [48], "femur_right": [49]}
IMP = {"liver": [5], "aorta": [7], "inferior_vena_cava": [8], "portal_vein_and_splenic_vein": [9],
       "heart": [44, 45, 46, 47, 48], "heart_atrium_left": [45],
       "iliac_artery_left": [50], "iliac_artery_right": [51], "iliac_vena_left": [52], "iliac_vena_right": [53],
       "vertebrae": list(range(18, 42)), "vertebrae_l1": [22], "vertebrae_l5": [18], "spinal_canal": [103],
       "sacrum": [68], "femur_left": [64], "femur_right": [65]}
TSN = ["liver", "heart", "aorta", "inferior_vena_cava", "portal_vein_and_splenic_vein", "iliac_artery_left",
       "iliac_artery_right", "iliac_vena_left", "iliac_vena_right", "vertebrae", "spinal_cord", "sacrum",
       "femur_left", "femur_right"]

GEOLOG = []


class Model:
    """Provides boolean masks on the LPS-oriented image grid."""
    def __init__(self, case, name, ref_img, kind, src, labels=None):
        self.case, self.name, self.kind, self.src, self.labels = case, name, kind, src, labels or {}
        self.ok, self.arr, self.cache = False, None, {}
        self.ref = ref_img
        if kind == "multilabel":
            if not src or not os.path.exists(src):
                self._log("MISSING", "output not found"); return
            img = sitk.DICOMOrient(sitk.ReadImage(src), "LPS")
            ok, why = same_grid(ref_img, img)
            self._log("MATCH" if ok else "GEOMETRY_MISMATCH", why, src)
            if ok:
                self.ok, self.arr = True, sitk.GetArrayFromImage(img)
        else:  # per-label directory
            if not src or not os.path.isdir(src):
                self._log("MISSING", "output dir not found"); return
            probe = os.path.join(src, "liver.nii.gz")
            img = sitk.DICOMOrient(sitk.ReadImage(probe), "LPS")
            ok, why = same_grid(ref_img, img)
            self._log("MATCH" if ok else "GEOMETRY_MISMATCH", why + " (probe liver.nii.gz)", src)
            self.ok = ok

    def _log(self, status, why, src=""):
        GEOLOG.append({"case": self.case, "model": self.name, "status": status, "detail": why,
                       "source": os.path.relpath(src, ROOT) if src else "",
                       "transform": "DICOMOrient->LPS (exact permutation/flip, no interpolation); no resampling"})

    def has(self, label):
        return self.ok and (label in self.labels if self.kind == "multilabel"
                            else os.path.exists(os.path.join(self.src, label + ".nii.gz")))

    def mask(self, label):
        if not self.has(label):
            return None
        if label not in self.cache:
            if self.kind == "multilabel":
                self.cache[label] = np.isin(self.arr, self.labels[label])
            else:
                img = sitk.DICOMOrient(sitk.ReadImage(os.path.join(self.src, label + ".nii.gz")), "LPS")
                ok, why = same_grid(self.ref, img)
                if not ok:
                    self._log("GEOMETRY_MISMATCH", why, os.path.join(self.src, label + ".nii.gz")); return None
                self.cache[label] = sitk.GetArrayFromImage(img) > 0
        return self.cache[label]


def load_case(case):
    if case == "C01":
        p = c01_paths()
        img_path = first_file(p["image"])
        models = [("TS", "dir", p["TS_dir"], None), ("MRS", "multilabel", first_file(p["MRS"]), MRS),
                  ("VIBE", "multilabel", p["VIBE"], VIBE), ("IMPACT", "multilabel", p["IMPACT"], IMP)]
    elif case.startswith("amos"):
        A = os.path.join(ROOT, "results", "AMOS", "s4_cloud_returned")
        IM = os.path.join(ROOT, "data", "raw", "AMOS", "amos22_extracted_s2_2", "amos22")
        img_path = [q for q in (os.path.join(IM, "imagesTr", case + ".nii.gz"), os.path.join(IM, "imagesVa", case + ".nii.gz")) if os.path.exists(q)][0]
        models = [("TS", "dir", os.path.join(A, "A5_cohort", "totalseg", "totalseg_c59be95b_total_mr_1p5mm_%s_batch01" % case, "segmentations"), None),
                  ("MRS", "multilabel", first_file(os.path.join(A, "A5_cohort", "mrseg", "mrseg200_w120base_5fold_%s_batch01" % case, "segmentation")), MRS),
                  ("VIBE", "multilabel", first_file(os.path.join(A, "A6_vibe_recovery", "vibe", "vibeseg_d72826e_id100_%s_gs10" % case)), VIBE)]
    else:
        p = ws3_paths(case)
        img_path = p["image"]
        models = [("TS", "dir", p["TS_dir"], None), ("MRS", "multilabel", first_file(p["MRS"]), MRS),
                  ("IMPACT", "multilabel", p["IMPACT"], IMP), ("REF", "dir", p["reference_dir"], None)]
    img = sitk.DICOMOrient(sitk.ReadImage(img_path), "LPS")
    d = np.array(img.GetDirection()).reshape(3, 3)
    oblique = float(np.max(np.abs(d - np.eye(3))))
    GEOLOG.append({"case": case, "model": "IMAGE", "status": "REFERENCE_GRID",
                   "detail": "size=%s spacing=%s max|dir-I|=%.4f" % (img.GetSize(), tuple(round(s, 4) for s in img.GetSpacing()), oblique),
                   "source": os.path.relpath(img_path, ROOT), "transform": "DICOMOrient->LPS"})
    ms = {n: Model(case, n, img, k, s, l) for n, k, s, l in models}
    return img, ms, oblique


# ---- geometry helpers (LPS array a[k=S, j=P, i=L]) -----------------------------------------
def zcoords(img):
    return img.GetOrigin()[2] + np.arange(img.GetSize()[2]) * img.GetSpacing()[2]

def ycoords(img):
    return img.GetOrigin()[1] + np.arange(img.GetSize()[1]) * img.GetSpacing()[1]

def vox_ml(img):
    return float(np.prod(img.GetSpacing())) / 1000.0

def z_extent(m, img):
    if m is None or not m.any():
        return None, None
    ks = np.where(m.any(axis=(1, 2)))[0]
    z = zcoords(img)
    return float(z[ks.min()]), float(z[ks.max()])

def touches_si_boundary(m):
    if m is None or not m.any():
        return ""
    ks = np.where(m.any(axis=(1, 2)))[0]
    t = []
    if ks.min() == 0: t.append("inferior_FOV_edge")
    if ks.max() == m.shape[0] - 1: t.append("superior_FOV_edge")
    return ";".join(t)

def r(x, n=1):
    return "" if x is None else round(float(x), n)


# ---- Priority 1: liver vs intrahepatic vessels / IVC / porta-hepatis fat --------------------
def liver_measures(case, img, ms):
    rows, vml = [], vox_ml(img)
    vessel_labels = ["inferior_vena_cava", "portal_vein_and_splenic_vein"]
    for la, A in ms.items():
        L = A.mask("liver")
        if L is None or not L.any():
            continue
        filled = np.zeros_like(L)
        for k in np.where(L.any(axis=(1, 2)))[0]:
            filled[k] = ndi.binary_fill_holes(L[k])
        holes = filled & ~L
        rows.append({"case": case, "liver_model": la, "structure_model": la, "structure": "(enclosed holes in liver, per axial slice)",
                     "liver_ml": r(L.sum() * vml), "hull_ml": r(filled.sum() * vml), "structure_ml_in_hull": r(holes.sum() * vml),
                     "fraction_of_structure_in_hull_labelled_liver": "", "liver_touches_FOV_edge": touches_si_boundary(L)})
        for sb, B in ms.items():
            for s in vessel_labels + (["inner_fat"] if sb == "VIBE" else []):
                S = B.mask(s)
                if S is None or not S.any():
                    continue
                inhull = S & filled
                if not inhull.any():
                    continue
                rows.append({"case": case, "liver_model": la, "structure_model": sb, "structure": s,
                             "liver_ml": r(L.sum() * vml), "hull_ml": r(filled.sum() * vml),
                             "structure_ml_in_hull": r(inhull.sum() * vml, 2),
                             "fraction_of_structure_in_hull_labelled_liver": r((inhull & L).sum() / inhull.sum(), 3),
                             "liver_touches_FOV_edge": touches_si_boundary(L)})
    return rows


def pairwise_overlap(case, img, ms, label):
    rows, vml, names = [], vox_ml(img), [n for n in ms]
    for i, a in enumerate(names):
        for b in names[i + 1:]:
            A, B = ms[a].mask(label), ms[b].mask(label)
            if A is None or B is None or not A.any() or not B.any():
                continue
            inter = (A & B).sum()
            rows.append({"case": case, "structure": label, "model_a": a, "model_b": b, "a_ml": r(A.sum() * vml),
                         "b_ml": r(B.sum() * vml), "a_only_ml": r((A & ~B).sum() * vml), "b_only_ml": r((B & ~A).sum() * vml),
                         "dice_descriptive_only": r(2 * inter / (A.sum() + B.sum()), 3)})
    return rows


# ---- Priority 2: iliac vessel extent ----------------------------------------------------------
def iliac_measures(case, img, ms):
    rows, vml = [], vox_ml(img)
    # landmarks: TS-v3 reference masks when present (WS3), else TS output (other cases)
    lm_src = "REF" if "REF" in ms and ms["REF"].ok else "TS"
    lm = ms[lm_src]
    sac_inf, sac_sup = z_extent(lm.mask("sacrum"), img)
    fem_tops = [z_extent(lm.mask(f), img)[1] for f in ("femur_left", "femur_right")]
    fem_top = max([f for f in fem_tops if f is not None], default=None)
    for mn, M in ms.items():
        ao = M.mask("aorta")
        ao_inf = z_extent(ao, img)[0]
        for side in ("left", "right"):
            for vess in ("iliac_artery", "iliac_vena"):
                lab = "%s_%s" % (vess, side)
                m = M.mask(lab)
                if m is None:
                    continue
                inf, sup = z_extent(m, img)
                ncomp = int(ndi.label(m)[1]) if m.any() else 0
                rows.append({"case": case, "model": mn, "label_canonical": lab,
                             "native_note": {"IMPACT": "common_iliac_*", "VIBE": "iliac_*", "MRS": "*_iliac_*", "TS": "iliac_*", "REF": "TS-v3 reference iliac_*"}[mn],
                             "ml": r(m.sum() * vml, 2), "n_components": ncomp,
                             "superior_z_mm": r(sup), "inferior_z_mm": r(inf), "si_extent_mm": r(None if inf is None else sup - inf),
                             "landmark_source": lm_src, "sacrum_superior_z_mm": r(sac_sup), "femoral_head_top_z_mm": r(fem_top),
                             "aorta_inferior_z_mm_same_model": r(ao_inf),
                             "inferior_end_minus_sacrum_top_mm": r(None if inf is None or sac_sup is None else inf - sac_sup),
                             "inferior_end_minus_femoral_head_top_mm": r(None if inf is None or fem_top is None else inf - fem_top),
                             "touches_FOV_edge": touches_si_boundary(m)})
    # fraction of TS / MRS / REF iliac volume lying inferior to the IMPACT inferior end (same side)
    extra = []
    if "IMPACT" in ms and ms["IMPACT"].ok:
        for side in ("left", "right"):
            for vess in ("iliac_artery", "iliac_vena"):
                lab = "%s_%s" % (vess, side)
                imp_inf = z_extent(ms["IMPACT"].mask(lab), img)[0]
                if imp_inf is None:
                    continue
                kz = zcoords(img) < imp_inf
                for mn in ("TS", "MRS", "REF", "VIBE"):
                    if mn in ms and ms[mn].has(lab):
                        m = ms[mn].mask(lab)
                        if m is not None and m.any():
                            extra.append({"case": case, "model": mn, "label_canonical": lab, "impact_inferior_z_mm": r(imp_inf),
                                          "ml_total": r(m.sum() * vml, 2), "ml_inferior_to_impact_end": r(m[kz].sum() * vml, 2),
                                          "fraction_inferior_to_impact_end": r(m[kz].sum() / m.sum(), 3)})
    return rows, extra


# ---- Priority 3: vertebrae body vs posterior elements ----------------------------------------
def vertebra_measures(case, img, ms):
    rows, vml = [], vox_ml(img)
    yc = ycoords(img)
    canal_src = None
    for cand, lab in (("IMPACT", "spinal_canal"), ("VIBE", "spinal_channel")):
        if cand in ms and ms[cand].ok and ms[cand].mask(lab) is not None and ms[cand].mask(lab).any():
            canal_src = (cand, lab); break
    if canal_src is None:
        return rows
    C = ms[canal_src[0]].mask(canal_src[1])
    cands = [("TS", "vertebrae"), ("MRS", "vertebrae"), ("IMPACT", "vertebrae"), ("REF", "vertebrae"),
             ("VIBE", "vertebra_body"), ("VIBE", "vertebra_posterior_elements"), ("VIBE", "vertebrae")]
    for mn, lab in cands:
        if mn not in ms:
            continue
        V = ms[mn].mask(lab)
        if V is None or not V.any():
            continue
        post = tot = 0
        ks = np.where(C.any(axis=(1, 2)) & V.any(axis=(1, 2)))[0]
        for k in ks:
            jj = np.where(C[k].any(axis=1))[0]
            canal_cy = (C[k].sum(axis=1) * yc).sum() / C[k].sum()       # canal AP centroid (P+ = posterior)
            vj = np.where(V[k])[0]
            post += int((yc[vj] > canal_cy).sum()); tot += vj.size
        rows.append({"case": case, "model": mn, "label": lab, "canal_reference": "%s:%s" % canal_src,
                     "ml_total": r(V.sum() * vml), "n_slices_scored": int(len(ks)), "ml_scored": r(tot * vml),
                     "fraction_posterior_to_canal_centroid": r(post / tot if tot else None, 3),
                     "touches_FOV_edge": touches_si_boundary(V)})
    return rows


# ---- Priority 4: spinal cord vs canal contents -----------------------------------------------
def cord_measures(case, img, ms):
    rows, vml = [], vox_ml(img)
    px_mm2 = img.GetSpacing()[0] * img.GetSpacing()[1]
    cands = [("TS", "spinal_cord"), ("REF", "spinal_cord"), ("VIBE", "spinal_cord"), ("VIBE", "spinal_channel"),
             ("VIBE", "cord_plus_channel"), ("IMPACT", "spinal_canal")]
    masks = {(m, l): ms[m].mask(l) for m, l in cands if m in ms and ms[m].has(l)}
    masks = {k: v for k, v in masks.items() if v is not None and v.any()}
    if not masks:
        return rows, []
    # common SI range of all available canal/cord masks
    common = np.logical_and.reduce([v.any(axis=(1, 2)) for v in masks.values()])
    # landmarks
    l1 = z_extent(ms["IMPACT"].mask("vertebrae_l1"), img) if "IMPACT" in ms and ms["IMPACT"].ok else (None, None)
    sac = z_extent((ms["REF"] if "REF" in ms and ms["REF"].ok else ms["TS"]).mask("sacrum"), img)
    z = zcoords(img)
    for (mn, lab), m in masks.items():
        area = m.sum(axis=(1, 2)) * px_mm2
        inf, sup = z_extent(m, img)
        rows.append({"case": case, "model": mn, "label": lab, "ml": r(m.sum() * vml, 2),
                     "median_axial_area_mm2_common_range": r(np.median(area[common]) if common.any() else None),
                     "n_common_slices": int(common.sum()), "inferior_z_mm": r(inf), "superior_z_mm": r(sup),
                     "inferior_end_minus_L1_centre_mm": r(None if l1[0] is None or inf is None else inf - (l1[0] + l1[1]) / 2),
                     "inferior_end_minus_sacrum_top_mm": r(None if sac[1] is None or inf is None else inf - sac[1]),
                     "touches_FOV_edge": touches_si_boundary(m)})
    cont = []
    keys = list(masks)
    for a in keys:
        for b in keys:
            if a == b or a[0] == b[0] and "plus" in (a[1] + b[1]):
                continue
            A, B = masks[a], masks[b]
            cont.append({"case": case, "mask_a": "%s:%s" % a, "mask_b": "%s:%s" % b,
                         "fraction_of_a_inside_b": r((A & B).sum() / A.sum(), 3)})
    return rows, cont


# ---- Priority 5: heart and left atrial appendage --------------------------------------------
def heart_measures(case, img, ms):
    rows, vml = [], vox_ml(img)
    if "VIBE" not in ms or not ms["VIBE"].ok:
        return rows
    laa = ms["VIBE"].mask("atrial_appendage_left")
    vh = ms["VIBE"].mask("heart")
    if laa is None or not laa.any():
        rows.append({"case": case, "measure": "VIBE atrial_appendage_left", "value": 0, "note": "empty prediction (not evidence of absence)"})
        return rows
    shell = ndi.binary_dilation(laa) & ~laa
    rows.append({"case": case, "measure": "VIBE atrial_appendage_left ml", "value": r(laa.sum() * vml, 2), "note": touches_si_boundary(laa)})
    rows.append({"case": case, "measure": "VIBE heart ml", "value": r(vh.sum() * vml, 1), "note": touches_si_boundary(vh)})
    rows.append({"case": case, "measure": "LAA voxels overlapping VIBE heart (multilabel, expected 0)", "value": int((laa & vh).sum()), "note": ""})
    rows.append({"case": case, "measure": "fraction of LAA boundary shell labelled VIBE heart", "value": r((shell & vh).sum() / shell.sum(), 3), "note": "1-voxel 6-connected shell"})
    rows.append({"case": case, "measure": "LAA connected components", "value": int(ndi.label(laa)[1]), "note": ""})
    for mn, lab in (("TS", "heart"), ("MRS", "heart"), ("IMPACT", "heart"), ("IMPACT", "heart_atrium_left")):
        if mn in ms and ms[mn].has(lab):
            h = ms[mn].mask(lab)
            if h is not None and h.any():
                rows.append({"case": case, "measure": "fraction of VIBE LAA inside %s %s" % (mn, lab),
                             "value": r((laa & h).sum() / laa.sum(), 3), "note": touches_si_boundary(h)})
                # does the other model's heart extend into the LAA region relative to VIBE heart alone?
                rows.append({"case": case, "measure": "%s %s ml outside VIBE heart+LAA" % (mn, lab),
                             "value": r((h & ~(vh | laa)).sum() * vml, 1), "note": ""})
    return rows


def write_csv(name, rows):
    keys = []
    for x in rows:
        for k in x:
            if k not in keys: keys.append(k)
    with open(os.path.join(OUT, name), "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, keys); w.writeheader(); w.writerows(rows)


def main():
    cases = ["C01", "s0996", "s1091", "s1119", "s1153", "amos_0549", "amos_0575"]
    L, P, I, IX, V, CO, CC, H = [], [], [], [], [], [], [], []
    for c in cases:
        print("case", c, flush=True)
        img, ms, obl = load_case(c)
        L += liver_measures(c, img, ms)
        P += pairwise_overlap(c, img, ms, "liver") + pairwise_overlap(c, img, ms, "heart")
        a, b = iliac_measures(c, img, ms); I += a; IX += b
        V += vertebra_measures(c, img, ms)
        a, b = cord_measures(c, img, ms); CO += a; CC += b
        H += heart_measures(c, img, ms)
    write_csv("geometry_log.csv", GEOLOG)
    write_csv("liver_vessel_inclusion.csv", L)
    write_csv("pairwise_overlap_descriptive.csv", P)
    write_csv("iliac_extent.csv", I)
    write_csv("iliac_inferior_to_impact_end.csv", IX)
    write_csv("vertebra_posterior_fraction.csv", V)
    write_csv("cord_canal_extent_area.csv", CO)
    write_csv("cord_canal_containment.csv", CC)
    write_csv("heart_laa.csv", H)
    write_json(os.path.join(OUT, "measurements_summary.json"), {
        "cases": cases, "geometry_entries": len(GEOLOG),
        "geometry_mismatch": [g for g in GEOLOG if g["status"] == "GEOMETRY_MISMATCH"],
        "missing": [g for g in GEOLOG if g["status"] == "MISSING"],
        "note": "Descriptive output-behaviour measurements on existing predictions; not accuracy; empty predictions are not evidence of anatomical absence."})


if __name__ == "__main__":
    main()
