"""List every difference between version 0.2 (audited, frozen) and version 0.3. Descriptive only.

Run: .venvs/cohortchar-idc25/Scripts/python.exe -I scripts/04_compare_versions.py
The comparison with the audit cases is a POST-AUDIT REFINEMENT: the rules were changed because of these
cases, so better agreement on them is expected and is not validation.
"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]; AUD = ROOT.parent / "02B1c_interpretation_audit"; OUT = ROOT / "version_comparison"; OUT.mkdir(exist_ok=True)
N = "idc_mri_anatomical_classification_provisional.parquet"
a, b = pd.read_parquet(AUD / "classification_v0.2_snapshot" / N), pd.read_parquet(ROOT / N)
assert list(a.columns) == list(b.columns) and (a.SeriesInstanceUID == b.SeriesInstanceUID).all()


def save(d, n): d.to_csv(OUT / n, index=False, lineterminator="\n", encoding="utf-8"); print(f"\n{n} ({len(d)})\n{d.head(40).to_string(index=False, max_colwidth=50)}")


ne = pd.DataFrame({c: ~((a[c] == b[c]) | (a[c].isna() & b[c].isna())).fillna(False).astype(bool) for c in a.columns.drop("classification_version")})
ch = ne.any(axis=1)
save(pd.DataFrame({"column": ne.columns, "n_series_different": ne.sum().values}).query("n_series_different > 0"), "columns_changed.csv")
rule = b.collection_rules.str.extract(r"(?:^|; )([TSX]-[A-Z0-9-]+)")[0]
k = ["inferred_regions", "candidate_regions", "classification_status", "evidence_type", "decision_rule", "inferred_imaging_focus", "possible_additional_regions", "cautions", "geometry_flags", "annotation_relation"]
d = pd.concat([b.loc[ch, ["SeriesInstanceUID", "StudyInstanceUID", "collection_id", "PatientID", "BodyPartExamined", "StudyDescription", "SeriesDescription"]], rule[ch].rename("refinement_rule"), a.loc[ch, k].add_suffix("_v0.2"), b.loc[ch, k].add_suffix("_v0.3")], axis=1)
d.to_csv(OUT / "changed_series.csv", index=False, lineterminator="\n", encoding="utf-8")
g = ["refinement_rule", "collection_id", "StudyDescription", "inferred_regions_v0.2", "decision_rule_v0.2", "inferred_regions_v0.3", "candidate_regions_v0.3", "decision_rule_v0.3"]
save(d.groupby(g).agg(n_series=("SeriesInstanceUID", "size"), n_patient_ids=("PatientID", "nunique")).reset_index(), "changes_by_rule.csv")
r = []
for lab, m in (("all", b.SeriesInstanceUID != ""), ("human", b.object_type == "human")):
    for c in ["<any region>"] + [x for x in b.columns if x.startswith("region_")]:
        for v, o in (("v0.2", a), ("v0.3", b)):
            s = o[m & (o.inferred_regions != "")] if c == "<any region>" else o[m & o[c]]
            r.append([lab, c.replace("region_", ""), v, len(s), (s.collection_id + "/" + s.PatientID).nunique()])
r = pd.DataFrame(r, columns=["objects", "region", "version", "n_series", "n_patient_ids"]).pivot(index=["objects", "region"], columns="version"); r.columns = [f"{x}_{y}" for x, y in r.columns]
save(r.reset_index(), "regions_before_and_after.csv")
# audit cases behind the refinements; the stored audit results stay as they are
u = pd.read_csv(AUD / "private_comparison_key" / "case_series_uids.csv")[["case_id", "SeriesInstanceUID"]].merge(d, on="SeriesInstanceUID")
q = pd.read_csv(AUD / "comparison_results" / "case_comparison.csv", keep_default_na=False)[["case_id", "reviewer_regions", "reviewer_possible_regions", "region_agreement"]].rename(columns={"region_agreement": "audit_result_v0.2"})
e = u.groupby(["case_id", "refinement_rule", "inferred_regions_v0.2", "inferred_regions_v0.3", "candidate_regions_v0.3"]).size().reset_index(name="n_series").merge(q, on="case_id"); e["label"] = "post-audit refinement, not validation"
save(e, "POST_AUDIT_REFINEMENT_audit_cases.csv")
print("\nseries with any difference:", int(ch.sum()), "| with a refinement rule:", int(rule.notna().sum()), "| identical sets:", bool((ch == rule.notna()).all()))
