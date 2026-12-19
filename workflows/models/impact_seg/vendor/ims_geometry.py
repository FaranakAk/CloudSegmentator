"""IMPACT-Seg batch: generalized geometry validation and KonfAI grid reconstruction (numpy + SimpleITK; pydicom for
DICOM; nibabel optional for NIfTI sform/qform). Platform-neutral. No case-specific constants.

Generalizes quality_control/C01/bamf_vs_totalseg_agreement/phase2_geometry/canonical_mapping.py (C01-specific; not
modified): the DICOM series is selected by SeriesInstanceUID (never by folder content alone), slices are ordered by the
projection of ImagePositionPatient on n = IOP[0:3] x IOP[3:6] (never InstanceNumber), every voxel centre is compared
with the per-slice IPP/IOP/PixelSpacing centre, and the target shape comes from the series itself.

Conventions: SimpleITK arrays are (z, y, x) and SimpleITK physical space is LPS. NIfTI affines (nibabel) are RAS and
converted with diag(-1,-1,1,1). Tolerances: 1e-3 mm, 1e-3 voxel (as in the validated C01 module).
"""
from __future__ import annotations

import itertools
from pathlib import Path

import numpy as np
import SimpleITK as sitk

RAS_TO_LPS = np.diag([-1.0, -1.0, 1.0, 1.0])
MM_TOL, IDX_TOL, ORTH_TOL = 1e-3, 1e-3, 1e-6
# P0 continuation (approved 2026-12-04): validator refinement, not an image correction or a WS3 harmonization policy.
# A NIfTI affine is accepted as orthonormal when, over the full image extent, no voxel centre moves more than this
# between the affine and its nearest orthonormal frame (polar decomposition, column norms kept, volume centre fixed).
SHEAR_DISPLACEMENT_MM_TOL = 0.01


class GeometryError(ValueError):
    pass


# ------------------------------------------------------------------ DICOM series
def dicom_series_geometry(series_dir, series_instance_uid: str | None = None) -> dict:
    import pydicom
    from pydicom.errors import InvalidDicomError
    by_series, skipped = {}, []
    for p in sorted(Path(series_dir).rglob("*")):
        if not p.is_file():
            continue
        try:
            ds = pydicom.dcmread(p, stop_before_pixels=True)
        except (InvalidDicomError, OSError):
            skipped.append(p.name)
            continue
        if "ImagePositionPatient" not in ds:
            skipped.append(p.name)
            continue
        if int(getattr(ds, "NumberOfFrames", 1) or 1) > 1:
            raise GeometryError(f"{p.name}: multi-frame DICOM is not supported by this validator")
        by_series.setdefault(str(ds.SeriesInstanceUID), []).append({
            "file": p.name, "sop": str(ds.SOPInstanceUID), "inst": int(getattr(ds, "InstanceNumber", -1)),
            "ipp": np.array([float(x) for x in ds.ImagePositionPatient]),
            "iop": np.array([float(x) for x in ds.ImageOrientationPatient]),
            "ps": np.array([float(x) for x in ds.PixelSpacing]), "rows": int(ds.Rows), "cols": int(ds.Columns),
            "study": str(ds.StudyInstanceUID), "patient": str(getattr(ds, "PatientID", ""))})
    if series_instance_uid:
        if series_instance_uid not in by_series:
            raise GeometryError(f"SeriesInstanceUID {series_instance_uid} not found (found {sorted(by_series)})")
        uid = series_instance_uid
    else:
        if len(by_series) != 1:
            raise GeometryError(f"expected one series, found {len(by_series)}; give series_instance_uid")
        uid = next(iter(by_series))
    rows = by_series[uid]
    iop, ps = rows[0]["iop"], rows[0]["ps"]
    for r in rows:
        if np.max(np.abs(r["iop"] - iop)) > ORTH_TOL or np.max(np.abs(r["ps"] - ps)) > 1e-6 \
                or (r["rows"], r["cols"]) != (rows[0]["rows"], rows[0]["cols"]):
            raise GeometryError("IOP, PixelSpacing or matrix size not uniform within the series")
    if len({r["sop"] for r in rows}) != len(rows):
        raise GeometryError("duplicate SOPInstanceUID in series")
    rdir, cdir = iop[:3], iop[3:]
    n = np.cross(rdir, cdir)
    for r in rows:
        r["proj"] = float(n @ r["ipp"])
    rows.sort(key=lambda r: r["proj"])
    d = np.diff([r["proj"] for r in rows])
    if len(rows) > 1 and (np.min(d) <= 0):
        raise GeometryError("coincident slice positions")
    s = float(np.mean(d)) if len(rows) > 1 else 1.0
    # in-plane offsets of IPP relative to the stack axis (a sheared stack is not a regular grid)
    lateral = [float(np.linalg.norm((r["ipp"] - rows[0]["ipp"]) - (r["proj"] - rows[0]["proj"]) * n)) for r in rows]
    M = np.eye(4)
    M[:3, 0], M[:3, 1], M[:3, 2], M[:3, 3] = rdir * ps[1], cdir * ps[0], n * s, rows[0]["ipp"]
    return {"series_instance_uid": uid, "study_instance_uids": sorted({r["study"] for r in rows}),
            "patient_ids": sorted({r["patient"] for r in rows}), "n_slices": len(rows),
            "sop_instance_uids_in_k_order": [r["sop"] for r in rows], "rows": rows, "rdir": rdir, "cdir": cdir, "n": n,
            "s": s, "ps": ps, "M_LPS": M, "shape_col_row_k": (rows[0]["cols"], rows[0]["rows"], len(rows)),
            "slice_spacing_range": [float(np.min(d)), float(np.max(d))] if len(rows) > 1 else None,
            "slice_spacing_max_dev_from_mean": float(np.max(np.abs(d - s))) if len(rows) > 1 else 0.0,
            "max_lateral_ipp_offset_mm": max(lateral), "skipped_files": skipped}


# ------------------------------------------------------------------ image readers and affines
def sitk_affine(img) -> np.ndarray:
    """Array index (z, y, x) -> LPS mm."""
    D = np.array(img.GetDirection()).reshape(3, 3)
    sp = np.array(img.GetSpacing())
    A = np.eye(4)
    A[:3, 0], A[:3, 1], A[:3, 2] = D[:, 2] * sp[2], D[:, 1] * sp[1], D[:, 0] * sp[0]
    A[:3, 3] = np.array(img.GetOrigin())
    return A


def nifti_affines(path) -> dict | None:
    """nibabel sform/qform as array index (i, j, k) -> LPS, or None if nibabel/NIfTI unavailable."""
    if not str(path).lower().endswith((".nii", ".nii.gz")):
        return None
    try:
        import nibabel as nib
    except ImportError:
        return None
    im = nib.load(str(path))
    sform, scode = im.header.get_sform(coded=True)
    qform, qcode = im.header.get_qform(coded=True)
    slope, inter = im.dataobj.slope, im.dataobj.inter
    return {"shape": tuple(im.shape), "sform_code": int(scode), "qform_code": int(qcode),
            "sform_lps": None if sform is None else RAS_TO_LPS @ np.asarray(sform, float),
            "qform_lps": None if qform is None else RAS_TO_LPS @ np.asarray(qform, float),
            "scl_slope": float(slope) if slope is not None else 1.0, "scl_inter": float(inter) if inter is not None else 0.0}


def orthonormalization_displacement_mm(A, shape) -> float:
    """Maximum voxel-centre displacement (mm) over the full image extent between affine A (4x4, any convention) and its
    nearest orthonormal frame: polar decomposition of the normalised columns (SVD), column norms kept as spacing, volume
    centre fixed. The difference is affine, so the maximum over the index box is attained at its 8 corners."""
    A = np.asarray(A, dtype=float)
    M = A[:3, :3]
    n = np.linalg.norm(M, axis=0)
    U, _, Vt = np.linalg.svd(M / n)
    B = np.eye(4)
    B[:3, :3] = (U @ Vt) * n
    c = (np.asarray(shape[:3], dtype=float) - 1) / 2.0
    B[:3, 3] = M @ c + A[:3, 3] - B[:3, :3] @ c
    hi = np.asarray(shape[:3], dtype=float) - 1
    cor = np.array([[i, j, k, 1.0] for i in (0, hi[0]) for j in (0, hi[1]) for k in (0, hi[2])]).T
    return float(np.linalg.norm(((A - B) @ cor)[:3], axis=0).max())


def obliquity_deg(direction_3x3) -> float:
    D = np.asarray(direction_3x3, float).reshape(3, 3)
    return float(np.degrees(np.arccos(np.clip(np.max(np.abs(D), axis=0), -1, 1))).max())


# ------------------------------------------------------------------ array <-> DICOM grid
def map_to_dicom(A, array_shape, geo) -> dict:
    T = np.linalg.inv(geo["M_LPS"]) @ A
    L, t = T[:3, :3], T[:3, 3]
    P = np.round(L)
    perm_ok = bool(set(np.unique(P)) <= {-1.0, 0.0, 1.0} and np.all(np.abs(P).sum(0) == 1) and np.all(np.abs(P).sum(1) == 1))
    shp = np.array(array_shape)
    corners = np.array(list(itertools.product(*[(0, n - 1) for n in shp])), float)
    cc = (L @ corners.T).T + t
    out = {"P": P.astype(int).tolist(), "t": t.tolist(), "signed_permutation": perm_ok,
           "linear_max_dev_from_P": float(np.max(np.abs(L - P))), "corner_index_max_dev": float(np.max(np.abs(cc - np.round(cc))))}
    if perm_ok:
        src = np.array(geo["shape_col_row_k"])
        mapped = np.abs(P) @ shp                     # array extents carried into (col,row,k)
        t_int = np.round(t).astype(int)
        signs = P.sum(axis=1)                        # sign per source axis
        offsets_ok = all((t_int[a] == 0) if signs[a] == 1 else (t_int[a] == src[a] - 1) for a in range(3))
        out.update(full_grid=bool(np.array_equal(mapped, src)), offsets_consistent=bool(offsets_ok), t_int=t_int.tolist())
    return out


def all_voxel_max_dev(A, mapping, geo) -> float:
    """Max distance (mm) between every array voxel centre and the per-slice DICOM voxel centre it maps to."""
    P, t = np.array(mapping["P"], float), np.array(mapping["t_int"], float)
    Pinv = np.linalg.inv(P)
    ncol, nrow, nk = geo["shape_col_row_k"]
    cc, rr = np.meshgrid(np.arange(ncol, dtype=float), np.arange(nrow, dtype=float), indexing="xy")
    cc, rr = cc.ravel(), rr.ravel()
    worst = 0.0
    for k in range(nk):
        src = np.column_stack([cc, rr, np.full_like(cc, k)])
        p_img = ((src - t) @ Pinv.T) @ A[:3, :3].T + A[:3, 3]
        p_dcm = geo["rows"][k]["ipp"] + np.outer(cc * geo["ps"][1], geo["rdir"]) + np.outer(rr * geo["ps"][0], geo["cdir"])
        worst = max(worst, float(np.max(np.linalg.norm(p_img - p_dcm, axis=1))))
    return worst


def grid_corner_distance(A1, shape1, A2, shape2) -> float | None:
    """Max distance between the 8 corresponding grid corners of two affine grids (None if shapes differ)."""
    if tuple(shape1) != tuple(shape2):
        return None
    corners = np.array([list(c) + [1.0] for c in itertools.product(*[(0, n - 1) for n in shape1])])
    return float(np.max(np.linalg.norm((corners @ A1.T)[:, :3] - (corners @ A2.T)[:, :3], axis=1)))


def check_against_dicom(name, A, shape, geo) -> dict:
    m = map_to_dicom(A, shape, geo)
    ok = m["signed_permutation"] and m.get("full_grid") and m.get("offsets_consistent") and m["corner_index_max_dev"] <= IDX_TOL
    m["all_voxels_max_mm"] = all_voxel_max_dev(A, m, geo) if ok else None
    m["pass"] = bool(ok and m["all_voxels_max_mm"] <= MM_TOL)
    m["reader"] = name
    return m


# ------------------------------------------------------------------ KonfAI canonical / model grids and coverage
def konfai_canonical_grid(native) -> sitk.Image:
    """Canonical (RAS) grid as konfai Canonical.write_stream_cache_attribute defines it (konfai 1.9.0): direction
    diag(-1,-1,1) in ITK LPS, native spacing and size carried along the nearest signed permutation, native volume
    centre fixed."""
    n_sp, n_or = np.array(native.GetSpacing()), np.array(native.GetOrigin())
    n_D, n_sz = np.array(native.GetDirection()).reshape(3, 3), np.array(native.GetSize())
    C = np.diag([-1.0, -1.0, 1.0])
    reor = np.linalg.inv(n_D) @ C
    perm = max(itertools.permutations(range(3)), key=lambda rows: sum(abs(reor[rows[c], c]) for c in range(3)))
    c_sp = np.array([n_sp[perm[c]] for c in range(3)])
    c_sz = np.array([n_sz[perm[c]] for c in range(3)])
    center = n_D @ ((n_sz - 1) * n_sp / 2) + n_or
    c_or = center - C @ ((c_sz - 1) * c_sp / 2)
    img = sitk.Image([int(x) for x in c_sz], sitk.sitkUInt8)
    img.SetSpacing([float(x) for x in c_sp])
    img.SetOrigin([float(x) for x in c_or])
    img.SetDirection([float(x) for x in C.flatten()])
    return img


def coverage_masks(native) -> dict:
    """Native voxels reached by the canonical grid (inverse Canonical writes 0 elsewhere) and canonical voxels outside
    the native volume (forward Canonical fill), both by world-space nearest-neighbour containment."""
    canon = konfai_canonical_grid(native)
    ones_c = sitk.Image(canon.GetSize(), sitk.sitkUInt8) + 1
    ones_c.CopyInformation(canon)
    cover = sitk.GetArrayFromImage(sitk.Resample(ones_c, native, sitk.Transform(), sitk.sitkNearestNeighbor, 0, sitk.sitkUInt8)) > 0
    ref = sitk.Image(native.GetSize(), sitk.sitkUInt8)
    ref.CopyInformation(native)
    ones_n = ref + 1
    filled = sitk.GetArrayFromImage(sitk.Resample(ones_n, canon, sitk.Transform(), sitk.sitkNearestNeighbor, 0, sitk.sitkUInt8)) == 0
    return {"canonical": canon, "native_covered": cover, "canonical_zero_filled": filled}


def model_grid_from_canonical(canon, model_spacing=(1.5, 1.5, 2.0), tol=1e-6) -> dict:
    sz = np.array(canon.GetSize())
    sp = np.array(canon.GetSpacing())
    msz = np.maximum(1, np.floor(sz * sp / np.array(model_spacing) + tol).astype(int))
    msp = sp * sz / msz
    return {"size_xyz": msz.tolist(), "spacing_xyz": msp.tolist(), "extent_mm": (sz * sp).tolist()}
