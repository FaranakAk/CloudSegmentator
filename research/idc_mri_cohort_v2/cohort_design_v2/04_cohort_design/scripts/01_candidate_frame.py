"""Candidate sampling frame and eligibility accounting. Uses existing metadata only."""
import sys; from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from _common import *
o, pop = load_inputs(); E = CFG["eligibility"]
o["StudyDate"] = pop.StudyDate.astype(str).values; o["origin"] = pop.origin_patient.values; o["iop"] = pop.ImageOrientationPatient.values; n0 = len(o)

# region: classified abdomen or non-prostate pelvis; unresolved series whose candidates are only abdomen/pelvis (or a tag conflict with an abdominal exam name)
cand = o.anat_candidate_regions.fillna("")
unres = o.dom_unresolved_relevant & cand.isin(["abdomen; pelvis", "head; abdomen"])
both = o.dom_abdomen & o.dom_pelvis_nonprostate
o["region_stratum"] = np.select([both, o.dom_abdomen, o.dom_pelvis_nonprostate, unres & cand.eq("abdomen; pelvis"), unres], ["abdomen_and_pelvis", "abdomen", "pelvis", "undetermined_abdomen_or_pelvis", "undetermined_abdomen"], "")

# duplicates: flagged study pairs, plus same-patient same-date pairs whose matching series cover at least half of the smaller study
r = pd.read_csv(PAIRS); date = o.drop_duplicates("StudyInstanceUID").set_index("StudyInstanceUID").StudyDate
frac = r.n_matching_series_signatures / r[["n_series_a", "n_series_b"]].min(axis=1)
same = r.same_patient_id & r.study_a.map(date).eq(r.study_b.map(date))
r = r[(frac >= 0.5) & ((r.n_matching_series_signatures >= 3) | same)]
parent = {}
def find(x):
    parent.setdefault(x, x)
    while parent[x] != x: x = parent[x]
    return x
def union(a, b): a, b = sorted((find(a), find(b))); parent[b] = a
for a, b in zip(r.study_a, r.study_b): union("S" + a, "S" + b)
for a, b in zip(r.patient_a, r.patient_b): union("P" + a, "P" + b)
o["exam_group"] = [find("S" + s)[1:] if "S" + s in parent else s for s in o.StudyInstanceUID]
o["person_group"] = [find("P" + p)[1:] if "P" + p in parent else p for p in o.patient_key]

steps = []
def step(name, d, note=""):
    for g, q in [("all", d), ("abdomen", d[d.region_stratum.isin(["abdomen", "abdomen_and_pelvis"])]), ("pelvis", d[d.region_stratum.isin(["pelvis", "abdomen_and_pelvis"])]), ("undetermined", d[d.region_stratum.str.startswith("undet")])]:
        steps.append(dict(step=name, group=g, **count(q), note=note))
step("0 all IDC MRI", o); d = o[o.working_human]; step("1 human, no cadavers", d)
d = d[d.region_stratum.ne("")]; step("2 abdomen or non-prostate pelvis, classified or unresolved candidate", d, "reported and inferred prostate focus removed")
d = d[d.image_object_class.isin(["conventional", "conventional_presumed_no_description"])]; step("3 not localizer, projection, subtraction, map, reformat, calibration", d)
d = d[d.conventional_anatomical_image]; step("4 not diffusion, MRCP, MRA, MRE, flow or single image", d)
d = d[~d.dixon_component.isin(E["dixon_excluded"])]; step("5 not Dixon fat", d)
rec = {"regular_single_volume": "strict_index_pass", "regular_positions_orientation_differs": "presumed_recoverable", "repeated_positions_multi_volume_suspected": "presumed_splittable"}
d = d.assign(geometry_class=d.volume_organization.map(rec)); d = d[d.geometry_class.notna()]; step("6 geometry: one volume, recoverable or splittable", d, "irregular spacing, several stacks, mixed grid and unassessed removed")
d = d[d.instance_count.ge(E["min_slices"])]; step(f"7 at least {E['min_slices']} slices", d)
# one copy per suspected duplicate examination: keep the copy with most remaining series, then not the pseudo-PHI copy, then lowest UID
k = d.groupby(["exam_group", "StudyInstanceUID", "collection_id"]).size().rename("n").reset_index(); k["pp"] = k.collection_id.eq("pseudo_phi_dicom_data")
keep = set(k.sort_values(["exam_group", "pp", "n", "StudyInstanceUID"], ascending=[True, True, False, True]).drop_duplicates("exam_group").StudyInstanceUID)
drop = d[~d.StudyInstanceUID.isin(keep)]; d = d[d.StudyInstanceUID.isin(keep)]; step("8 one copy per suspected duplicate examination", d)

why = [("region unresolved", d.region_stratum.str.startswith("undet")), ("series spans abdomen and pelvis", d.region_stratum.eq("abdomen_and_pelvis")),
       ("region from constant collection tag only", d.flag_weak_constant_tag), ("hip or thigh focus", d.anat_imaging_focus.fillna("").str.contains("hip|thigh")),
       ("pelvic examination in a prostate cancer collection", d.region_stratum.eq("pelvis") & d.collection_id.isin(["cmb_pca", "tcga_prad"])),
       ("weighting not T1 or T2", ~d.weighting.isin(E["weightings"])), ("plane unknown", ~d.acquisition_plane.isin(E["planes"])),
       ("several Dixon components named in one regular volume", d.dixon_component.isin(E["dixon_conditional"]) & d.geometry_class.ne("presumed_splittable"))]
reasons = [""] * len(d)
for name, m in why: reasons = [a + ("; " if a and x else "") + (name if x else "") for a, x in zip(reasons, m)]
d["conditional_reasons"] = reasons
d["candidate_tier"] = np.select([d.geometry_class.eq("presumed_splittable"), d.conditional_reasons.ne("")], ["fallback_multi_volume", "conditional"], "primary")
for t in ["primary", "conditional", "fallback_multi_volume"]: step(f"tier: {t}", d[d.candidate_tier.eq(t)])
p = d[d.candidate_tier.eq("primary")]
for t in ["strict_index_pass", "presumed_recoverable"]: step(f"tier: primary, geometry {t}", p[p.geometry_class.eq(t)])
d["cell"] = d.region_stratum + " " + d.weighting + " " + d.acquisition_plane
d["provenance"] = np.where(d.training_source_collection, "ts_source_collection", "other_collection")
d["provenance_basis"] = np.where(d.training_source_collection, np.where(d.training_source_mapping.fillna("").str.startswith("DOC"), "documented", "inferred"), "not listed as a source")

# head-to-foot range of axial volumes from index geometry (exact for strict passes)
def zr(a, i, r_, c, pr, pc, n, s):
    if np.size(a) != 3 or np.size(i) != 6: return (np.nan, np.nan)
    a, i = np.asarray(a, float), np.asarray(i, float); nrm = np.cross(i[:3], i[3:])
    z = [a[2] + x * (c - 1) * pc * i[2] + y * (r_ - 1) * pr * i[5] + w * (n - 1) * s * nrm[2] for x in (0, 1) for y in (0, 1) for w in (0, 1)]
    return (min(z), max(z))
z = [zr(*t) for t in zip(d.origin, d.iop, d["rows"], d["columns"], d.pixel_spacing_row_mm, d.pixel_spacing_col_mm, d.instance_count, d.slice_spacing_mm)]
d["z_min_mm"], d["z_max_mm"] = [a for a, _ in z], [b for _, b in z]

cols = ["candidate_tier", "conditional_reasons", "region_stratum", "cell", "collection_id", "PatientID", "patient_key", "person_group", "StudyInstanceUID", "exam_group", "SeriesInstanceUID", "StudyDate", "provenance", "provenance_basis", "geometry_class", "reconstructability",
        "weighting", "weighting_source", "sequence_family", "acquisition_plane", "plane_source", "obliquity_degrees", "dixon_component", "fat_suppression", "contrast_state", "dynamic_named", "anat_evidence_type", "anat_regions", "anat_imaging_focus", "anat_candidate_regions", "anat_unresolved_reason",
        "possible_duplicate_study", "instance_count", "in_plane_mm", "slice_spacing_mm", "slice_thickness_mm", "slab_mm", "grid_extent_LR_mm", "grid_extent_AP_mm", "grid_extent_SI_mm", "z_min_mm", "z_max_mm", "field_strength_T", "manufacturer_group", "scanner_model", "acquisition_type", "sex", "age_years", "SeriesDescription", "StudyDescription", "BodyPartExamined", "license_short_name", "series_size_MB"]
f = d[cols].sort_values(["collection_id", "PatientID", "StudyInstanceUID", "SeriesInstanceUID"]).reset_index(drop=True); f["frame_version"] = CFG["version"]
assert f.SeriesInstanceUID.is_unique; f.to_parquet(FRAME, index=False, compression="zstd")
S = pd.DataFrame(steps); S.to_csv(TAB / "01_eligibility_accounting.csv", index=False)
c = d[d.candidate_tier.eq("conditional")]
pd.DataFrame([dict(reason=n, **count(c[c.conditional_reasons.str.contains(n)]), n_patient_ids_without_primary_series=len(set(c[c.conditional_reasons.str.contains(n)].patient_key) - set(p.patient_key))) for n, _ in why]).to_csv(TAB / "02_conditional_reasons.csv", index=False)
g = d[d.exam_group.isin(drop.exam_group)].groupby("exam_group").agg(kept_study=("StudyInstanceUID", "first"), kept_patient=("patient_key", "first"), kept_series=("SeriesInstanceUID", "size"))
h = drop.groupby("exam_group").agg(removed_studies=("StudyInstanceUID", "nunique"), removed_patients=("patient_key", lambda s: "; ".join(sorted(set(s)))), removed_series=("SeriesInstanceUID", "size"))
g.join(h).reset_index().to_csv(TAB / "03_suspected_duplicate_examinations.csv", index=False)
if __name__ == "__main__":
    print(S[S.group.eq("all")].drop(columns="note").to_string()); print(S[S.group.ne("all") & S.step.str.contains("^[28]|tier")].drop(columns="note").to_string()); print(pd.read_csv(TAB / "02_conditional_reasons.csv").to_string()); print(g.join(h).to_string()); print(sha256(FRAME))
