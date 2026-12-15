"""Joint feasibility of cells, same-study pairs and collection caps, from primary candidates only."""
import sys; from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from _common import *
from flow import assign
f = pd.read_parquet(FRAME); p = f[f.candidate_tier.eq("primary")].copy(); SRC, OTH = "ts_source_collection", "other_collection"

def cap_n(d, c): return int(d.drop_duplicates("person_group").groupby("collection_id").size().clip(upper=c).sum())
def row(d): 
    u = d.drop_duplicates("person_group"); a, b = u[u.provenance.eq(SRC)], u[u.provenance.eq(OTH)]; big = u.collection_id.value_counts()
    return dict(n_patients=len(u), n_collections=u.collection_id.nunique(), source=len(a), source_collections=a.collection_id.nunique(), other=len(b), other_collections=b.collection_id.nunique(),
                cap5_source=cap_n(a, 5), cap5_other=cap_n(b, 5), largest_collection=f"{big.index[0]} {big.iloc[0]}" if len(big) else "")
rows = [dict(region=r, weighting=w, plane=pl, n_series=len(g), **row(g)) for (r, w, pl), g in p.groupby(["region_stratum", "weighting", "acquisition_plane"])]
pd.DataFrame(rows).to_csv(TAB / "04_cell_joint_feasibility.csv", index=False)

# pairs: every T1 x T2 combination in one plane
def pairs(reg, plane, w1="T1", w2="T2", plane2=None):
    a = p[p.region_stratum.eq(reg) & p.acquisition_plane.eq(plane) & p.weighting.eq(w1)]; b = p[p.region_stratum.eq(reg) & p.acquisition_plane.eq(plane2 or plane) & p.weighting.eq(w2)]
    k = ["StudyInstanceUID", "person_group", "collection_id", "provenance"]; v = ["SeriesInstanceUID", "z_min_mm", "z_max_mm", "geometry_class", "StudyDate"]
    same = a[k + v].merge(b[k + v], on=k, suffixes=("_1", "_2")); pat = a[k[1:] + v].merge(b[k[1:] + v], on=k[1:], suffixes=("_1", "_2"))
    ov = np.minimum(same.z_max_mm_1, same.z_max_mm_2) - np.maximum(same.z_min_mm_1, same.z_min_mm_2)
    same["shared_extent"] = (ov / np.minimum(same.z_max_mm_1 - same.z_min_mm_1, same.z_max_mm_2 - same.z_min_mm_2)).clip(lower=0); same["geometry_known"] = same.shared_extent.notna()
    return same, pat
M = CFG["pairing"]["min_shared_extent"]; rows = []; keep = []
for reg, pl, w1, w2, pl2, name in [("abdomen", "axial", "T1", "T2", None, "axial T1 + axial T2"), ("pelvis", "axial", "T1", "T2", None, "axial T1 + axial T2"), ("abdomen", "coronal", "T1", "T2", None, "coronal T1 + coronal T2"),
                           ("pelvis", "sagittal", "T1", "T2", None, "sagittal T1 + sagittal T2"), ("abdomen", "axial", "T2", "T2", "coronal", "axial T2 + coronal T2"), ("pelvis", "axial", "T2", "T2", "sagittal", "axial T2 + sagittal T2")]:
    s, q = pairs(reg, pl, w1, w2, pl2); ok = s[s.shared_extent.ge(M)]
    for lab, d in [("same patient, any study", q), ("same patient, same date", q[q.StudyDate_1.eq(q.StudyDate_2)]), ("same study", s), (f"same study, shared extent >= {M:.0%}", ok)]:
        rows.append(dict(region=reg, pair=name, basis=lab, n_series_pairs=len(d), **row(d)))
    if w1 != w2: keep.append(s.assign(region=reg, plane=pl))
pd.DataFrame(rows).to_csv(TAB / "05_pairing_feasibility.csv", index=False)
P = pd.concat(keep); P.to_parquet(STEP / "tables/same_study_t1_t2_pairs.parquet", index=False)

# exact maxima for caps. One patient contributes to one region only
pm = p.drop_duplicates("person_group").set_index("person_group")[["collection_id", "provenance"]]
def elig(sel): return {k: (pm.collection_id[k], pm.provenance[k], set(v)) for k, v in sel.items()}
reg = elig(p.groupby("person_group").region_stratum.agg(set).to_dict())
ax = P[P.plane.eq("axial") & P.shared_extent.ge(M)]; pr = elig(ax.groupby("person_group").region.agg(set).to_dict()); rows = []
def n_bal(e, cap, quota):  # largest n per region for which the quota is met exactly
    n = 0
    while True:
        q = quota(n + 1)
        if len(assign(e, q, cap)) < sum(q.values()): return n
        n += 1
for cap in (2, 3, 4, 5, 6, 8, 10, 20, 999):
    for nm, e in [("any primary series", reg), ("same-study axial T1+T2 pair", pr)]:
        big = {("abdomen", None): 999, ("pelvis", None): 999}
        rows.append(dict(cap=cap if cap < 999 else "none", basis=nm, max_patients=len(assign(e, big, cap)),
            max_other=len(assign(e, {("abdomen", OTH): 999, ("pelvis", OTH): 999}, cap)), max_abdomen_other=len(assign(e, {("abdomen", OTH): 999}, cap)), max_pelvis_source=len(assign(e, {("pelvis", SRC): 999}, cap)),
            max_per_region_equal_regions=n_bal(e, cap, lambda n: {("abdomen", None): n, ("pelvis", None): n}),
            max_per_region_and_half_other=2 * n_bal(e, cap, lambda n: {(r, v): n for r in ("abdomen", "pelvis") for v in (SRC, OTH)})))
pd.DataFrame(rows).to_csv(TAB / "06_collection_cap_tradeoffs.csv", index=False)
if __name__ == "__main__":
    pd.set_option("display.width", 260); pd.set_option("display.max_columns", 40)
    for t in ("04_cell_joint_feasibility", "05_pairing_feasibility", "06_collection_cap_tradeoffs"): print(pd.read_csv(TAB / f"{t}.csv").to_string())
