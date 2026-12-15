"""Hybrid design at other sizes, provenance shares and orderings; target-population shares next to design shares; implementation checks."""
import sys, random; from pathlib import Path; from collections import Counter, defaultdict
sys.path.insert(0, str(Path(__file__).resolve().parent))
from _common import *
from flow import assign
from selection import select_patients
f = pd.read_parquet(FRAME); p = f[f.candidate_tier.eq("primary")]; SRC, OTH = "ts_source_collection", "other_collection"
P = pd.read_parquet(TAB / "same_study_t1_t2_pairs.parquet"); P = P[P.shared_extent.ge(CFG["pairing"]["min_shared_extent"])]
pm = p.drop_duplicates("person_group").set_index("person_group"); slots = defaultdict(set)
for g, c in p[["person_group", "cell"]].drop_duplicates().itertuples(index=False): slots[g].add(c)
for g, r, l in P[["person_group", "region", "plane"]].drop_duplicates().itertuples(index=False): slots[g].add(f"{r} pair {l}")
def build(pairs, singles, share):
    q = {}
    for r, s in (("abdomen", "coronal"), ("pelvis", "sagittal")):
        for k, n in ((f"{r} pair axial", pairs), (f"{r} T1 {s}", singles), (f"{r} T2 {s}", singles)): o = round(n * share); q[k, OTH], q[k, SRC] = o, n - o
    return {k: n for k, n in q.items() if n}
def elig(q): w = {s for s, _ in q}; return {g: (pm.collection_id[g], pm.provenance[g], slots[g] & w) for g in sorted(slots) if slots[g] & w}
rows = []
for pairs, singles in ((8, 4), (10, 4), (10, 6), (12, 6), (12, 8), (16, 8), (20, 10)):
    for share in (0.33, 0.5, 0.67):
        q = build(pairs, singles, share); e = elig(q); tot = sum(q.values()); mc = next((c for c in range(1, 60) if len(assign(e, q, c)) == tot), None)
        rng = random.Random(f"{CFG['selection']['simulation_seed']}-{pairs}-{singles}-{share}"); ok = {}
        for fail in (0, 0.2, 0.3): ok[fail] = round(100 * np.mean([len(select_patients(e, q, 5, rng, frozenset(g for g in e if rng.random() < fail))[0]) == tot for _ in range(300)]), 1)
        rows.append(dict(patients=tot, volumes=tot + 2 * pairs, pairs=2 * pairs, requested_other_share=share, actual_other_patients=sum(n for (s, v), n in q.items() if v == OTH), minimum_feasible_cap=mc, pct_draws_full_no_failure=ok[0], pct_draws_full_20pct_failure=ok[0.2], pct_draws_full_30pct_failure=ok[0.3]))
pd.DataFrame(rows).to_csv(TAB / "13_hybrid_size_and_provenance_tradeoffs.csv", index=False)

q = build(10, 6, 0.5); cfg = {(s, v): n for s, z in CFG["designs"]["C"].items() if s != "name" for v, n in zip((SRC, OTH), z)}; assert q == cfg
e = elig(q); rows = []
for nm, spread in (("rank by rank (proposed)", True), ("plain random order", False)):
    for cap in (3, 5, 999):
        rng = random.Random(f"order-{nm}-{cap}"); r = []
        for _ in range(1000):
            w, _o = select_patients(e, q, cap, rng, spread=spread); c = Counter(e[g][0] for g in w); r.append((len(w), len(c), max(c.values()), c["eay131"], c["tcga_cesc"], 1 / sum((n / len(w))**2 for n in c.values())))
        a = np.array(r, float); rows.append(dict(order=nm, cap=cap if cap < 999 else "none", pct_draws_full=round(100 * (a[:, 0] == 44).mean(), 1), median_collections=np.median(a[:, 1]), mean_effective_collections=round(a[:, 5].mean(), 1), median_largest=np.median(a[:, 2]), mean_eay131=round(a[:, 3].mean(), 1), mean_tcga_cesc=round(a[:, 4].mean(), 1)))
pd.DataFrame(rows).to_csv(TAB / "14_selection_order_comparison.csv", index=False)

# balanced design against the composition of the frame (patient ids with that acquisition / all patient ids in the region)
rows = []
for r in ("abdomen", "pelvis"):
    d = p[p.region_stratum.eq(r)]; n = d.person_group.nunique(); a = [k for k in CFG["designs"]["C"] if k.startswith(r)]; tot = sum(sum(CFG["designs"]["C"][k]) for k in a)
    rows.append(dict(region=r, characteristic="training-source collection", frame_pct_of_patients=round(100 * d[d.provenance.eq(SRC)].person_group.nunique() / n), design_C_pct_of_patients=round(100 * sum(CFG["designs"]["C"][k][0] for k in a) / tot)))
    for w in ("T1", "T2"):
        for l in ("axial", "coronal", "sagittal", "oblique"): rows.append(dict(region=r, characteristic=f"any {w} {l}", frame_pct_of_patients=round(100 * d[d.weighting.eq(w) & d.acquisition_plane.eq(l)].person_group.nunique() / n),
            design_C_pct_of_patients=round(100 * sum(sum(CFG["designs"]["C"][k]) for k in a if k.endswith(l) and ("pair" in k or f" {w} " in k)) / tot)))
pd.DataFrame(rows).to_csv(TAB / "15_frame_versus_design.csv", index=False)

# checks
assert f.SeriesInstanceUID.is_unique and not f.dixon_component.eq("fat").any() and f.groupby("exam_group").StudyInstanceUID.nunique().max() == 1
assert p.conditional_reasons.eq("").all() and set(p.region_stratum) == {"abdomen", "pelvis"} and set(p.weighting) == {"T1", "T2"} and p.instance_count.min() >= 8
assert (P.groupby(["SeriesInstanceUID_1", "SeriesInstanceUID_2"]).size() == 1).all() and P.SeriesInstanceUID_1.isin(p.SeriesInstanceUID).all() and P.SeriesInstanceUID_2.isin(p.SeriesInstanceUID).all()
st = p.set_index("SeriesInstanceUID").StudyInstanceUID; assert (st[P.SeriesInstanceUID_1].values == st[P.SeriesInstanceUID_2].values).all()
for i in range(300):
    w, o = select_patients(e, q, 5, random.Random(i)); w2, _ = select_patients(e, q, 5, random.Random(i)); assert w == w2 and len(w) == 44
    assert Counter(w.values()) == q and max(Counter(e[g][0] for g in w).values()) <= 5 and all(s in e[g][2] and v == e[g][1] for g, (s, v) in w.items())
print("checks passed")
if __name__ == "__main__":
    pd.set_option("display.width", 250); pd.set_option("display.max_columns", 40)
    for t in (13, 14, 15): print(pd.read_csv(next(TAB.glob(f"{t}_*"))).to_string())
