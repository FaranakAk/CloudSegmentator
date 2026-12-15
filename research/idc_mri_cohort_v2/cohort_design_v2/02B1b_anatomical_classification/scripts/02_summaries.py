"""Summary tables and representative examples from the provisional classification.

Regions overlap: one series may have several. "n_series_any" counts a series once for each of its
regions, so these rows add up to more than the population. Combination tables do not overlap.
Patients are collection-scoped identifiers (collection_id + PatientID), not verified individuals.
"""
import hashlib
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from classifier import Classifier, ROOT, TAG, STUDY, SERIES
import pandas as pd

T = ROOT / "tables"
C = Classifier()
o = pd.read_parquet(ROOT / "idc_mri_anatomical_classification_provisional.parquet")
o["patient"] = o.collection_id + "/" + o.PatientID
N, NP = len(o), o.patient.nunique()
inf = o[o.classification_status == "inferred"]
R = C.region_order


def save(d, name):
    d.to_csv(T / name, index=False, lineterminator="\n", encoding="utf-8"); print(name, len(d))


def agg(g, total=N):
    r = g.agg(n_series=("SeriesInstanceUID", "size"), n_studies=("StudyInstanceUID", "nunique"), n_patient_ids=("patient", "nunique"), n_collections=("collection_id", "nunique")).reset_index()
    r["pct_of_series"] = (100 * r.n_series / total).round(2)
    return r.sort_values("n_series", ascending=False, kind="stable")


top = lambda s, k=5: "; ".join(f"{a} ({n})" for a, n in sorted(s.value_counts().items(), key=lambda t: (-t[1], str(t[0])))[:k])
long = pd.concat([inf[inf[f"region_{r}"]].assign(region=r) for r in R])

# regions
x = long.groupby("region").agg(n_series_any=("SeriesInstanceUID", "size"), n_series_only_this_region=("n_inferred_regions", lambda s: int((s == 1).sum())), n_studies_any=("StudyInstanceUID", "nunique"), n_patient_ids_any=("patient", "nunique"),
        n_collections=("collection_id", "nunique"), n_series_human=("object_type", lambda s: int(s.isin(["human", "human_cadaver"]).sum())), n_series_animal=("object_type", lambda s: int(s.isin(["mouse", "canine"]).sum())), largest_collections=("collection_id", top)).reindex(R).reset_index()
x["pct_of_all_series"] = (100 * x.n_series_any / N).round(2); x["pct_of_all_patient_ids"] = (100 * x.n_patient_ids_any / NP).round(2)
big = long.groupby(["region", "collection_id"]).size().groupby("region").max(); x["pct_of_region_in_largest_collection"] = (100 * x.region.map(big) / x.n_series_any).round(1)
save(x, "region_summary.csv")
save(agg(o.assign(region_combination=o.inferred_regions.where(o.inferred_regions != "", "<" + o.classification_status + ">")).groupby("region_combination")), "region_combinations.csv")
tot = o.groupby("collection_id").size()
y = agg(long.groupby(["collection_id", "region"])); y["n_series_in_collection"] = y.collection_id.map(tot); y["pct_of_collection"] = (100 * y.n_series / y.n_series_in_collection).round(1)
save(y.drop(columns=["pct_of_series", "n_collections"]).sort_values(["collection_id", "n_series"], ascending=[True, False]), "region_by_collection.csv")
mb = inf[inf.n_inferred_regions > 1]
save(agg(mb.groupby(["inferred_regions", "multi_region_basis", "evidence_type"])), "multi_region_basis.csv")
# regions with and without constant-tag assignments, by object group (human, cadaver and each animal kept apart)
GR = {"human": "human", "human_cadaver": "human cadaver", "mouse": "animal: mouse", "canine": "animal: canine"}
rows = []
for g0, lab in GR.items():
    for r in ["<any region>"] + R:
        s = inf[inf.object_type == g0] if r == "<any region>" else long[(long.region == r) & (long.object_type == g0)]
        if len(s):
            k = s[s.evidence_type != "constant_tag_only"]
            rows.append([lab, r, len(s), len(k), len(s) - len(k), s.patient.nunique(), k.patient.nunique(), s.collection_id.nunique(), k.collection_id.nunique()])
save(pd.DataFrame(rows, columns=["object_group", "region", "n_series_all", "n_series_without_constant_tag_only", "n_series_constant_tag_only", "n_patient_ids_all", "n_patient_ids_without_constant_tag_only", "n_collections_all", "n_collections_without_constant_tag_only"]), "regions_by_object_with_without_constant_tag.csv")
# dependence on collection-level rules: if such a rule is wrong, all of these series may be wrong together
dep = o[(o.classification_status == "inferred") & (o.collection_rules != "")].assign(rule=lambda d: d.collection_rules.str.split("; ")).explode("rule")
dep = dep[dep.rule.str.startswith(("P-", "M-", "A-", "T-")) | (dep.evidence_type == "constant_tag_only")]
ks = dep.groupby(["rule", "collection_id"]); d2 = ks.agg(n_dependent_series=("patient", "size"), n_patient_ids=("patient", "nunique"), regions=("inferred_regions", top), n_with_annotation=("annotation_relation", lambda s: int((s != "").sum())), n_annotation_shares_region=("annotation_relation", lambda s: int((s == "shares a region").sum()))).reset_index()
d2["pct_of_collection"] = (100 * d2.n_dependent_series / d2.collection_id.map(tot)).round(1); d2["pct_with_annotation"] = (100 * d2.n_with_annotation / d2.n_dependent_series).round(1)
save(d2.sort_values("n_dependent_series", ascending=False), "collection_rule_dependence.csv")
# focus, evidence, rules, objects
f = inf.assign(inferred_imaging_focus=inf.inferred_imaging_focus.str.split("; ")).explode("inferred_imaging_focus"); f["inferred_imaging_focus"] = f.inferred_imaging_focus.replace("", "<none named>")
save(agg(f.groupby(["inferred_imaging_focus", "inferred_imaging_focus_source"])), "imaging_focus.csv")
rf = pd.concat([o[o[f"reported_focus_{k}"] != ""].assign(field=k, reported_focus=lambda d, k=k: d[f"reported_focus_{k}"].str.split("; ")).explode("reported_focus") for k in ("tag", "study", "series")])
rf["adopted"] = [t in a.split("; ") for t, a in zip(rf.reported_focus, rf.inferred_imaging_focus)]
save(agg(rf.groupby(["reported_focus", "field", "tag_demoted_as_constant", "adopted"])), "reported_focus.csv")
save(agg(o.groupby(["evidence_type", "classification_status"])), "evidence_types.csv")
save(long.groupby(["region", "evidence_type"]).agg(n_series_any=("SeriesInstanceUID", "size"), n_patient_ids=("patient", "nunique"), n_collections=("collection_id", "nunique")).reset_index(), "evidence_type_by_region.csv")
desc = {**C.dec["decision"], **C.dec["unresolved"]}
d = agg(o.groupby("decision_rule")); d["meaning"] = d.decision_rule.map(desc); save(d, "decision_rules.csv")
save(agg(o.groupby(["object_type", "represented_object"])), "object_types.csv")
# collection rules
u = o[o.collection_rules != ""].assign(rule=o.collection_rules.str.split("; ")).explode("rule")
info = {r["id"]: r for k in ("protocol", "mask", "constant_tag", "disambiguation", "caution", "collection_term", "exam_scope_tag", "coded_exam") for r in C.coll[k]}
w = agg(u.groupby("rule")); w["kind"] = w.rule.map(lambda r: {"P": "documented protocol used", "M": "misleading value masked", "K": "constant tag demoted", "A": "ambiguous term settled", "T": "collection-specific abbreviation read", "S": "tag treated as exam scope", "X": "undocumented exam code, tag not used"}[r[0]])
w["n_series_with_override"] = w.rule.map(u[u.metadata_override].groupby("rule").size()).fillna(0).astype(int); w["n_series_unresolved"] = w.rule.map(u[u.classification_status == "unresolved"].groupby("rule").size()).fillna(0).astype(int)
w["collections"] = w.rule.map(u.groupby("rule").collection_id.agg(lambda s: top(s, 20))); w["basis"] = w.rule.map(lambda r: info[r].get("basis", info[r].get("documentation"))); w["reason"] = w.rule.map(lambda r: info[r].get("reason", info[r].get("statement"))); w["source"] = w.rule.map(lambda r: info[r].get("source", "Step 2B.1a tables and cited documentation"))
save(w, "collection_rule_usage.csv")
ca = o[o.cautions != ""].assign(caution=o.cautions.str.split("; ")).explode("caution")
save(agg(ca.groupby(["caution", "collection_id", "inferred_regions"])).drop(columns="n_collections"), "cautions.csv")
# conflicts, overrides, unresolved
ov = inf[inf.metadata_override]
save(agg(ov.groupby(["collection_id", "overridden_fields", "BodyPartExamined", "reported_regions_study", "reported_regions_series", "inferred_regions", "decision_rule", "collection_rules"], dropna=False)).drop(columns="n_collections"), "metadata_overrides.csv")
cf = o[o.field_conflicts != ""].assign(outcome=lambda d: d.classification_status.where(~d.metadata_override, "inferred, one or more fields overridden"), conflict=lambda d: d.field_conflicts.str.split("; ")).explode("conflict")
save(agg(cf.groupby(["conflict", "outcome"])), "field_conflicts.csv")
save(agg(cf.groupby(["collection_id", "conflict", "outcome"])).drop(columns="n_collections"), "field_conflicts_by_collection.csv")
un = o[o.classification_status == "unresolved"]
z = agg(un.groupby(["unresolved_reason", "collection_id", "BodyPartExamined", "candidate_regions"], dropna=False)).drop(columns="n_collections"); z["example_StudyDescriptions"] = [top(un[(un.unresolved_reason == r.unresolved_reason) & (un.collection_id == r.collection_id) & (un.candidate_regions == r.candidate_regions)].StudyDescription.fillna("<missing>"), 3) for r in z.itertuples()]
save(z, "unresolved_series.csv")
# geometry
gf = o.assign(flag=o.geometry_flags.str.split("; ")).explode("flag")
save(agg(gf.groupby(["inferred_regions", "flag"])), "geometry_flags_by_region.csv")
g = o[(o.classification_status == "inferred") & ~o.geometry_flags.str.startswith("not")]; g = g.assign(flagged=g.geometry_flags != "none")
save(g.groupby(["evidence_type", "metadata_override"]).agg(n_assessed=("flagged", "size"), n_flagged=("flagged", "sum")).reset_index().assign(pct_flagged=lambda d: (100 * d.n_flagged / d.n_assessed).round(2)), "geometry_flags_by_evidence.csv")
# annotations: consistency only
a = o[o.annotation_relation != ""]
save(a.groupby(["evidence_type", "annotation_relation"]).agg(n_series=("patient", "size"), n_patient_ids=("patient", "nunique"), collections=("collection_id", top)).reset_index(), "annotation_consistency.csv")
# per collection
cs = o.groupby("collection_id").agg(n_series=("patient", "size"), n_patient_ids=("patient", "nunique"), object_type=("object_type", lambda s: "; ".join(sorted(set(s)))), pct_inferred=("classification_status", lambda s: round(100 * (s == "inferred").mean(), 1)), region_combinations=("inferred_regions", lambda s: top(s.replace("", "<none>"), 6)),
     evidence_types=("evidence_type", top), n_override=("metadata_override", "sum"), n_unresolved=("classification_status", lambda s: int((s == "unresolved").sum()))).reset_index().sort_values("n_series", ascending=False)
save(cs, "collection_summary.csv")
# what the rules change compared with reading the tag alone (human and animal series)
b = o[o.object_type.isin(["human", "human_cadaver", "mouse", "canine"])]
def cmp(r):
    t, i = set(filter(None, r.reported_regions_tag.split("; "))), set(filter(None, r.inferred_regions.split("; ")))
    if not t: return "tag gives no region; " + ("region inferred" if i else "unresolved")
    if not i: return "tag names a region; unresolved"
    return "same regions as tag" if t == i else ("tag region replaced" if not t & i and t != {"limb_unspecified"} else "tag refined or extended")
save(agg(b.assign(comparison=[cmp(r) for r in b.itertuples()]).groupby("comparison"), len(b)), "comparison_with_tag_alone.csv")
# same study, different inferred regions
st = inf.groupby("StudyInstanceUID").inferred_regions.nunique(); save(agg(inf[inf.StudyInstanceUID.isin(st[st > 1].index)].groupby("collection_id")).drop(columns="n_collections"), "studies_with_varying_regions.csv")
print("studies with >1 region set:", int((st > 1).sum()), "of", len(st))

# representative examples: fixed rules, fixed pseudo-random order, one per collection first
CAT = [
    ("normal: tag and study agree", o.decision_rule == "D20", 5), ("normal: series text corroborated", (o.decision_rule == "D10") & ~o.metadata_override, 4), ("series text only", o.decision_rule == "D11", 3),
    ("tag only", (o.decision_rule == "D30") & (o.object_type == "human"), 4), ("constant tag only", (o.decision_rule == "D31"), 4), ("study text only", o.decision_rule == "D32", 4),
    ("collection protocol only", (o.decision_rule == "D40") & ~o.metadata_override, 8), ("collection rule overrides the tag", o.collection_rules.str.contains("M-TRIAL|M-EA|M-UPENN-CSPINE|M-BIOPSY-TAG") & o.metadata_override, 7),
    ("collection rule overrides a description", o.collection_rules.str.contains("M-SARC|M-ISPY1|M-UPENN-SPINE|M-BIOPSY-IMPORT") & o.metadata_override, 8), ("constant tag overridden by study text", o.collection_rules.str.contains("K-") & o.metadata_override & (o.decision_rule == "D32"), 5),
    ("series text overrides study text", o.decision_rule == "D12", 8), ("multi-region inferred", o.n_inferred_regions > 1, 8), ("partial overlap: other region listed as possible", o.decision_rule == "D21", 4), ("nested or junction", o.decision_rule.isin(["D22", "D23"]), 5),
    ("rare: upper limb", o.region_upper_limb, 4), ("rare: chest", o.region_chest, 4), ("rare: neck", o.region_neck, 4), ("rare: spine", o.region_spine, 3),
    ("unresolved: multi-region study", o.unresolved_reason.str.startswith("U1"), 6), ("unresolved: conflict", o.unresolved_reason.str.startswith("U2"), 6), ("unresolved: whole body", o.unresolved_reason.str.startswith("U4"), 3), ("unresolved: no evidence", o.unresolved_reason.str.startswith("U5"), 6),
    ("post-audit refinement (version 0.3)", o.collection_rules.str.contains(r"(?:^|; )[TSX]-"), 6), ("caution: mixed study", o.cautions.str.contains("W_MIXED"), 6), ("animal", o.object_type.isin(["mouse", "canine"]), 5), ("phantom or synthetic", o.classification_status == "not_applicable", 4), ("geometry flag", o.geometry_flags.str.contains("expected|very_large|small_in"), 6), ("annotation in another region", o.annotation_relation == "no shared region", 7),
]
rows = []
for name, m, k in CAT:
    s = o[m].copy(); s["h"] = [hashlib.sha256(v.encode()).hexdigest() for v in s.SeriesInstanceUID]; s = s.sort_values("h"); s["r"] = s.groupby("collection_id").cumcount()
    rows.append(s.sort_values(["r", "h"]).head(k).assign(example_category=name, n_series_in_category=len(s)))
e = pd.concat(rows); cols = ["example_category", "n_series_in_category"] + [c for c in o.columns if not c.startswith("region_") and c not in ("patient", "classification_version", "n_inferred_regions")]
e[cols].to_csv(ROOT / "representative_classification_examples.csv", index=False, lineterminator="\n", encoding="utf-8"); print("examples", len(e))
