"""Human region and imaging-focus summary tables (first delivered in cohort_design_v2_summary_v0.3.zip). Human excludes cadaver."""
import sys; from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from _common import *
_, d = load_inputs(); d["pid"] = d.collection_id + "|" + d.PatientID
for c in ("inferred_imaging_focus", "inferred_regions"): d[c] = d[c].fillna("")
h = d[d.object_type.eq("human")]; N, NP = len(h), h.pid.nunique()
def row(g, **k): return dict(**k, n_human_series=len(g), n_human_studies=g.StudyInstanceUID.nunique(), n_human_patients=g.pid.nunique(), n_collections=g.collection_id.nunique(), pct_of_human_series=round(100 * len(g) / N, 2), pct_of_human_patients=round(100 * g.pid.nunique() / NP, 2))
RG = ["head", "neck", "spine", "breast", "chest", "abdomen", "pelvis", "upper_limb", "lower_limb", "limb_unspecified"]; anyr = h[[f"region_{r}" for r in RG]].any(axis=1)
reg = pd.DataFrame([row(h, region="<all human series>"), row(h[anyr], region="<any region>")] + [row(h[h["region_" + r]], region=r) for r in RG] + [row(h[~anyr], region="<no region inferred>")])
ref = pd.read_csv(ROOT / "02B1b_anatomical_classification/tables/regions_by_object_with_without_constant_tag.csv").query("object_group == 'human'").set_index("region")
for r in reg.itertuples():
    if r.region in ref.index: assert (r.n_human_series, r.n_human_patients, r.n_collections) == tuple(ref.loc[r.region, ["n_series_all", "n_patient_ids_all", "n_collections_all"]])
e = h[h.inferred_imaging_focus.ne("")]; e = e.assign(f=e.inferred_imaging_focus.str.split("; ")).explode("f"); nf = h.inferred_imaging_focus.eq("")
fr = sorted((row(x, focus=f, regions_of_these_series="; ".join(x.inferred_regions.str.split("; ").explode().value_counts().index)) for f, x in e.groupby("f")), key=lambda r: (-r["n_human_series"], r["focus"]))
foc = pd.DataFrame([row(h[~nf], focus="<any focus>")] + fr + [row(h[nf & anyr], focus="<region inferred, no focus>"), row(h[nf & ~anyr], focus="<no region inferred>")]).fillna("")
for n, t in (("human_region_summary", reg), ("human_imaging_focus_summary", foc)): t.to_csv(STEP / f"human_summary_tables/{n}.csv", index=False, lineterminator="\n")
