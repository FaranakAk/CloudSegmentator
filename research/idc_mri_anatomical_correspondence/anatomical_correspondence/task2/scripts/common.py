"""Shared loaders for the Task 2 focused investigation (read-only use of existing outputs).

All masks are read with SimpleITK and compared against the input image geometry
(size, spacing, origin, direction). No resampling is performed anywhere: if a
prediction grid does not match the image grid within tolerance, the case/model
is recorded as GEOMETRY_MISMATCH and excluded from measurements.
"""
import os, json
import numpy as np
import SimpleITK as sitk

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
AC = os.path.join(ROOT, "anatomical_correspondence")
T2 = os.path.join(AC, "task2")

TS_IDS = dict(enumerate("""spleen kidney_right kidney_left gallbladder liver stomach pancreas adrenal_gland_right
adrenal_gland_left lung_left lung_right esophagus small_bowel duodenum colon urinary_bladder prostate sacrum
vertebrae intervertebral_discs spinal_cord heart aorta inferior_vena_cava portal_vein_and_splenic_vein
iliac_artery_left iliac_artery_right iliac_vena_left iliac_vena_right humerus_left humerus_right scapula_left
scapula_right clavicula_left clavicula_right femur_left femur_right hip_left hip_right gluteus_maximus_left
gluteus_maximus_right gluteus_medius_left gluteus_medius_right gluteus_minimus_left gluteus_minimus_right
autochthon_left autochthon_right iliopsoas_left iliopsoas_right brain""".split(), start=1))
TS_BY_NAME = {v: k for k, v in TS_IDS.items()}

def ws3_paths(case):
    r = os.path.join(ROOT, "results")
    imp = os.path.join(r, "ws3_impactseg_21c630b7_fine3d", case, "runs", "ens5mean", "attempt01",
                       "output", "ImpactSeg-fine-3d", "Output", "P000", "Output.mha")
    return {
        "image": os.path.join(ROOT, "data", "raw", "annotated_idc_pilot", "ts_mri_v300_images", case, "mri.nii.gz"),
        "reference_dir": os.path.join(ROOT, "data", "raw", "annotated_idc_pilot", "ts_mri_v300_reference_masks", case, "segmentations"),
        "TS_dir": os.path.join(r, "ws3_totalseg_c59be95b_total_mr", case, "run01", "segmentations"),
        "MRS": os.path.join(r, "ws3_mrseg200_base_v12", case, "run01", "segmentation"),
        "IMPACT": imp,
    }

def c01_paths():
    c = os.path.join(ROOT, "results", "C01")
    return {
        "image": os.path.join(c, "mrseg_input_conversion", "run01"),
        "TS_dir": os.path.join(c, "totalseg_c59be95b_total_mr_1p5mm_run01", "segmentations"),
        "MRS": os.path.join(c, "mrseg200_w120base_5fold_run01", "segmentation"),
        "VIBE": os.path.join(c, "vibeseg_d72826e_id100_run01", "C01_TCGA-G3-A7M7_MR_AXT1VIBEFSPRE_vibeseg_id100.nii.gz"),
        "IMPACT": os.path.join(c, "impactseg_21c630b7_fine3d_ens5mean_run01", "output", "ImpactSeg-fine-3d", "Output", "P000", "Output.mha"),
    }

def first_file(p, suffixes=(".nii.gz", ".mha", ".nii")):
    if os.path.isfile(p):
        return p
    if os.path.isdir(p):
        fs = sorted(f for f in os.listdir(p) if f.endswith(suffixes))
        return os.path.join(p, fs[0]) if fs else None
    return None

def geom(img):
    return {"size": list(img.GetSize()), "spacing": [round(x, 6) for x in img.GetSpacing()],
            "origin": [round(x, 4) for x in img.GetOrigin()], "direction": [round(x, 6) for x in img.GetDirection()]}

def same_grid(a, b, tol_mm=1e-3, tol_dir=1e-4):
    if list(a.GetSize()) != list(b.GetSize()):
        return False, "size %s vs %s" % (a.GetSize(), b.GetSize())
    if max(abs(x - y) for x, y in zip(a.GetSpacing(), b.GetSpacing())) > tol_mm:
        return False, "spacing"
    if max(abs(x - y) for x, y in zip(a.GetOrigin(), b.GetOrigin())) > max(tol_mm, 1e-2):
        return False, "origin %s vs %s" % (a.GetOrigin(), b.GetOrigin())
    if max(abs(x - y) for x, y in zip(a.GetDirection(), b.GetDirection())) > tol_dir:
        return False, "direction"
    return True, "match"

def to_array(img):
    """numpy array indexed [z, y, x] (SimpleITK convention)."""
    return sitk.GetArrayFromImage(img)

def physical_si_axis(img):
    """Return (array_axis, sign) such that increasing index along array_axis moves
    superior (+S in LPS) when sign=+1. Uses the direction cosine matrix."""
    d = np.array(img.GetDirection()).reshape(3, 3)  # columns = index axes i,j,k in LPS
    # S component is row 2; index axis k(=array axis0), j(=1), i(=2)
    comps = {0: d[2, 2], 1: d[2, 1], 2: d[2, 0]}
    ax = max(comps, key=lambda a: abs(comps[a]))
    return ax, (1 if comps[ax] > 0 else -1), abs(comps[ax])

def write_json(path, obj):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(obj, f, indent=2)
