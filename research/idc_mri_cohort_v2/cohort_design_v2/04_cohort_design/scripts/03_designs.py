"""Allocation tables and simulated behaviour of the three designs. Individual draws are not saved."""
import sys, random; from pathlib import Path; from collections import Counter, defaultdict
sys.path.insert(0, str(Path(__file__).resolve().parent))
from _common import *
from flow import assign
from selection import select_patients, pick_series
f = pd.read_parquet(FRAME); p = f[f.candidate_tier.eq("primary")]; SRC, OTH = "ts_source_collection", "other_collection"; S = CFG["selection"]; CAP = S["collection_cap"]; N = S["simulation_draws"]
P = pd.read_parquet(TAB / "same_study_t1_t2_pairs.parquet"); P = P[P.shared_extent.ge(CFG["pairing"]["min_shared_extent"])]
rec = {r["SeriesInstanceUID"]: r for r in p.to_dict("records")}; single = defaultdict(list); pair = defaultdict(lambda: defaultdict(list))
for r in rec.values(): single[r["person_group"], r["cell"]].append(r)
for r in P.itertuples(): pair[r.person_group, f"{r.region} pair {r.plane}"][r.SeriesInstanceUID_1].append(r.SeriesInstanceUID_2)
pm = p.drop_duplicates("person_group").set_index("person_group"); slots = defaultdict(set)
for (g, s) in list(single) + list(pair): slots[g].add(s)

def volumes(g, s, rng):
    if "pair" not in s: return [pick_series(single[g, s], rng)]
    a = pick_series([rec[u] for u in pair[g, s]], rng); return [a, pick_series([rec[u] for u in pair[g, s][a["SeriesInstanceUID"]]], rng)]

alloc, summ, qcs, comp, inc, cells = [], [], [], [], [], []
for D, cfg in CFG["designs"].items():
    quota = {(s, v): n for s, q in cfg.items() if s != "name" for v, n in zip((SRC, OTH), q)}; want = {s for s, _ in quota}
    elig = {g: (pm.collection_id[g], pm.provenance[g], slots[g] & want) for g in sorted(slots) if slots[g] & want}; tot = sum(quota.values())
    for s in [k for k in cfg if k != "name"]:
        reg, w, pl = s.split(); a, b = cfg[s]; e = [g for g in elig if s in elig[g][2]]; k = 2 if w == "pair" else 1
        alloc.append(dict(design=D, region=reg, acquisition="T1 + T2 pair" if k == 2 else w, plane=pl, patients=a + b, volumes=k * (a + b), from_source=a, from_other=b, available_source=sum(elig[g][1] == SRC for g in e), available_other=sum(elig[g][1] == OTH for g in e),
                          available_other_cap=sum(min(CAP, n) for n in Counter(elig[g][0] for g in e if elig[g][1] == OTH).values())))
    # smallest cap at which the quotas can be met at all, by exact flow
    mincap = next(c for c in range(1, 60) if len(assign(elig, quota, c)) == tot); rng = random.Random(f"{S['simulation_seed']}-{D}")
    res, vc, hit, short = [], Counter(), Counter(), 0; seen = Counter(); cs = Counter()
    for i in range(N):
        w, _ = select_patients(elig, quota, CAP, rng); short += len(w) < tot; hit.update(w.keys()); c = Counter(elig[g][0] for g in w); oth_ab = Counter(elig[g][0] for g, (s, v) in w.items() if v == OTH and s.startswith("abd"))
        res.append((len(c), max(c.values()), len({x for x in c if c[x] and pm[pm.collection_id.eq(x)].provenance.iloc[0] == OTH}) if i < 500 else np.nan, sum(oth_ab.values()) and max(oth_ab.values()), c["eay131"])); cs.update(c)
        if i < 2000:
            for g, (s, v) in w.items():
                for r in volumes(g, s, rng):
                    reg = r["region_stratum"]; vc[reg, "n", ""] += 1; sp = r["slice_spacing_mm"]
                    for k, x in [("contrast", r["contrast_state"]), ("fat suppression", r["fat_suppression"]), ("Dixon component", str(r["dixon_component"])), ("field strength", str(r["field_strength_T"])), ("manufacturer", r["manufacturer_group"]), ("slice spacing", "unknown" if sp != sp else "<=4 mm" if sp <= 4 else "4-6 mm" if sp <= 6 else ">6 mm"),
                                 ("geometry", r["geometry_class"]), ("acquisition", str(r["acquisition_type"])), ("sex", str(r["sex"]))]: vc[reg, k, x] += 1
    R = np.array(res, float); vol = sum(a["volumes"] for a in alloc if a["design"] == D); ax = sum(a["volumes"] for a in alloc if a["design"] == D and a["plane"] == "axial"); pr = sum(a["patients"] for a in alloc if a["design"] == D and "pair" in a["acquisition"])
    summ.append(dict(design=D, name=cfg["name"], patients=tot, volumes=vol, same_study_pairs=pr, axial_volumes=ax, non_axial_volumes=vol - ax, from_other_collections=sum(n for (s, v), n in quota.items() if v == OTH), eligible_patients=len(elig), inference_runs_four_models=4 * vol, minimum_feasible_cap=mincap, cap=CAP,
                     draws=N, draws_below_quota=short, collections_median=np.median(R[:, 0]), collections_min=R[:, 0].min(), other_collections_median=np.nanmedian(R[:, 2]), largest_contribution_median=np.median(R[:, 1]), eay131_median=np.median(R[:, 4]), eay131_max=R[:, 4].max()))
    for (reg, k, x), n in sorted(vc.items()):
        if k != "n": comp.append(dict(design=D, region=reg, characteristic=k, value=x, expected_pct_of_volumes=round(100 * n / vc[reg, "n", ""], 1)))
    for g in elig: inc.append(dict(design=D, person_group=g, collection_id=elig[g][0], provenance=elig[g][1], n_eligible_slots=len(elig[g][2]), inclusion_probability=hit[g] / N))
    for q in (0.1, 0.2, 0.3, 0.4):
        miss = []; need = []
        for i in range(1000):
            bad = frozenset(g for g in elig if rng.random() < q); st = rng.getstate(); w, _ = select_patients(elig, quota, CAP, rng, bad); miss.append(tot - len(w))
        qcs.append(dict(design=D, patient_failure_rate=q, draws=1000, pct_draws_all_quotas_met=round(100 * np.mean([m == 0 for m in miss]), 1), mean_unfilled=round(np.mean(miss), 2), max_unfilled=max(miss)))
pd.DataFrame(alloc).to_csv(TAB / "07_design_allocations.csv", index=False); pd.DataFrame(summ).T.rename(columns={0: "A", 1: "B", 2: "C"}).iloc[1:].rename_axis("quantity").to_csv(TAB / "08_design_comparison.csv")
pd.DataFrame(comp).to_csv(TAB / "09_expected_acquisition_mix.csv", index=False); pd.DataFrame(qcs).to_csv(TAB / "10_replacement_feasibility.csv", index=False)
I = pd.DataFrame(inc); I.groupby(["design", "provenance", "collection_id"]).inclusion_probability.agg(eligible_patients="size", mean="mean", min="min", max="max", expected_patients="sum").round(3).reset_index().to_csv(TAB / "11_inclusion_probabilities_by_collection.csv", index=False)
I.to_parquet(TAB / "inclusion_probabilities_by_patient.parquet", index=False)
t = {44: 2.017, 48: 2.012, 32: 2.040, 24: 2.069, 22: 2.080, 20: 2.093, 16: 2.131, 12: 2.201, 10: 2.262, 6: 2.571}
pd.DataFrame([dict(n_patients=n, half_width_95ci_in_sd_of_paired_difference=round(v / n**.5, 2)) for n, v in sorted(t.items())]).to_csv(TAB / "12_precision.csv", index=False)
if __name__ == "__main__":
    pd.set_option("display.width", 250); pd.set_option("display.max_columns", 40); pd.set_option("display.max_rows", 300)
    for t in sorted(TAB.glob("0[789]*.csv")) + sorted(TAB.glob("1[012]*.csv")): print(t.name); print(pd.read_csv(t).to_string())
