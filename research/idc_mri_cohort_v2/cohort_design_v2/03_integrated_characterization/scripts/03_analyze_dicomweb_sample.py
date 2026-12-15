"""Explain geometry failures (mode A) and check the name rules against ImageType/ScanOptions (mode B)."""
import sys, json; from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np
from _common import *
D = STEP / "dicomweb"; x = pd.read_parquet(D / "instance_metadata.parquet"); L = pd.read_csv(D / "request_log.csv")
o = pd.read_parquet(OUT).set_index("SeriesInstanceUID")
T = dict(it="00080008", so="00180022", te="00180081", b="00189087", ipp="00200032", iop="00200037", ps="00280030", acq="00200012", ino="00200013", tpi="00200100", at="00080032", ct="00080033", trig="00181060", echo="00180086", stack="00209056", sn="00180024", sbs="00180088", dd="00082111", rows="00280010", cols="00280011")
def g(m, k): v = m.get(T[k]); return None if v is None else tuple(v) if len(v) > 1 else v[0]
def rel(pos):
    """max relative deviation from even spacing; None if <3 positions or duplicates"""
    s = np.sort(np.asarray(pos)); d = np.diff(s); e = (s[-1] - s[0]) / max(len(s) - 1, 1)
    return None if len(s) < 2 or e <= 0 or (d < 0.02 * e).any() else float(np.abs(d - e).max() / e)
out = []
for (st, u), q in x[x.stratum.isin(L[L["mode"].eq("A")].stratum.unique())].groupby(["stratum", "SeriesInstanceUID"], sort=False):
    m = [json.loads(s) for s in q.meta]; n = len(m); full = n == o.instance_count[u]
    f = pd.DataFrame([{k: g(i, k) for k in T} for i in m]); f = f[f.iop.map(lambda v: isinstance(v, tuple) and len(v) == 6) & f.ipp.map(lambda v: isinstance(v, tuple))]
    if f.empty: out.append(dict(stratum=st, SeriesInstanceUID=u, n=n, full=full, explanation="no position or orientation stored")); continue
    I = np.array(f.iop.tolist(), float); N = np.cross(I[:, :3], I[:, 3:]); N /= np.linalg.norm(N, axis=1)[:, None]; P = np.array(f.ipp.tolist(), float)
    ang = np.degrees(np.arccos(np.clip(np.abs(N @ N[0]), -1, 1))).max(); f["ori"] = [tuple(np.round(v, 2)) for v in I]
    f["pos"] = P @ N[0]; k = f.pos.round(1); npos = k.nunique(); cnt = k.value_counts()
    f["grid"] = list(zip(f.rows, f.cols, f.ps)); f["it"] = f.it.map(str)
    inst = pd.to_numeric(f.ino, errors="coerce"); f["block"] = (inst.rank(method="first") - 1) // npos if inst.notna().all() else np.nan
    base = dict(stratum=st, SeriesInstanceUID=u, collection=o.collection_id[u], description=o.SeriesDescription[u], n=n, full=full, n_orientation_strings=f.iop.nunique(), max_angle_deg=round(ang, 4), n_positions=npos, frames_per_position_min=cnt.min(), frames_per_position_max=cnt.max(), n_grids=f.grid.nunique())
    sol = None; whole = rel(f.pos)
    def good(key, tol):
        gs = [z for _, z in f.groupby(key, dropna=False)]
        if not full: big = max(map(len, gs)); gs = [z for z in gs if len(z) == big] if sum(len(z) == big for z in gs) > 1 else gs  # response capped: judge complete groups
        for z in gs:
            if len(z) < 3: return False
            r = rel(z.pos)
            if r is None or r > tol: return False
        return True
    if ang < 0.5 and f.grid.nunique() == 1 and whole is not None and whole <= 0.01: sol = "one regular volume, orientation stored with tiny differences"
    elif ang < 0.5 and f.grid.nunique() == 1 and whole is not None and whole <= 0.05: sol = "one volume, spacing varies by 1-5 %"
    else:
        ks = ["te", "echo", "b", "tpi", "acq", "it", "sn", "grid", "stack", "at", "trig", "ori", "block"]
        cand = [[a] for a in ks] + [["ori", a] for a in ks if a != "ori"] + [["te", "it"], ["acq", "te"], ["acq", "it"], ["b", "it"], ["acq", "block"]]
        for tol in (0.01, 0.05, 99):
            for c in cand:
                if f.groupby(c, dropna=False).ngroups > 1 and good(c, tol): sol = f"splits into regular volumes by {'+'.join(c)}" + {0.01: "", 0.05: " (5 % tolerance)", 99: " but with uneven spacing or missing slices"}[tol]; base["n_volumes"] = f.groupby(c, dropna=False).ngroups; break
            if sol: break
    if sol is None and ang < 0.5 and f.grid.nunique() == 1 and cnt.max() == 1:
        s = np.sort(f.pos); d = np.diff(s); md = np.median(d); r = d / md
        sol = "gaps that are multiples of the spacing (missing slices)" if (np.abs(r - np.round(r)) < 0.06).all() else "one or few spacing jumps" if (np.abs(r - 1) > 0.05).sum() <= 3 else "uneven spacing"
        base["n_spacing_jumps"] = int((np.abs(r - 1) > 0.05).sum())
    elif sol is None: sol = "several orientations, not separable" if ang >= 0.5 else "repeated positions, no key found"
    base["max_spacing_deviation"] = whole; base["explanation"] = sol; out.append(base)
A = pd.DataFrame(out); A.to_csv(D / "failure_structure.csv", index=False)
A["group"] = A.explanation.str.replace(r" by .*", "", regex=True)
A.loc[A.explanation.str.contains("but with"), "group"] = "splits into volumes with uneven spacing or missing slices"
print(pd.crosstab(A.group, A.stratum).to_string()); print(A[A.explanation.str.contains("splits")].explanation.value_counts().to_string()); print("not complete:", (~A.full).sum())
B = []
for r in x[x.stratum.isin(L[L["mode"].eq("B")].stratum.unique())].itertuples():
    m = json.loads(r.meta); s = o.loc[r.SeriesInstanceUID]
    B.append(dict(stratum=r.stratum, SeriesInstanceUID=r.SeriesInstanceUID, collection=s.collection_id, description=s.SeriesDescription, object=s.image_object_class, weighting=s.weighting, source=s.weighting_source, family=s.sequence_family, dixon=s.dixon_component, fat=s.fat_suppression, fat_source=s.fat_suppression_source, contrast=s.contrast_state,
        ImageType="\\".join(map(str, m.get("00080008", []))), ScanOptions="\\".join(map(str, m.get("00180022", []))), TE=(m.get("00180081") or [None])[0], TR=(m.get("00180080") or [None])[0], TI=(m.get("00180082") or [None])[0], ScanningSequence="\\".join(m.get("00180020", [])), SequenceName=(m.get("00180024") or [None])[0], Protocol=(m.get("00181030") or [None])[0], Derivation=(m.get("00082111") or [None])[0]))
pd.DataFrame(B).to_csv(D / "single_instance_probe.csv", index=False); print(len(B))
