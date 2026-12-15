"""Summary tables and joint distributions. Every table reports series, studies, collection-scoped patient ids and collections."""
import sys; from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np, json
from _common import *
T = STEP / "tables"; o = pd.read_parquet(OUT); o["focus"] = o.anat_imaging_focus.fillna("none named").replace("", "none named")
DOM = {"abdomen": "dom_abdomen", "pelvis, non-prostate": "dom_pelvis_nonprostate", "pelvis, prostate only reported": "dom_pelvis_prostate_reported_only", "chest": "dom_chest",
       "unresolved, abdomen/pelvis/chest candidate": "dom_unresolved_relevant", "unresolved, no region evidence": "dom_unresolved_no_region_evidence", "pelvis, prostate focus": "dom_pelvis_prostate", "spine": "dom_spine"}
PRI = list(DOM)[:5]
def cnt(g): return dict(n_series=len(g), n_studies=g.StudyInstanceUID.nunique(), n_patient_ids=g.patient_key.nunique(), n_collections=g.collection_id.nunique())
def save(rows, n): t = pd.DataFrame(rows); t.to_csv(T / f"{n}.csv", index=False, lineterminator="\n"); return t
def by(g, cols, extra=None): return [dict(zip(cols, k if isinstance(k, tuple) else (k,)), **cnt(x), **(extra(x) if extra else {})) for k, x in g.groupby(cols, dropna=False, observed=True)]
def top(x): c = x.drop_duplicates("patient_key").collection_id.value_counts(); return dict(largest_collection=c.index[0], pct_patients_in_largest=round(100 * c.iloc[0] / c.sum(), 1))
srt = lambda r, *k: sorted(r, key=lambda d: tuple(str(d[i]) if not isinstance(d[i], (int, np.integer)) else -d[i] for i in k))
o["regular"] = o.reconstructability.isin(["confirmed_regular_by_index", "likely_regular_after_tolerance"])
S = {"all series": pd.Series(True, o.index), "conventional anatomical": o.conventional_anatomical_image, "conventional, one regular volume": o.conventional_regular,
     "conventional, several volumes suspected": o.conventional_splittable, "conventional, regular, weak-tag excluded": o.conventional_regular & ~o.flag_weak_constant_tag}
save([dict(domain=k, subset=s, **cnt(o[o[c] & m])) for k, c in DOM.items() for s, m in S.items()] + [dict(domain="ALL PRIMARY (deduplicated)", subset=s, **cnt(o[o.domain_tier.eq("primary") & m])) for s, m in S.items()], "01_domain_sizes")
p = o[o.domain_tier.eq("primary")].copy(); p["domains"] = [" + ".join(k for k in PRI if r[DOM[k]]) for r in p[[DOM[k] for k in PRI]].to_dict("records")]
save(srt(by(p, ["domains"]), "n_series"), "02_domain_overlap")
pt = p.groupby("patient_key")[[DOM[k] for k in PRI]].any(); pt["domains"] = [" + ".join(k for k in PRI if r[DOM[k]]) for r in pt.to_dict("records")]
pt.domains.value_counts().rename("n_patient_ids").to_csv(T / "02b_patient_level_domain_overlap.csv")
L = pd.concat([o[o[c]].assign(domain=k) for k, c in DOM.items()])
save(srt(by(L, ["domain", "focus", "collection_id"], lambda x: dict(n_series_conventional_regular=int(x.conventional_regular.sum()), n_patient_ids_conventional_regular=x[x.conventional_regular].patient_key.nunique(), reported_focus="; ".join(sorted(set(x.anat_reported_focus_tag.dropna()) - {""})))), "domain", "n_series"), "03_domain_focus_collection")
L["fatsat_group"] = L.fat_suppression.replace({"yes_water_image": "yes"}); R_ = L[L.conventional_regular]
save(srt(by(R_, ["domain", "weighting", "sequence_family", "acquisition_plane"], top), "domain", "n_series"), "04_domain_sequence_plane_conventional_regular")
save(srt(by(R_, ["domain", "weighting", "acquisition_plane"], top), "domain", "n_series"), "05_domain_weighting_plane_conventional_regular")
save(srt(by(L, ["domain", "geometry_status", "volume_organization", "reconstructability"]), "domain", "n_series"), "06_domain_geometry_organization")
save(srt(by(L, ["domain", "image_object_class"]), "domain", "n_series"), "07_domain_image_object_class")
save(srt(by(L, ["domain", "weighting", "sequence_family", "is_dixon_or_dual_echo", "geometry_status", "volume_organization"]), "domain", "n_series"), "08_sequence_geometry")
save(srt(by(L[L.conventional_anatomical_image], ["domain", "weighting", "fatsat_group", "contrast_state", "dixon_component"], top), "domain", "n_series"), "09_domain_contrast_fat_dixon")
Q = ["in_plane_mm", "slice_spacing_mm", "slice_thickness_mm", "gap_ratio", "anisotropy", "instance_count", "slab_mm", "grid_extent_LR_mm", "grid_extent_AP_mm", "grid_extent_SI_mm", "voxels_million", "obliquity_degrees"]; rows = []
for k, x in [((d, "all", "all"), g) for d, g in R_.groupby("domain")] + [((d, "all", pl), g) for (d, pl), g in R_.groupby(["domain", "acquisition_plane"])] + [((d, w, "all"), g) for (d, w), g in R_.groupby(["domain", "weighting"])]:
    for v in Q:
        s = x[v].dropna()
        if len(s): rows.append(dict(domain=k[0], weighting=k[1], plane=k[2], variable=v, n_series=len(s), **{f"p{int(q*100)}": round(s.quantile(q), 2) for q in (.05, .25, .5, .75, .95)}))
save(rows, "10_resolution_and_size_distributions")
save(srt(by(R_, ["domain", "through_plane_class", "acquisition_type"], top), "domain", "n_series"), "11_domain_slice_spacing_acquisition_type")
MISS = {"plane": o.acquisition_plane.eq("unknown"), "weighting": o.weighting.isin(["unknown", "ambiguous"]), "weighting from parameters only": o.weighting_source.eq("parameters"), "sequence family": o.sequence_family.eq("unknown"), "fat suppression": o.fat_suppression.eq("unknown"),
        "contrast state": o.contrast_state.eq("unknown"), "contrast recorded, timing unknown": o.contrast_state.eq("agent_recorded"), "slice spacing": o.slice_spacing_mm.isna(), "2D/3D": o.acquisition_type.eq("unknown"), "field strength": o.field_strength_T.isna(), "manufacturer": o.manufacturer_group.eq("Unknown"), "age": o.age_years.isna(), "sex": o.sex.isna() | o.sex.eq("O"), "series description": o.SeriesDescription.isna()}
rows = []
for k, c in DOM.items():
    for s in ("conventional anatomical", "conventional, one regular volume"):
        g = o[c] & S[s]
        if g.sum(): rows += [dict(domain=k, subset=s, characteristic=a, n_series=int(g.sum()), n_missing=int((g & m).sum()), pct_missing=round(100 * (g & m).sum() / g.sum(), 1)) for a, m in MISS.items()]
save(rows, "12_missingness")
save([dict(domain=k, training_source=lab, **cnt(x), n_patient_ids_conventional_regular=x[x.conventional_regular].patient_key.nunique()) for k, c in DOM.items() for lab, m in (("documented", o.training_source_mapping.eq("DOCUMENTED")), ("inferred", o.training_source_mapping.notna() & ~o.training_source_mapping.eq("DOCUMENTED")), ("not a source collection", ~o.training_source_collection)) if len(x := o[o[c] & m])], "13_training_source_representation")
save(srt(by(R_, ["domain", "manufacturer_group", "field_strength_T"], top), "domain", "n_series"), "14_domain_scanner")
def V(a, b):
    x = pd.crosstab(a, b).to_numpy(float); n = x.sum(); e = x.sum(1, keepdims=True) * x.sum(0) / n; r, k = x.shape
    return float(np.sqrt(((x - e) ** 2 / e).sum() / n / max(min(r, k) - 1, 1)))
VAR = ["collection_id", "manufacturer_group", "field_strength_T", "weighting", "acquisition_plane", "acquisition_type", "through_plane_class", "contrast_state", "sex"]; rows = []
for dn, g in (("abdomen", R_[R_.domain.eq("abdomen")]), ("pelvis, non-prostate", R_[R_.domain.eq("pelvis, non-prostate")])):
    g = g[VAR].astype(object).where(g[VAR].notna(), "missing").astype(str)
    rows += [dict(domain=dn, a=a, b=b, cramers_v_series_level=round(V(g[a], g[b]), 2)) for i, a in enumerate(VAR) for b in VAR[i + 1:]]
save(rows, "15_association_confounding")
rows = []
for k, c in DOM.items():
    u = o[o[c]].sort_values("age_years").drop_duplicates("patient_key"); rows.append(dict(domain=k, n_patient_ids=len(u), n_age_known=int(u.age_years.notna().sum()), age_median=u.age_years.median(), age_min=u.age_years.min(), age_max=u.age_years.max(), n_female=int(u.sex.eq("F").sum()), n_male=int(u.sex.eq("M").sum()), n_sex_other_or_missing=int((~u.sex.isin(["F", "M"])).sum())))
save(rows, "16_demographics_patient_level")
# collections: what share stays usable
save(srt(by(L, ["domain", "collection_id"], lambda x: dict(n_conventional=int(x.conventional_anatomical_image.sum()), n_conventional_regular=int(x.conventional_regular.sum()), n_conventional_irregular_spacing=int((x.conventional_anatomical_image & x.volume_organization.eq("irregular_spacing")).sum()), n_patient_ids_conventional_regular=x[x.conventional_regular].patient_key.nunique(), training_source=bool(x.training_source_collection.any()), manufacturers="; ".join(x.manufacturer_group.value_counts().index[:3]))), "domain", "n_series"), "17_domain_collection")
# patients that offer a T1 and a T2 regular axial volume etc.
rows = []
for d, g in R_.groupby("domain"):
    P = lambda m: set(g[m].patient_key)
    ax, co, sa = (g.acquisition_plane.eq(v) for v in ("axial", "coronal", "sagittal")); t1, t2 = g.weighting.eq("T1"), g.weighting.eq("T2"); post = g.contrast_state.isin(["post", "dynamic_or_mixed"])
    for n, s in {"any regular conventional": P(ax | True), "axial T1": P(ax & t1), "axial T2": P(ax & t2), "axial T1 and axial T2": P(ax & t1) & P(ax & t2), "axial and coronal": P(ax) & P(co), "axial and sagittal": P(ax) & P(sa), "axial, coronal and sagittal": P(ax) & P(co) & P(sa),
                 "axial T1 named post-contrast": P(ax & t1 & post), "axial T1 named pre and post": P(ax & t1 & post) & P(ax & t1 & g.contrast_state.eq("pre")), "Dixon water": P(g.dixon_component.eq("water")), "Dixon water, in- and opposed-phase": P(g.dixon_component.eq("water")) & P(g.dixon_component.eq("in_phase")) & P(g.dixon_component.eq("opposed_phase")),
                 "bSSFP": P(g.weighting.eq("T2/T1")), "slice spacing <= 4 mm": P(g.slice_spacing_mm.le(4)), "3 T": P(g.field_strength_T.eq(3)), "1.5 T": P(g.field_strength_T.eq(1.5)), "Philips": P(g.manufacturer_group.eq("Philips")), "GE": P(g.manufacturer_group.eq("GE")), "Siemens": P(g.manufacturer_group.eq("Siemens"))}.items():
        rows.append(dict(domain=d, requirement=n, n_patient_ids=len(s), n_collections=len({i.split("|")[0] for i in s})))
save(rows, "18_patient_level_availability")
# ---- sampling capacity: patients available if each collection may give at most k patients
rows = []
for d, g in R_.groupby("domain"):
    n = g.groupby("collection_id").patient_key.nunique(); src = g.groupby("collection_id").training_source_collection.first()
    for lab, m in (("all collections", n), ("training-source collections", n[src]), ("other collections", n[~src])): rows.append(dict(domain=d, collections=lab, n_collections=len(m), n_collections_with_5_or_more=int((m >= 5).sum()), all_patient_ids=int(m.sum()), **{f"max_{k}_per_collection": int(m.clip(upper=k).sum()) for k in (3, 5, 10, 20)}))
save(rows, "21_sampling_capacity")
R_["source"] = np.where(R_.training_source_collection, "training-source collection", "other collection")
save(srt(by(R_, ["domain", "source", "weighting", "acquisition_plane"], top), "domain", "source", "n_series"), "22_cells_by_training_source")
# ---- labels: names verified against the Step 1 label files
E1 = ROOT / "01_model_characterization/evidence"; pl = json.loads((E1 / "nnunet_plans_summary.json").read_text())["plans"]
N = [set(x["labels"]) for x in pl]; mrs, ts, vibe = N[0], N[1] | N[2], N[3]; imp = set(json.loads((E1 / "raw/impactseg/gh_IMPACTSeg_configs_labels.json_066e9df5b4ad").read_text())["fine_map"]["labels"].values())
lab = pd.read_csv(STEP / "config/label_comparison.csv").fillna("")
for c, s in (("TotalSegmentator MRI", ts), ("MRSegmentator", mrs), ("VIBESegmentator", vibe), ("IMPACT-Seg", imp)):
    for v in lab[c]:
        for i in filter(None, (q.strip() for q in v.split("+"))): assert i in s, (c, i)
lab["n_models"] = (lab[["TotalSegmentator MRI", "MRSegmentator", "VIBESegmentator", "IMPACT-Seg"]] != "").sum(axis=1); lab.to_csv(T / "23_label_comparison.csv", index=False)
print("uterus/rectum/cervix/ovary/breast labels:", [i for s in (ts, mrs, vibe, imp) for i in s if any(w in i for w in ("uter", "rectum", "cervix", "ovar", "vagin"))])
# ---- rule checks
d = STEP / "dicomweb"; import re
B = pd.read_csv(d / "single_instance_probe.csv"); fs = B.ScanOptions.fillna("").map(lambda s: bool({"FS", "SFS", "WE", "SPIR", "SPAIR"} & set(s.split("\\")))); it = B.ImageType.fillna(""); rows = []
def chk(n, m, good): rows.append(dict(check=n, n=int(m.sum()), n_consistent=int((m & good).sum())))
conv = B.object.str.startswith("conventional")
chk("T1 from series name: echo time <= 30 ms", B.source.eq("name") & B.weighting.eq("T1"), B.TE.le(30)); chk("T2 from series name: echo time >= 50 ms", B.source.eq("name") & B.weighting.eq("T2"), B.TE.ge(50))
for c, tok in (("water", "WATER|\\\\W\\\\"), ("in_phase", "IN_PHASE|\\\\IP\\\\"), ("opposed_phase", "OUT_PHASE|OPP_PHASE|\\\\OP\\\\"), ("fat", "FAT|\\\\F\\\\")):
    inf = it.str.contains("WATER|FAT|IN_PHASE|OUT_PHASE|OPP_PHASE|\\\\(?:W|F|IP|OP)\\\\"); chk(f"Dixon {c}: ImageType names the same component (where it names one)", B.dixon.eq(c) & inf, it.str.contains(tok))
chk("Fat suppression named: ScanOptions agrees (where filled)", B.fat.eq("yes") & B.fat_source.eq("name") & B.ScanOptions.notna(), fs); chk("Fat suppression unknown by name: ScanOptions shows it", B.fat.eq("unknown") & conv & B.ScanOptions.notna(), fs)
chk("Subtraction named: ImageType contains SUB", B.object.eq("subtraction"), it.str.contains("SUB")); chk("Conventional by name: ImageType is DERIVED", conv, it.str.startswith("DERIVED"))
chk("No IDC geometry record: ImageType contains MIP or projection", B.stratum.eq("no_geometry_record"), it.str.contains("MIP|PROJECTION"))
from rules import text_plane, norm
h = o[o.domain_tier.eq("primary") & o.plane_source.eq("orientation") & o.conventional_anatomical_image]; tp = h.SeriesDescription.map(lambda s: text_plane(norm(s)))
rows.append(dict(check="Plane word in name equals nearest plane from orientation (primary, conventional)", n=int(tp.notna().sum()), n_consistent=int((tp == h.nearest_plane).sum())))
# parameter rule against named weighting
from rules import param_weighting
h = o[o.domain_tier.eq("primary") & o.weighting_source.eq("name") & o.weighting.isin(["T1", "T2"]) & o.conventional_anatomical_image]
pw = [param_weighting(f, min(t) if t is not None and len(t) else None, r if r == r else None, set(v) if v is not None else set(), a == "3D") for f, t, r, v, a in zip(h.sequence_family, h.EchoTime, h.RepetitionTime, h.SequenceVariant, h.acquisition_type)]
pw = pd.Series(pw, index=h.index); rows.append(dict(check="Parameter rule equals weighting in the name (primary, where the rule decides)", n=int(pw.notna().sum()), n_consistent=int((pw == h.weighting).sum())))
t = pd.DataFrame(rows); t["pct"] = (100 * t.n_consistent / t.n).round(1); t.to_csv(T / "19_rule_checks.csv", index=False); print(t.to_string())
f = pd.read_csv(d / "failure_structure.csv"); f.loc[f.explanation.str.startswith("splits"), "explanation"] = np.where(f[f.explanation.str.startswith("splits")].explanation.str.contains("but with"), "separable, but spacing uneven or slices missing", "separable into regular volumes")
pd.crosstab(f.explanation, f.stratum, margins=True).to_csv(T / "20_failure_structure_in_sample.csv")
