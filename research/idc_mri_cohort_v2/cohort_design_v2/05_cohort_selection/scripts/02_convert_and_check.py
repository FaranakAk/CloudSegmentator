"""DICOM to NIfTI without resampling, and the automated checks of the frozen protocol.
Run: .venvs/totalseg218-cu128/Scripts/python.exe -I -B 02_convert_and_check.py [manifest.csv]  (pydicom, SimpleITK, nibabel; no inference)"""
import sys, json, tomllib, itertools; from pathlib import Path; from collections import Counter, defaultdict
sys.path.insert(0, str(Path(__file__).resolve().parent))
from paths import *
import numpy as np, pydicom, SimpleITK as sitk, nibabel as nib
PR = tomllib.loads((DESIGN / "config/protocol.toml").read_text(encoding="utf-8")); G, H = PR["geometry"], PR["header"]; DES = tomllib.loads((DESIGN / "config/design.toml").read_text(encoding="utf-8"))
PLANES = ["sagittal", "coronal", "axial"]; LPS2RAS = np.diag([-1., -1., 1., 1.])
val = lambda d, k: "" if d.get(k) is None else "\\".join(map(str, v)) if isinstance(v := d.get(k), (list, pydicom.multival.MultiValue)) else str(v)

def process(m):
    uid = m["SeriesInstanceUID"]; R = dict(volume_code=m["volume_code"], SeriesInstanceUID=uid); fail, note = [], []
    D = [pydicom.dcmread(p) for p in sorted((RAW / uid).rglob("*.dcm"))]; n = len(D); test = lambda ok, name, detail="": ok or fail.append(f"{name}: {detail}" if detail else name)
    # identity and completeness
    test(n == int(m["instance_count"]), "number of files", f"{n} of {m['instance_count']}")
    test({d.SeriesInstanceUID for d in D} == {uid} and {d.StudyInstanceUID for d in D} == {m["StudyInstanceUID"]} and {str(d.PatientID) for d in D} == {m["PatientID"]}, "identity")
    test(len({d.SOPInstanceUID for d in D}) == n, "repeated instance identifiers"); test(all(int(d.get("NumberOfFrames") or 1) == 1 for d in D), "multi-frame file")
    for k in H["constant"]:
        v = {val(d, k) for d in D}
        if len(v) > 1: fail.append(f"not constant: {k} ({len(v)} values)")
    if any(f.startswith("not constant: Rows") or f.startswith("not constant: Columns") for f in fail): return R | dict(status="fail", failures="; ".join(fail)), None
    # geometry, tolerances of the protocol
    iop = np.array([[float(x) for x in d.ImageOrientationPatient] for d in D]); ipp = np.array([[float(x) for x in d.ImagePositionPatient] for d in D]); ps = [float(x) for x in D[0].PixelSpacing]; nr, nc = D[0].Rows, D[0].Columns
    r0, c0 = np.median(iop[:, :3], 0), np.median(iop[:, 3:], 0); err = max(abs(np.linalg.norm(r0) - 1), abs(np.linalg.norm(c0) - 1), abs(r0 @ c0)); U, _, Vt = np.linalg.svd(np.column_stack([r0, c0]), full_matrices=False); r, c = (U @ Vt).T; nrm = np.cross(r, c)
    ang = 0.
    for a in (iop[:, :3], iop[:, 3:], np.cross(iop[:, :3], iop[:, 3:])):
        a = a / np.linalg.norm(a, axis=1, keepdims=True); mid = a.mean(0) / np.linalg.norm(a.mean(0)); ang = max(ang, 2 * np.degrees(np.arcsin(np.linalg.norm(a - mid, axis=1).max() / 2)))
    pos = ipp @ nrm; o = np.argsort(pos, kind="stable"); D, ipp, iop, pos = [D[i] for i in o], ipp[o], iop[o], pos[o]; gap = np.diff(pos); s = float(gap.mean()); rng = float(gap.max() - gap.min())
    drift = max(np.ptp(ipp @ r), np.ptp(ipp @ c))
    test(gap.min() > 1e-3, "repeated slice position"); test(rng < G["max_spacing_range_fraction"] * s, "slice spacing not uniform", f"range {rng:.3f} of {s:.3f} mm"); test(drift < G["max_in_plane_drift_mm"], "in-plane drift", f"{drift:.3f} mm")
    test(ang <= G["max_orientation_difference_deg"], "orientation differs between slices", f"{ang:.4f} deg"); test(err <= G["max_direction_error"], "direction not orthonormal", f"{err:.2e}")
    ax = int(np.argmax(np.abs(nrm))); obl = float(np.degrees(np.arccos(min(1, abs(nrm[ax]))))); plane = PLANES[ax] if obl <= G["oblique_deg"] else "oblique"; test(plane == m["acquisition_plane"], "plane", f"{plane}, sampled as {m['acquisition_plane']}")
    test(n >= G["min_slices"] and min(nr, nc, n) > 1, "too few slices")
    # content
    it = {str(t).strip().upper() for d in D for t in (d.get("ImageType") or [])}; ex = it & set(H["excluded_image_type_tokens"]); test(not ex, "excluded image type", ", ".join(sorted(ex)))
    test({d.file_meta.TransferSyntaxUID for d in D} <= {"1.2.840.10008.1.2", "1.2.840.10008.1.2.1"}, "compressed transfer syntax")
    resc = {(float(d.get("RescaleSlope", 1) or 1), float(d.get("RescaleIntercept", 0) or 0)) for d in D}; A = np.stack([d.pixel_array for d in D]); per = len(resc) > 1
    if per: A = np.stack([a * np.float32(float(d.get("RescaleSlope", 1) or 1)) + np.float32(float(d.get("RescaleIntercept", 0) or 0)) for a, d in zip(A, D)]).astype(np.float32); note.append("rescale differs between slices, applied per slice")
    elif resc != {(1., 0.)}: note.append("common rescale recorded, not applied")
    test(np.isfinite(A).all() and A.max() > A.min(), "constant or non-finite values"); sl = [hashlib.sha256(np.ascontiguousarray(a).tobytes()).hexdigest() for a in A]; blank = sum(a.max() == a.min() for a in A)
    test(len(set(sl)) >= n - max(0, blank - 1), "identical slices"); blank and note.append(f"{blank} empty slices")
    inst = sorted(int(d.InstanceNumber) for d in D if d.get("InstanceNumber") is not None); step = Counter(np.diff(inst)).most_common(1)[0][0] if len(inst) > 1 else 0; miss = sum(x != step for x in np.diff(inst)); miss and note.append(f"{miss} irregular steps in instance numbers")
    # regular gaps: every second (third, ...) slice absent keeps the spacing uniform. Needs both signs: instance numbers rise in constant steps above 1, and spacing is at least 1.5 times the slice thickness
    thk = float(D[0].get("SliceThickness") or "nan"); test(not (step > 1 and not miss and s >= 1.5 * thk), "missing slice positions", f"instance numbers rise by {step}, {thk:g} mm slices every {s:g} mm")
    if step > 1 and s < 1.5 * thk: note.append(f"instance numbers rise by {step}")
    te = float(D[0].get("EchoTime") or "nan"); fam = m["sequence_family"]
    if m["weighting"] == "T1" and te > H["t1_max_echo_time_ms"] or (m["weighting"] == "T2" and te < H["t2_min_echo_time_ms"] and fam != "GRE"): note.append(f"echo time {te:g} ms unusual for {m['weighting']}")
    # write, read back with another library, compare every value and the position of every slice corner
    img = sitk.GetImageFromArray(A); img.SetSpacing((ps[1], ps[0], s)); start = nrm * pos[0] + r * (ipp @ r).mean() + c * (ipp @ c).mean(); img.SetOrigin([float(x) for x in start]); img.SetDirection([float(x) for x in np.column_stack([r, c, nrm]).ravel()])
    out = NII / f"{m['volume_code']}.nii.gz"; NII.mkdir(parents=True, exist_ok=True); sitk.WriteImage(img, str(out), True)
    nb = nib.load(out); B = np.asanyarray(nb.dataobj); test(nb.shape == (nc, nr, n) and np.array_equal(B, A.transpose(2, 1, 0)), "NIfTI values differ from DICOM"); Af = LPS2RAS @ nb.affine; disp = 0.
    for k in range(n):
        for j, i in itertools.product((0, nr - 1), (0, nc - 1)): disp = max(disp, np.linalg.norm((Af @ [i, j, k, 1])[:3] - (ipp[k] + iop[k, :3] * i * ps[1] + iop[k, 3:] * j * ps[0])))
    test(disp <= G["max_voxel_displacement_mm"], "voxel displacement", f"{disp:.3f} mm"); disp > G["note_voxel_displacement_mm"] and note.append(f"geometry approximated, largest displacement {disp:.3f} mm")
    # independent conversion with the SimpleITK series reader
    rd = sitk.ImageSeriesReader(); rd.SetFileNames(sitk.ImageSeriesReader.GetGDCMSeriesFileNames(str(next((RAW / uid).rglob("*.dcm")).parent), uid)); I = rd.Execute(); ca = [np.array(X.TransformIndexToPhysicalPoint(q)) for X in (I, img) for q in itertools.product((0, nc - 1), (0, nr - 1), (0, n - 1))]; d8 = max(min(np.linalg.norm(p - q) for q in ca[8:]) for p in ca[:8])
    C = sitk.GetArrayFromImage(I).astype(np.float64); C = C if np.dot(np.array(I.GetDirection()).reshape(3, 3)[:, 2], nrm) > 0 and np.linalg.norm(np.array(I.GetOrigin()) - start) < np.linalg.norm(np.array(I.GetOrigin()) - (start + nrm * s * (n - 1))) else C[::-1]
    S, In = next(iter(resc)); ref = A.astype(np.float64) if per else A * S + In; same = C.shape == A.shape and np.allclose(C, ref, rtol=1e-4, atol=1e-2 + 1e-4 * abs(S) * float(np.abs(A).max()))
    if not (same and d8 < 0.5): note.append(f"second converter differs: values {'same' if same else 'differ'}, corner {d8:.3f} mm")
    if disp > 1e-3 and (ang > 1e-9): note.append("orientation rounding absorbed by one grid")
    cor = np.array([(Af @ [i, j, k, 1])[:3] for i in (0, nc - 1) for j in (0, nr - 1) for k in (0, n - 1)])
    tags = {k: "; ".join(sorted({val(d, k) for d in D})[:4]) for k in ("ImageType", "ScanningSequence", "SequenceVariant", "ScanOptions", "SequenceName", "MRAcquisitionType", "EchoTime", "RepetitionTime", "FlipAngle", "InversionTime", "ContrastBolusAgent", "MagneticFieldStrength", "Manufacturer", "FrameOfReferenceUID", "PatientPosition", "SliceThickness", "BurnedInAnnotation")}
    R |= dict(status="fail" if fail else "pass", failures="; ".join(fail), notes="; ".join(dict.fromkeys(note)), plane=plane, obliquity_deg=round(obl, 2), columns=nc, rows=nr, slices=n, spacing_col_mm=ps[1], spacing_row_mm=ps[0], slice_spacing_mm=round(s, 5), slice_spacing_range_mm=round(rng, 5), in_plane_drift_mm=round(float(drift), 5), orientation_difference_deg=round(float(ang), 6), direction_error=float(f"{err:.2e}"), max_voxel_displacement_mm=round(float(disp), 5),
        extent_LR_mm=round(float(np.ptp(cor[:, 0])), 1), extent_AP_mm=round(float(np.ptp(cor[:, 1])), 1), extent_SI_mm=round(float(np.ptp(cor[:, 2])), 1), z_min_mm=round(float(cor[:, 2].min()), 3), z_max_mm=round(float(cor[:, 2].max()), 3), orientation="".join(nib.aff2axcodes(nb.affine)), dtype=str(A.dtype), value_min=float(A.min()), value_max=float(A.max()), rescale="; ".join(f"{a:g}/{b:g}" for a, b in sorted(resc)[:3]) + (f" ({len(resc)} values)" if len(resc) > 3 else ""), second_converter_same_values=same, second_converter_corner_mm=round(float(d8), 4),
        pixel_sha256=hashlib.sha256(np.ascontiguousarray(np.stack([d.pixel_array for d in D])).tobytes()).hexdigest(), nifti_file=out.relative_to(PROJECT).as_posix(), nifti_bytes=out.stat().st_size, nifti_sha256=sha256(out), **tags)
    return R, [dict(volume_code=m["volume_code"], k=k, SOPInstanceUID=d.SOPInstanceUID, instance_number=val(d, "InstanceNumber"), position_mm=round(float(p), 4)) for k, (d, p) in enumerate(zip(D, pos))]

man = read(Path(sys.argv[1]) if len(sys.argv) > 1 else SEL / "initial_selection_manifest.csv"); tag = Path(sys.argv[1]).stem if len(sys.argv) > 1 else "initial"; res, sl = [], []
for m in man:
    a, b = process(m); res.append(a); sl += b or []; print(a["volume_code"], a["status"], a.get("failures"), "|", a.get("notes"), flush=True)
write(QC / f"technical_qc_volumes_{tag}.csv", res); write(QC / f"slice_order_{tag}.csv", sl); by = {r["volume_code"]: r for r in res}
h = defaultdict(list); [h[r["pixel_sha256"]].append(r["volume_code"]) for r in res if r.get("pixel_sha256")]; dup = [v for v in h.values() if len(v) > 1]; print("identical volumes:", dup)
pairs = []
for pc in sorted({m["pair_code"] for m in man if m["pair_code"]}):
    a, b = [m for m in man if m["pair_code"] == pc]; x, y = by[a["volume_code"]], by[b["volume_code"]]; ov = min(x["z_max_mm"], y["z_max_mm"]) - max(x["z_min_mm"], y["z_min_mm"]); sh = ov / min(x["z_max_mm"] - x["z_min_mm"], y["z_max_mm"] - y["z_min_mm"])
    f = []; a["StudyInstanceUID"] == b["StudyInstanceUID"] or f.append("different study"); sh >= PR["selection"]["min_shared_extent"] or f.append(f"shared extent {sh:.2f}"); {a["weighting"], b["weighting"]} == {"T1", "T2"} or f.append("weighting")
    pairs.append(dict(pair_code=pc, T1=a["volume_code"], T2=b["volume_code"], shared_extent=round(sh, 4), shared_mm=round(ov, 1), same_frame_of_reference=x["FrameOfReferenceUID"] == y["FrameOfReferenceUID"], slice_spacing_T1_mm=x["slice_spacing_mm"], slice_spacing_T2_mm=y["slice_spacing_mm"], status="fail" if f else "pass", failures="; ".join(f)))
write(QC / f"technical_qc_pairs_{tag}.csv", pairs); json.dump(dict(pydicom=pydicom.__version__, SimpleITK=sitk.Version_VersionString(), nibabel=nib.__version__, numpy=np.__version__, python=sys.version.split()[0], identical_volumes=dup, protocol_sha256=sha256(DESIGN / "config/protocol.toml")), open(QC / f"conversion_record_{tag}.json", "w"), indent=1)
print(Counter(r["status"] for r in res), "pairs", Counter(p["status"] for p in pairs), [p for p in pairs if p["status"] != "pass" or not p["same_frame_of_reference"]])
