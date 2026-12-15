"""Build the integrated series-level table (all 127,798 series; rules reviewed for the primary domain only)."""
import sys; from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import re, numpy as np, pandas as pd
from _common import *; import rules as R

pop, an = load_inputs()
REG = [c for c in an.columns if c.startswith("region_")]
d = pd.concat([pop, an[["object_type", "inferred_regions", "inferred_imaging_focus", "reported_focus_tag", "reported_focus_study", "reported_focus_series",
    "evidence_type", "classification_status", "candidate_regions", "unresolved_reason", "cautions", "geometry_flags", "grid_extent_LR_mm", "grid_extent_AP_mm", "grid_extent_SI_mm", "classification_version", *REG]]], axis=1)
d["patient_key"] = d.collection_id + "|" + d.PatientID
o = pd.DataFrame({c: d[c] for c in ["SeriesInstanceUID", "StudyInstanceUID", "collection_id", "PatientID", "patient_key"]})

# ---- working domain
has = lambda c, w: d[c].fillna("").str.contains(w)
human = d.object_type.eq("human"); pro_i = has("inferred_imaging_focus", "prostate")
pro_r = has("reported_focus_tag", "prostate") | has("reported_focus_study", "prostate") | has("reported_focus_series", "prostate")
o["working_human"] = human
o["dom_abdomen"] = human & d.region_abdomen; o["dom_chest"] = human & d.region_chest
o["dom_pelvis_nonprostate"] = human & d.region_pelvis & ~pro_i & ~pro_r
o["dom_pelvis_prostate_reported_only"] = human & d.region_pelvis & ~pro_i & pro_r
o["dom_pelvis_prostate"] = human & d.region_pelvis & pro_i
o["dom_spine"] = human & d.region_spine
cand = d.candidate_regions.fillna("")
o["dom_unresolved_relevant"] = human & d.classification_status.eq("unresolved") & cand.str.contains("abdomen|pelvis|chest")
o["dom_unresolved_no_region_evidence"] = human & d.classification_status.eq("unresolved") & cand.eq("")
PRIM = ["dom_abdomen", "dom_chest", "dom_pelvis_nonprostate", "dom_pelvis_prostate_reported_only", "dom_unresolved_relevant"]
prim = o[PRIM].any(axis=1)
o["domain_tier"] = np.select([prim, o.dom_unresolved_no_region_evidence, o.dom_pelvis_prostate | o.dom_spine, human], ["primary", "additional_unresolved", "secondary", "other_human"], "not_human")
o["rules_reviewed_for_group"] = o.domain_tier.isin(["primary", "additional_unresolved"])
for c in ["inferred_regions", "inferred_imaging_focus", "reported_focus_tag", "evidence_type", "candidate_regions", "unresolved_reason", "classification_version"]: o["anat_" + c.replace("inferred_", "")] = d[c]
o["flag_weak_constant_tag"] = d.evidence_type.eq("constant_tag_only")
o["flag_qin_sarcoma_anatomy_unverified"] = d.collection_id.eq("qin_sarcoma")
o["training_source_collection"] = d.c1_ts_mri_v2_source_collection; o["training_source_mapping"] = d.c1_mapping_basis

# ---- sequence and image type
dn = d.SeriesDescription.map(R.norm); sn = d.SequenceName.map(R.norm); rows = []
for x in zip(dn, sn, d.sop_class_name, d.ScanningSequence, d.SequenceVariant, d.EchoTime, d.RepetitionTime, d.InversionTime, d.DiffusionBValue, d.ContrastBolusAgent, d.ImageOrientationPatient, d.obliquity_degrees, d.MRAcquisitionType, d.has_volume_geometry_record.eq(True)):
    t, s, sop, ss, sv, te, tr, ti, b, ag, iop, obl, at, rec_ = x
    te = [v for v in R.lst(te) if v > 0]; fam, fs = R.family(t, s, ss); dw = R.diffusion(t, s, b); oc = R.object_class(t, sop)
    dx, comp, ds = R.dixon(t, len(te), fam) if not dw else (False, None, "none")
    w, ws = R.weighting(t, s, fam, dw, min(te) if te else None, R.num(tr), set(R.lst(sv)), at == "3D", dx)
    if w == 'T2/T1' and fam == 'GRE': fam, fs = 'bSSFP', 'description'
    tin = R.num(ti); stir = fam != "GRE" and "IR" in set(R.lst(ss)) and tin is not None and 100 <= tin <= 260
    fat, fat_s = R.fat_suppression(t, comp, dw, stir); ct, cs = R.contrast(t, ag, dw); nr, pc, ps = R.plane(iop, obl, t)
    sp = next((k for k in ("mrcp", "mre", "mra", "flow") if R.hit("special", k, t)), None)
    nb = [v for v in R.lst(b)]
    if oc == 'parametric' and re.search(r'adc|apparent.?diff', t): dw, w, ws = True, 'diffusion', 'name'
    if oc.startswith('conventional') and rec_ is False and sop == 'MR Image Storage': oc = 'projection_or_localizer_excluded_by_idc'
    rows.append((oc, fam, fs, w, ws, dw, dx, comp, ds, fat, fat_s, ct, cs, R.hit("contrast", "dynamic", t), sp, nr, pc, ps, len(te), len(nb)))
o[["image_object_class", "sequence_family", "sequence_family_source", "weighting", "weighting_source", "is_diffusion", "is_dixon_or_dual_echo", "dixon_component", "dixon_source",
   "fat_suppression", "fat_suppression_source", "contrast_state", "contrast_state_source", "dynamic_named", "special_technique", "nearest_plane", "acquisition_plane", "plane_source",
   "n_echo_times_indexed", "n_b_values_indexed"]] = pd.DataFrame(rows, index=o.index)
o["adc_map"] = o.image_object_class.eq("parametric") & dn.str.contains(r"adc|apparent.?diff") & ~dn.str.contains(r"exponential|eadc")

# ---- geometry and organization
from importlib import import_module
CH = ["single_orientation", "orthogonal_orientation", "unique_slice_positions", "consistent_in_plane_row", "consistent_in_plane_col", "consistent_pixel_spacing", "consistent_image_dimensions", "uniform_slice_spacing"]
rec = d.has_volume_geometry_record.eq(True); F = {c: d[c].eq(False) for c in CH}
passed = d.regularly_spaced_3d_volume.eq(True); single = d.instanceCount.eq(1)
o["geometry_status"] = np.select([~rec, passed, d.regularly_spaced_3d_volume.eq(False)], ["no_record", "pass", "fail"], "indeterminate")
o["geometry_failed_checks"] = [";".join(c for c in CH if F[c].iat[i]) or None for i in range(len(d))]
inpl = F["consistent_in_plane_row"] | F["consistent_in_plane_col"]; grid = F["consistent_pixel_spacing"] | F["consistent_image_dimensions"]
# every slice position unique and evenly spaced, no in-plane drift, only the stored orientation differs
minor = F["single_orientation"] & ~F["unique_slice_positions"] & ~inpl & ~grid & ~F["uniform_slice_spacing"]
dup = F["unique_slice_positions"]; multi_or = F["single_orientation"] & inpl
o["volume_organization"] = np.select(
    [single, ~rec, passed, minor, grid, multi_or, dup, F["uniform_slice_spacing"], d.regularly_spaced_3d_volume.eq(False)],
    ["single_image", "not_assessed", "regular_single_volume", "regular_positions_orientation_differs", "mixed_grid", "several_orientations_or_stacks", "repeated_positions_multi_volume_suspected", "irregular_spacing", "other_failure"], "indeterminate")
tp = pd.to_numeric(d.NumberOfTemporalPositions, errors="coerce").astype("float")
ind = [";".join(k for k, v in (("echo_times", e > 1), ("b_values", b > 1), ("temporal_positions", t > 1)) if v) or None for e, b, t in zip(o.n_echo_times_indexed, o.n_b_values_indexed, tp)]
o["multi_volume_indicator"] = ind; o["NumberOfTemporalPositions"] = tp
div = np.select([o.n_echo_times_indexed.gt(1), o.n_b_values_indexed.gt(1), tp.gt(1)], [d.instanceCount % o.n_echo_times_indexed.clip(1) == 0, d.instanceCount % o.n_b_values_indexed.clip(1) == 0, d.instanceCount % tp.clip(1).fillna(1) == 0], False).astype(bool)
v = o.volume_organization
o["reconstructability"] = np.select(
    [v.eq("regular_single_volume"), v.eq("regular_positions_orientation_differs"), v.eq("single_image"), v.eq("repeated_positions_multi_volume_suspected") & div, v.eq("repeated_positions_multi_volume_suspected"),
     v.eq("irregular_spacing"), v.isin(["several_orientations_or_stacks", "mixed_grid"]), v.isin(["not_assessed", "indeterminate"])],
    ["confirmed_regular_by_index", "likely_regular_after_tolerance", "not_a_volume", "likely_splittable_indicated_by_index", "possibly_splittable_unconfirmed", "uncertain_possible_missing_slices", "unlikely_single_volume", "not_assessed"], "uncertain_other")

# ---- spatial
o["instance_count"] = d.instanceCount; o["rows"], o["columns"] = d.Rows, d.Columns
o["pixel_spacing_row_mm"], o["pixel_spacing_col_mm"] = d.PixelSpacing_row_mm, d.PixelSpacing_col_mm
o["slice_thickness_mm"] = d.SliceThickness.where(d.SliceThickness.between(0.1, 50)); o["slice_spacing_mm"] = d.slice_spacing_mm; o["obliquity_degrees"] = d.obliquity_degrees
o["in_plane_mm"] = np.sqrt(d.PixelSpacing_row_mm * d.PixelSpacing_col_mm)
o["fov_row_mm"], o["fov_col_mm"] = d.Rows * d.PixelSpacing_row_mm, d.Columns * d.PixelSpacing_col_mm
o["slab_mm"] = d.slice_spacing_mm * d.instanceCount
o["gap_ratio"] = d.slice_spacing_mm / o.slice_thickness_mm
o["anisotropy"] = d.slice_spacing_mm / o.in_plane_mm
for a in ("LR", "AP", "SI"): o[f"grid_extent_{a}_mm"] = d[f"grid_extent_{a}_mm"]
o["voxels_million"] = (d.Rows * d.Columns * d.instanceCount / 1e6).where(passed)
o["acquisition_type"] = d.MRAcquisitionType.fillna("unknown")
o["through_plane_class"] = pd.cut(d.slice_spacing_mm, [0, 2, 4, 6, 1e9], labels=["<=2 mm", ">2-4 mm", ">4-6 mm", ">6 mm"]).astype(object).where(passed, "unknown")

# ---- descriptive
o["field_strength_T"] = d.MagneticFieldStrength.map(R.field_strength); o["field_strength_raw"] = d.MagneticFieldStrength
o["manufacturer_group"] = [R.manufacturer(a, b) for a, b in zip(d.Manufacturer, d.ManufacturerModelName)]
o["manufacturer_raw"], o["scanner_model"] = d.Manufacturer, d.ManufacturerModelName
o["age_years"] = d.PatientAge.map(R.age); o["sex"] = d.PatientSex.where(d.PatientSex.isin(["F", "M", "O"])); o["age_raw"], o["sex_raw"] = d.PatientAge, d.PatientSex
for c in ["BodyPartExamined", "StudyDescription", "SeriesDescription", "SequenceName", "ScanningSequence", "SequenceVariant", "EchoTime", "RepetitionTime", "InversionTime", "FlipAngle", "DiffusionBValue", "ContrastBolusAgent", "sop_class_name", "license_short_name", "series_size_MB"]: o[c] = d[c]

# ---- presumed segmentation-suitable image content (descriptive flag, NOT eligibility)
conv = o.image_object_class.isin(["conventional", "conventional_presumed_no_description"])
o["conventional_anatomical_image"] = conv & ~o.is_diffusion & o.special_technique.isna() & ~single
o["conventional_regular"] = o.conventional_anatomical_image & o.volume_organization.isin(["regular_single_volume", "regular_positions_orientation_differs"]) & d.instanceCount.ge(8)
o["conventional_splittable"] = o.conventional_anatomical_image & v.eq("repeated_positions_multi_volume_suspected")
o["characterization_version"] = R.CFG["version"]
assert len(o) == 127798 and (o.SeriesInstanceUID.values == pop.SeriesInstanceUID.values).all()
o.to_parquet(OUT, index=False, compression="zstd"); print(o.shape, sha256(OUT)); print(o.domain_tier.value_counts())
