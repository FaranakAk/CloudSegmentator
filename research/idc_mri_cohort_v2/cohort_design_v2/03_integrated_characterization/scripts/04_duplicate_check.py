"""Possible duplicates from index identifiers only. A match needs identical geometry origin, orientation, grid, timing and imaging frequency
in two different studies. Origin and orientation exist only for series that pass the geometry checks."""
import sys; from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from _common import *
pop, _ = load_inputs(); o = pd.read_parquet(OUT)
d = pop.assign(tier=o.domain_tier, patient=o.patient_key)
d = d[d.regularly_spaced_3d_volume.eq(True) & d.ImagingFrequency.notna() & ~o.domain_tier.eq("not_human").values].copy()
js = lambda v: None if v is None else ",".join(f"{float(i):.4f}" for i in v)
d["sig"] = list(zip(d.origin_patient.map(js), d.ImageOrientationPatient.map(js), d.ImagingFrequency.round(5), d.Rows, d.Columns, d.PixelSpacing_row_mm.round(5), d.instanceCount, d.slice_spacing_mm.round(4), d.EchoTime.map(js), d.RepetitionTime.round(3), d.SeriesDescription.fillna("").str.lower().str.strip()))
g = d.groupby("sig"); d["n_studies_sig"] = g.StudyInstanceUID.transform("nunique"); m = d[d.n_studies_sig > 1].copy()
m["match_group"] = m.groupby("sig").ngroup(); rows = []
for i, q in m.groupby("match_group"):
    st = sorted(q.StudyInstanceUID.unique()); pt = q.groupby("StudyInstanceUID").patient.first()
    for a in range(len(st)):
        for b in range(a + 1, len(st)): rows.append((st[a], st[b], pt[st[a]], pt[st[b]], i))
r = pd.DataFrame(rows, columns=["study_a", "study_b", "patient_a", "patient_b", "g"])
r = r.groupby(["study_a", "study_b", "patient_a", "patient_b"]).g.nunique().rename("n_matching_series_signatures").reset_index()
ns = pop.groupby("StudyInstanceUID").size(); tier = o.groupby("StudyInstanceUID").domain_tier.agg(lambda s: ";".join(sorted(set(s))))
for k in "ab": r[f"n_series_{k}"] = r[f"study_{k}"].map(ns); r[f"tiers_{k}"] = r[f"study_{k}"].map(tier)
r["same_patient_id"] = r.patient_a.eq(r.patient_b)
r = r.sort_values(["n_matching_series_signatures"], ascending=False); r.to_csv(STEP / "tables/possible_duplicate_study_pairs.csv", index=False)
m[["match_group", "collection_id", "PatientID", "StudyInstanceUID", "SeriesInstanceUID", "SeriesDescription", "instanceCount", "StudyDate", "tier"]].sort_values("match_group").to_csv(STEP / "tables/possible_duplicate_series.csv", index=False)
# flag: at least 3 matching series, covering at least half of the smaller study
k = r[(r.n_matching_series_signatures >= 3) & (r.n_matching_series_signatures >= 0.5 * r[["n_series_a", "n_series_b"]].min(axis=1))]
o["possible_duplicate_study"] = o.StudyInstanceUID.isin(set(k.study_a) | set(k.study_b)); o.to_parquet(OUT, index=False, compression="zstd"); print("flagged series", int(o.possible_duplicate_study.sum()), sha256(OUT))
r["pair"] = [" / ".join(sorted({a.split("|")[0], b.split("|")[0]})) for a, b in zip(r.patient_a, r.patient_b)]
print(r.groupby(["pair", "same_patient_id"]).agg(pairs=("pair", "size"), sig=("n_matching_series_signatures", "sum")).to_string()); print(r[r.tiers_a.str.contains("primary") | r.tiers_b.str.contains("primary")].drop(columns=["study_a", "study_b"]).to_string())
