"""Loads every active volume with the image reader of one pinned model implementation. No weights are loaded and nothing is segmented. Network is blocked.
Run with the environment of the model: 04_model_input_check.py totalseg | mrseg | vibeseg | impactseg [manifest.csv]"""
import sys, socket; from pathlib import Path
def _no(*a, **k): raise RuntimeError("network blocked")
socket.socket.connect = _no; socket.create_connection = _no
sys.path.insert(0, str(Path(__file__).resolve().parent))
from paths import *
from importlib.metadata import version
import numpy as np
M = sys.argv[1]; out = []
if M == "totalseg":
    import nibabel as nib; from totalsegmentator.alignment import as_closest_canonical
    def f(p, r):
        i = nib.load(p); assert len(i.shape) == 3, "not 3D"; c = as_closest_canonical(i); a = np.asanyarray(c.dataobj); z = np.array(c.header.get_zooms()); assert nib.aff2axcodes(c.affine) == ("R", "A", "S")
        return dict(shape_after_load=c.shape, spacing=z.round(3).tolist(), model_grid_shape=np.round(np.array(c.shape) * z / 1.5).astype(int).tolist(), note="" if np.array_equal(a, a.astype(np.int32)) else "values change when cast to int32")
    pk = "totalsegmentator"
elif M == "mrseg":
    from mrsegmentator.simpleitk_reader_writer import SimpleITKIO
    def f(p, r): a, d = SimpleITKIO().read_image(str(p)); assert a.ndim == 4 and a.shape[0] == 1 and np.isfinite(a).all(); sp = np.array(d["spacing"]); return dict(shape_after_load=a.shape[1:][::-1], spacing=sp[::-1].round(3).tolist(), model_grid_shape=np.round(np.array(a.shape[1:]) * sp / 1.5).astype(int)[::-1].tolist(), note="")
    pk = "mrsegmentator"
elif M == "vibeseg":
    from TPTBox import to_nii
    def f(p, r): n = to_nii(str(p), False); s0 = n.shape; assert len(s0) == 3 and min(s0) > 1, "VIBESegmentator rejects volumes with one slice"; c = n.reorient(("R", "A", "S")); z = np.array(c.zoom); return dict(shape_after_load=c.shape, spacing=z.round(3).tolist(), model_grid_shape=np.round(np.array(c.shape) * z / [1.40625, 1.40625, 3]).astype(int).tolist(), note=f"maximum {float(n.max()):g} above 10,000: VIBESegmentator rescales it" if n.max() > 10000 else "")
    pk = "tptbox"
else:
    import SimpleITK as sitk; sys.path.insert(0, str(PROJECT / "impactseg/batch")); import ims_geometry as g
    def f(p, r):
        i = sitk.ReadImage(str(p)); assert i.GetDimension() == 3 and i.GetNumberOfComponentsPerPixel() == 1; D = np.array(i.GetDirection()).reshape(3, 3); assert np.abs(D @ D.T - np.eye(3)).max() < 1e-4, "direction"
        cm = g.coverage_masks(i); m = g.model_grid_from_canonical(cm["canonical"]); cov = float(cm["native_covered"].mean()); return dict(shape_after_load=cm["canonical"].GetSize(), spacing=np.round(cm["canonical"].GetSpacing(), 3).tolist(), model_grid_shape=m["size_xyz"], native_covered_by_model_grid=round(cov, 4), note=f"oblique volume: {100 * (1 - cov):.1f}% of voxels lie outside the axis-aligned model grid" if cov < .99 else "")
    pk = "impact_seg_konfai"
MAN = Path(sys.argv[2]) if len(sys.argv) > 2 else ACTIVE; TAG = f"_{MAN.stem}" if len(sys.argv) > 2 else ""  # optional manifest: only those volumes
for r in read(MAN):
    try: x = dict(status="pass") | f(NII / f"{r['volume_code']}.nii.gz", r)
    except Exception as e: x = dict(status="fail", note=f"{type(e).__name__}: {e}")
    out.append(dict(model=M, package_version=version(pk), volume_code=r["volume_code"]) | x)
write(QC / f"model_input_{M}{TAG}.csv", out); print(M, version(pk), sum(x["status"] == "pass" for x in out), "of", len(out)); [print("  ", x["volume_code"], x["note"]) for x in out if x["note"]]
