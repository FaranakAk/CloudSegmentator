"""Compare returned assessments with the provisional classification. Run only after the assessments are complete.

Run: .venvs/cohortchar-idc25/Scripts/python.exe -I scripts/02_compare_assessments.py [--input FOLDER] [--output FOLDER] [--allow-missing]
Input: one or more .csv/.txt files as returned (code fences, text around the table and repeated headers are skipped).
Invalid rows stop the run; nothing is corrected silently. Results describe agreement in interpretation, not accuracy.
"""
import argparse
import csv
import hashlib
import sys
import tomllib
from pathlib import Path

sys.dont_write_bytecode = True
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
ap = argparse.ArgumentParser()
ap.add_argument("--input", type=Path, default=ROOT / "returned_assessments")
ap.add_argument("--output", type=Path, default=ROOT / "comparison_results")
ap.add_argument("--key", type=Path, default=ROOT / "private_comparison_key" / "comparison_key.csv")
ap.add_argument("--allow-missing", action="store_true", help="compare although some cases have no answer")
a = ap.parse_args()

COLS = ["case_id", "status", "regions", "possible_regions", "multi_region_type", "imaging_focus", "main_information", "fields_contradict", "certainty", "comment"]
tax = tomllib.loads((ROOT / "classification_v0.2_snapshot" / "config" / "anatomical_taxonomy.toml").read_text(encoding="utf-8"))
REGIONS, TARGETS = {r["id"] for r in tax["region"]}, set(tax["target"])
VOCAB = {"status": {"determined", "not_determinable"}, "multi_region_type": {"none", "separately_named", "spanning_structure"}, "fields_contradict": {"yes", "no"}, "certainty": {"high", "medium", "low"},
         "main_information": {"body_part_tag", "study_description", "series_description", "collection_context", "combination", "none"}}
ids = lambda v: tuple(sorted({x.strip() for x in str(v).split(";") if x.strip()}))

# ---- read and validate -----------------------------------------------------------------------------
key = pd.read_csv(a.key, keep_default_na=False)
files = sorted(p for p in a.input.glob("*") if p.suffix.lower() in (".csv", ".txt")) if a.input.is_dir() else []
if not files: sys.exit(f"No .csv or .txt file in {a.input}. Save the returned tables there first.")
rows, bad = [], []
for f in files:
    for n, line in enumerate(f.read_text(encoding="utf-8-sig").splitlines(), 1):
        if not line.strip().strip('"').upper().startswith("CASE-"): continue      # fences, headers, remarks
        v = [x.strip() for x in next(csv.reader([line.strip()]))]
        if len(v) != len(COLS): bad.append(f"{f.name} line {n}: {len(v)} fields instead of {len(COLS)}: {line[:80]}"); continue
        rows.append({**dict(zip(COLS, v)), "file": f.name, "line": n})
r = pd.DataFrame(rows, columns=COLS + ["file", "line"])
for x in r.itertuples():
    w, g, p, t = f"{x.file} line {x.line} ({x.case_id})", ids(x.regions), ids(x.possible_regions), ids(x.imaging_focus)
    if x.case_id not in set(key.case_id): bad.append(f"{w}: unknown case id")
    for c, ok in VOCAB.items():
        if getattr(x, c) not in ok: bad.append(f"{w}: {c} = '{getattr(x, c)}' is not allowed")
    for c, val, ok in (("regions", g, REGIONS), ("possible_regions", p, REGIONS), ("imaging_focus", t, TARGETS)):
        if set(val) - ok: bad.append(f"{w}: unknown {c} {sorted(set(val) - ok)}")
    if x.status == "determined" and not g: bad.append(f"{w}: determined without a region")
    if x.status == "not_determinable" and g: bad.append(f"{w}: not determinable but with a region")
for c, n in r.case_id.value_counts().items():
    if n > 1: bad.append(f"{c}: answered {n} times")
if bad: sys.exit("Invalid answers; correct the files or ask the reviewer again, and note what was changed:\n- " + "\n- ".join(bad))
missing = sorted(set(key.case_id) - set(r.case_id))
if missing and not a.allow_missing: sys.exit(f"{len(missing)} cases have no answer: {', '.join(missing)}\nAdd them, or use --allow-missing.")

# ---- compare ---------------------------------------------------------------------------------------
ORDER = ["same", "detail_only", "reviewer_fewer", "reviewer_more", "partial_overlap", "different", "reviewer_undetermined", "reviewer_resolves", "both_undetermined"]
LIMBS = {"limb_unspecified", "upper_limb", "lower_limb"}


def agreement(c, v):
    c, v = set(c), set(v)
    if not c: return "reviewer_resolves" if v else "both_undetermined"
    if not v: return "reviewer_undetermined"
    if c == v: return "same"
    if "limb_unspecified" in c | v and c & LIMBS and v & LIMBS: return "detail_only"
    return "reviewer_fewer" if v < c else "reviewer_more" if c < v else "partial_overlap" if c & v else "different"


def focus(c, v):
    c, v = set(c), set(v)
    return "both_none" if not c | v else "same" if c == v else "only_classifier" if not v else "only_reviewer" if not c else "overlap" if c & v else "different"


m = key.merge(r.drop(columns=["file", "line"]).rename(columns={c: "reviewer_" + c for c in COLS[1:]}), on="case_id", validate="1:1")
C, V, P = m.inferred_regions.map(ids), m.reviewer_regions.map(ids), m.reviewer_possible_regions.map(ids)
m["region_agreement"] = [agreement(c, v) for c, v in zip(C, V)]
m["classifier_region_called_possible"] = [bool(set(c) & set(p)) and not v for c, v, p in zip(C, V, P)]
m["reviewer_region_among_candidates"] = [bool(v) and not c and set(v) <= set(ids(k)) for c, v, k in zip(C, V, m.candidate_regions)]
m["focus_agreement"] = [focus(ids(c), ids(v)) for c, v in zip(m.inferred_imaging_focus, m.reviewer_imaging_focus)]
m["disagreement"] = ~m.region_agreement.isin(["same", "both_undetermined"])
m["region_pair"] = [f"{'; '.join(c) or 'unresolved'} -> {'; '.join(v) or 'undetermined'}" for c, v in zip(C, V)]
rank = {"different": 0, "partial_overlap": 1, "reviewer_more": 2, "reviewer_fewer": 2, "reviewer_resolves": 3, "reviewer_undetermined": 3, "detail_only": 4}
review = m[m.disagreement].assign(a=lambda d: d.region_agreement.map(rank), b=lambda d: d.reviewer_certainty.map({"high": 0, "medium": 1, "low": 2})).sort_values(["a", "b", "case_id"]).drop(columns=["a", "b"])


def table(d, c):
    t = pd.crosstab(d[c], d.region_agreement).reindex(columns=ORDER, fill_value=0)
    t.insert(0, "cases", t.sum(axis=1)); t["disagreements"] = d.groupby(c).disagreement.sum().astype(int); t["different_with_high_certainty"] = ((d.region_agreement == "different") & (d.reviewer_certainty == "high")).groupby(d[c]).sum().astype(int)
    return t.sort_values(["disagreements", "cases"], ascending=False).reset_index()


long = lambda c, sep="; ": m.assign(**{c: m[c].str.split(sep)}).explode(c).loc[lambda d: d[c] != ""]
T = {"by_sampling_category": table(m, "sampling_category"), "by_all_sampling_categories": table(long("all_categories"), "all_categories"), "by_evidence_type": table(m.assign(evidence_type=m.evidence_type.replace("", "none")), "evidence_type"), "by_decision_rule": table(m, "decision_rule"),
     "by_collection_rule": table(long("collection_rules"), "collection_rules"), "by_collection": table(m, "collection_id"), "by_classifier_region": table(m.assign(inferred_regions=m.inferred_regions.replace("", "unresolved")), "inferred_regions"),
     "focus_by_region": pd.crosstab(m.inferred_regions.replace("", "unresolved"), m.focus_agreement).reset_index(), "main_information_by_evidence": pd.crosstab(m.evidence_type.replace("", "none"), m.reviewer_main_information).reset_index(),
     "contradiction": pd.crosstab(m.field_conflicts.str.contains("disjoint").map({True: "classifier lists fields with different regions", False: "no such conflict listed"}), m.reviewer_fields_contradict).reset_index(),
     "multi_region_type": pd.crosstab(m.multi_region_basis.replace("", "single or none"), m.reviewer_multi_region_type).reset_index()}
# a pattern: at least two disagreements that share a rule, a collection or a region pair
pat = []
for c, d in (("collection_rules", long("collection_rules")), ("decision_rule", m), ("collection_id", m), ("region_pair", m)):
    for v, x in d[d.disagreement].groupby(c):
        if len(x) >= 2: pat.append({"shared_by": c, "value": v, "disagreements": len(x), "cases_with_this_value": int((d[c] == v).sum()), "collections": x.collection_id.nunique(), "high_certainty": int((x.reviewer_certainty == "high").sum()), "region_pairs": " | ".join(sorted(set(x.region_pair))), "cases": " ".join(x.case_id)})
T["recurrent_disagreements"] = pd.DataFrame(pat, columns=["shared_by", "value", "disagreements", "cases_with_this_value", "collections", "high_certainty", "region_pairs", "cases"]).sort_values(["disagreements", "shared_by", "value"], ascending=[False, True, True])

# ---- write -----------------------------------------------------------------------------------------
a.output.mkdir(parents=True, exist_ok=True)
save = lambda d, n: d.to_csv(a.output / n, index=False, lineterminator="\n", encoding="utf-8")
save(m, "case_comparison.csv")
show = ["case_id", "collection_id", "BodyPartExamined", "StudyDescription", "SeriesDescription", "inferred_regions", "reviewer_regions", "reviewer_possible_regions", "region_agreement", "reviewer_certainty", "reviewer_comment", "evidence_type", "decision_rule", "collection_rules", "sampling_category", "n_series", "n_patient_ids"]
save(review[show].assign(human_decision="", human_note=""), "disagreements_for_review.csv")
for n, t in T.items(): save(t, f"{n}.csv")
md = lambda d: "\n".join(["| " + " | ".join(map(str, d.columns)) + " |", "|" + "---|" * len(d.columns)] + ["| " + " | ".join(str(v).replace("|", "/") for v in x) + " |" for x in d.itertuples(index=False, name=None)])
MEAN = {"same": "Same regions", "detail_only": "Differ only in limb detail", "reviewer_fewer": "Reviewer names fewer regions", "reviewer_more": "Reviewer names additional regions", "partial_overlap": "Partly shared regions", "different": "No shared region", "reviewer_undetermined": "Classifier infers, reviewer cannot decide", "reviewer_resolves": "Classifier unresolved, reviewer decides", "both_undetermined": "Neither decides"}
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
L = ["# Comparison of metadata interpretations", "", "**This is not an accuracy estimate.** The reviewer is a language model that read the same metadata. Agreement does not confirm the anatomy, and disagreement does not prove a classifier error. Cases were chosen to cover difficult situations, so the counts must not be extrapolated to the population.", "",
     f"Compared cases: {len(m)} of {len(key)}. Cases without an answer: {', '.join(missing) or 'none'}.", "", "## Region agreement", "", md(pd.DataFrame([{"Result": MEAN[x], "Cases": int((m.region_agreement == x).sum())} for x in ORDER])), "",
     f"In {int(m.classifier_region_called_possible.sum())} cases the reviewer could not decide but listed a classifier region as possible. In {int(m.reviewer_region_among_candidates.sum())} cases the reviewer chose among the candidates that the classifier had stored.", "",
     "## By sampling category", "", md(T["by_sampling_category"]), "", "## Recurrent disagreements", "", "Two or more disagreements that share a collection rule, decision rule, collection or region pair. One case can appear in several lines.", "", md(T["recurrent_disagreements"].drop(columns="cases")) if pat else "None.", "",
     "## Imaging focus", "", md(T["focus_by_region"]), "", "## Next step", "", "A person reviews `disagreements_for_review.csv` against the original metadata and documentation, and fills `human_decision`. Rules change only for a reason found there, not because the reviewer disagreed.", "",
     "## Inputs (SHA-256)", "", f"- comparison key: `{sha(a.key)}`"] + [f"- {f.name}: `{sha(f)}`" for f in files]
(a.output / "comparison_report.md").write_text("\n".join(L) + "\n", encoding="utf-8", newline="\n")
print(f"{len(m)} cases compared; {int(m.disagreement.sum())} disagreements; results in {a.output}")
