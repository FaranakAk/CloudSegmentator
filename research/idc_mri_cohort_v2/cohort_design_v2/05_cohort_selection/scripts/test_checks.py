"""Damages copies of one selected series in a temporary folder and confirms that the matching check fails. Nothing in data/ is changed."""
import sys, shutil, tempfile; from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent)); src = (Path(__file__).parent / "02_convert_and_check.py").read_text(encoding="utf-8").split("\nman = read(")[0]; exec(compile(src, str(Path(__file__).parent / "02_convert_and_check.py"), "exec"))
import pydicom
m0 = next(r for r in read(SEL / "initial_selection_manifest.csv") if r["volume_code"] == "MR054"); uid = m0["SeriesInstanceUID"]; real = RAW
def case(name, expect, edit=lambda D: D, man={}):
    global RAW, NII, PROJECT
    with tempfile.TemporaryDirectory() as t:
        PROJECT = Path(t); RAW, NII = PROJECT / "raw", PROJECT / "nii"; (RAW / uid).mkdir(parents=True); D = [pydicom.dcmread(p) for p in (real / uid).rglob("*.dcm")]; D.sort(key=lambda d: float(d.ImagePositionPatient[2]))
        for i, d in enumerate(edit(D)): d.save_as(RAW / uid / f"{i:03d}.dcm")
        r, _ = process(m0 | man); ok = (r["status"] == "pass") if expect is None else expect in r["failures"]; print("ok  " if ok else "BAD ", name, "->", r["status"], r["failures"][:110]); return ok
def at(i, **k):
    def f(D):
        for a, b in k.items(): setattr(D[i], a, b)
        return D
    return f
def shift(i, ax, mm):
    def f(D): p = [float(x) for x in D[i].ImagePositionPatient]; p[ax] += mm; D[i].ImagePositionPatient = p; return D
    return f
def rot(D): D[3].ImageOrientationPatient = [np.cos(2e-3), np.sin(2e-3), 0, -np.sin(2e-3), np.cos(2e-3), 0]; return D
def dup(D): D[4].PixelData = D[5].PixelData; return D
R = [case("unchanged", None), case("missing inner slice", "slice spacing not uniform", lambda D: D[:6] + D[7:], {"instance_count": str(int(m0["instance_count"]) - 1)}), case("missing file", "number of files", lambda D: D[:-1]), case("shifted slice", "slice spacing not uniform", shift(5, 2, .5)),
     case("sideways slice", "in-plane drift", shift(5, 0, .4)), case("rotated slice", "orientation differs", rot), case("repeated position", "repeated slice position", lambda D: shift(5, 2, float(D[6].ImagePositionPatient[2]) - float(D[5].ImagePositionPatient[2]))(D)), case("second echo time", "EchoTime", at(5, EchoTime=12)),
     case("subtraction", "excluded image type", lambda D: [setattr(d, "ImageType", ["DERIVED", "PRIMARY", "M", "SUB"]) or d for d in D]), case("wrong patient", "identity", at(2, PatientID="X")), case("wrong plane", "plane", man={"acquisition_plane": "coronal"}), case("identical slices", "identical slices", dup),
     case("every second slice", "missing slice positions", lambda D: D[::2], {"instance_count": str(len(range(0, int(m0["instance_count"]), 2)))})]
print(sum(R), "of", len(R), "as expected"); assert all(R)
