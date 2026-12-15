"""Confirms edge letters and slice order with a synthetic volume whose bright blocks have known patient positions, in several storage orientations."""
import sys, tempfile, itertools; from pathlib import Path
src = (Path(__file__).parent / "05_montages.py").read_text(encoding="utf-8").split('\nif __name__')[0]; exec(compile(src, str(Path(__file__).parent / "05_montages.py"), "exec"))
import SimpleITK as sitk
n = 0
with tempfile.TemporaryDirectory() as t:
    NII = Path(t)
    for code, (axis, sign) in itertools.product(("LPS", "LIP", "PIR", "RAS", "ASL"), itertools.product(range(3), (1, -1))):
        # world axes of SimpleITK: +x left, +y posterior, +z superior. One half of the body along one axis is bright
        a = np.full((30, 40, 50), 10, np.int16); g = np.indices(a.shape)[::-1]; a[(g[axis] - (a.shape[::-1][axis] - 1) / 2) * sign > 0] = 200; a[0, 0, 0] = 0; i = sitk.GetImageFromArray(a); i.SetSpacing((2, 2, 3)); i = sitk.DICOMOrient(i, code); sitk.WriteImage(i, str(NII / "x.nii.gz"))
        side = {(0, 1): "L", (0, -1): "R", (1, 1): "P", (1, -1): "A", (2, 1): "S", (2, -1): "I"}[axis, sign]; v, z, af = load("x")
        for view, E in EDGE.items():
            N = v.shape[VIEW[view][0]]; p = plane_img(v, view, N // 2).astype(float); H, W = p.shape; halves = dict(zip(E, (p[:, :W // 2 - 1].mean(), p[:, W // 2 + 1:].mean(), p[:H // 2 - 1].mean(), p[H // 2 + 1:].mean())))
            if side in halves: assert max(halves, key=halves.get) == side, (code, side, view, halves); n += 1
            else: first, last = plane_img(v, view, 2).mean(), plane_img(v, view, N - 3).mean(); assert (first > last) == (side in "LPI"), (code, side, view); n += 1
print(n, "orientation checks passed")
