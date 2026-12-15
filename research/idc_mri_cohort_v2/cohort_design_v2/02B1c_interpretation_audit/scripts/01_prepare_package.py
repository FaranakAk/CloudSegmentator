"""Select about 150 distinct metadata combinations and write the blinded package and the private key.

Run: .venvs/cohortchar-idc25/Scripts/python.exe -I scripts/01_prepare_package.py [output folder]
Deterministic: every "random" choice is a SHA-256 ordering with the fixed SEED. No image is accessed.
Reviewer files are written from an explicit list of allowed columns (REVIEWER_COLUMNS).
"""
import hashlib
import html
import re
import sys
from pathlib import Path

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[1]
B = ROOT / "classification_v0.2_snapshot"      # frozen version that was audited
A = ROOT.parent / "02B1a_anatomical_metadata_exploration"
sys.path.insert(0, str(B / "scripts"))
from classifier import Classifier, norm
import idc_index_data
import pandas as pd

OUT = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT
SEED = "idc-mri-2B1c-audit-v1"
CLASSIFICATION_SHA256 = "eeb65675f41cbe2e5caa7d6f46b55450690f4e7b4233b67445c264e81378845d"
KEY = ["collection_id", "BodyPartExamined", "StudyDescription", "SeriesDescription"]
REVIEWER_COLUMNS = ["case_id", *KEY]
h = lambda *x: hashlib.sha256("|".join((SEED, *map(str, x))).encode()).hexdigest()

C = Classifier()
src = B / "idc_mri_anatomical_classification_provisional.parquet"
assert hashlib.sha256(src.read_bytes()).hexdigest() == CLASSIFICATION_SHA256, "classification file differs from the one this audit was designed for"
o = pd.read_parquet(src); o["patient"] = o.collection_id + "/" + o.PatientID
for c in KEY[1:]: o[c] = o[c].fillna("").str.strip().where(o[c].notna(), "")
o = o[o.object_type == "human"]                                   # human, non-cadaver series only
INFO = ["inferred_regions", "n_inferred_regions", "multi_region_basis", "inferred_imaging_focus", "inferred_imaging_focus_source", "classification_status", "evidence_type", "evidence_sources", "decision_rule", "collection_rules", "applied_rules", "field_conflicts", "overridden_fields", "metadata_override",
        "candidate_regions", "possible_additional_regions", "unresolved_reason", "reported_regions_tag", "reported_regions_study", "reported_regions_series", "reported_focus_tag", "reported_focus_study", "reported_focus_series", "reported_focus_not_adopted", "reported_terms_series", "tag_demoted_as_constant"]
g = o.groupby(KEY, sort=True)
u = g[INFO].first().join(g.agg(n_series=("SeriesInstanceUID", "size"), patients=("patient", lambda s: tuple(sorted(set(s)))))).reset_index()
u["cid"] = ["\x1f".join(r) for r in u[KEY].itertuples(index=False, name=None)]
# near-duplicates: same collection, tag, exam name without digits, and anatomical content of the series text
u["signature"] = [(a, b, re.sub(r"\d+", "", norm(c)), d) for a, b, c, d in zip(u.collection_id, u.BodyPartExamined, u.StudyDescription, u.reported_terms_series)]
u["h"] = [h("pick", c) for c in u.cid]

has = lambda r: u.inferred_regions.map(lambda v: r in v.split("; "))
rule = lambda x: u.collection_rules.map(lambda v: x in v.split("; "))
prostate = u.inferred_imaging_focus.str.contains("prostate") | u.collection_id.str.startswith("prostate")
# category, sub-category, number of cases, membership. Rarest first: a case is counted in the first category that picks it.
S = [
    ("rare region", "neck", 3, has("neck")), ("rare region", "chest", 5, has("chest")), ("rare region", "upper limb", 8, has("upper_limb")), ("rare region", "lower limb", 9, has("lower_limb")), ("rare region", "spine", 9, has("spine")),
    ("TSPINE override", "breast trials", 6, rule("M-TRIAL-TSPINE")),
    ("other collection correction", "sarcoma protocol name", 5, rule("M-SARCOMA-PROTOCOL-NAME")), ("other collection correction", "ea1141 tag", 2, rule("M-EA1141-TAG")), ("other collection correction", "biopsy import label", 2, rule("M-BIOPSY-IMPORT-LABEL")),
    ("other collection correction", "biopsy tag", 1, rule("M-BIOPSY-TAG")), ("other collection correction", "ispy1 protocol folder", 1, rule("M-ISPY1-PROTOCOL-FOLDER")), ("other collection correction", "ispy1 coil name", 1, rule("M-ISPY1-PELVIC-COIL")),
    ("other collection correction", "upenn spine folder", 1, rule("M-UPENN-SPINE-FOLDER")), ("other collection correction", "upenn CSPINE tag", 1, rule("M-UPENN-CSPINE")),
    ("constant tag only", "human", 9, u.evidence_type == "constant_tag_only"),
    ("unresolved", "several regions in study", 6, u.unresolved_reason.str.startswith("U1")), ("unresolved", "tag and study conflict", 5, u.unresolved_reason.str.startswith("U2")), ("unresolved", "whole-body station", 1, u.unresolved_reason.str.startswith("U4")), ("unresolved", "no evidence", 6, u.unresolved_reason.str.startswith("U5")),
    ("multi-region", "junction structure", 4, u.multi_region_basis == "junction_structure"), ("multi-region", "explicitly named", 4, u.multi_region_basis == "explicitly_named"),
    ("series text over other fields", "any", 6, u.decision_rule == "D12"),
    ("collection protocol only", "no override", 14, (u.evidence_type == "collection_protocol") & ~u.metadata_override),
    ("non-prostate pelvis", "any", 14, has("pelvis") & ~prostate), ("abdomen", "any", 16, has("abdomen")),
    ("apparently reliable", "fields agree", 11, u.decision_rule.isin(["D10", "D20"]) & (u.field_conflicts == "")),
]
u["all_categories"] = ["; ".join(f"{a}: {b}" for a, b, _, m in S if m[i]) for i in u.index]
picked, sig, exam, coll, pats = {}, set(), {}, {}, set()
log = []
for cat, sub, n, m in S:
    pool, here = u[m], {}
    for k in range(n):
        free = [r for r in pool.itertuples() if r.Index not in picked]
        if not free: break
        # diversity, in this order: new text pattern, collection little used in this category, new exam name, new patient, collection little used overall, hash
        r = min(free, key=lambda r: (r.signature in sig, here.get(r.collection_id, 0), exam.get((r.collection_id, r.signature[2]), 0), all(p in pats for p in r.patients), coll.get(r.collection_id, 0), r.h))
        pt = min(r.patients, key=lambda p: (p in pats, h("patient", p)))
        picked[r.Index] = (cat, sub, pt); sig.add(r.signature); e = (r.collection_id, r.signature[2]); exam[e] = exam.get(e, 0) + 1
        coll[r.collection_id] = coll.get(r.collection_id, 0) + 1; here[r.collection_id] = here.get(r.collection_id, 0) + 1; pats.add(pt)
    log.append([cat, sub, n, len(pool), pool.collection_id.nunique(), sum(here.values()), len(here)])
k = u.loc[list(picked)].copy(); k[["sampling_category", "sampling_subcategory", "representative_patient"]] = [picked[i] for i in k.index]
k["order"] = [h("order", c) for c in k.cid]; k = k.sort_values("order").reset_index(drop=True); k.insert(0, "case_id", [f"CASE-{i + 1:03d}" for i in range(len(k))])
s = o.merge(k[["case_id", *KEY]], on=KEY)
rep = s.merge(k[["case_id", "representative_patient"]], on="case_id"); rep = rep[rep.patient == rep.representative_patient].assign(x=lambda d: [h("series", v) for v in d.SeriesInstanceUID]).sort_values("x").groupby("case_id").first()
k["representative_SeriesInstanceUID"] = k.case_id.map(rep.SeriesInstanceUID); k["representative_PatientID"] = k.case_id.map(rep.PatientID); k["n_patient_ids"] = k.patients.map(len)


def save(d, p, bom=False):
    p.parent.mkdir(parents=True, exist_ok=True); d.to_csv(p, index=False, lineterminator="\n", encoding="utf-8-sig" if bom else "utf-8"); print(p.name, len(d))


# ---- blinded reviewer package ---------------------------------------------------------------------
P = OUT / "blinded_reviewer_package"
cases = k[REVIEWER_COLUMNS].copy()
for c in KEY[1:]: cases[c] = cases[c].where(cases[c] != "", "[missing]")
save(cases, P / "03_cases.csv", True)
ci = pd.read_parquet(Path(idc_index_data.__file__).parent / "collections_index.parquet").set_index("collection_id")
doc = pd.read_csv(A / "collection_anatomical_context.csv", keep_default_na=False).set_index("collection_id")
# wording that compares documentation with the metadata is removed; only what the documentation states is kept
FACT = {"covid_19_ny_sbu": "Description names chest radiographs, chest CT and brain MRI", "cptac_sar": "Not stated", "acrin_nsclc_fdg_pet": "PET/CT trial in lung cancer; MRI not described"}
text = lambda t: re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", t or ""))).strip()
ctx = pd.DataFrame([{"collection_id": c, "species": doc.species[c], "cancer_types": ci.cancer_types[c], "tumor_locations": ci.tumor_locations[c], "imaging_described_in_documentation": FACT.get(c, doc.documented_imaged_anatomy_or_protocol[c]), "official_description": text(ci.description[c])} for c in sorted(set(k.collection_id))])
save(ctx, P / "04_collection_context.csv", True)
resp = ["case_id", "status", "regions", "possible_regions", "multi_region_type", "imaging_focus", "main_information", "fields_contradict", "certainty", "comment"]
save(pd.DataFrame([[c] + [""] * (len(resp) - 1) for c in k.case_id], columns=resp), P / "05_response_template.csv", True)
L = ["# Anatomical regions and imaging focus", "", "Use only the ids in the first column.", "", "## Regions", "", "| id | Name | Includes | Boundary |", "|---|---|---|---|"]
L += [f"| `{r['id']}` | {r['name']} | {r['includes']} | {REV} |" for r in C.tax["region"] for REV in [{"spine": "Used for dedicated spine exams. The surrounding part of the trunk is not added.", "limb_unspecified": "Use only if upper or lower limb cannot be told."}.get(r["id"], r["boundary"])]]
L += ["", "There is no whole-body region. A whole-body exam consists of several stations; name the region of the series if it can be told.", "", "A structure that lies across two regions is recorded with both: hip = `pelvis; lower_limb`, brachial plexus = `neck; chest`.", "", "## Imaging focus", "", "| id | Name | Possible regions |", "|---|---|---|"]
L += [f"| `{t}` | {v[0]} | {', '.join(v[1])} |" for t, v in C.tax["target"].items()]
(P / "02_taxonomy.md").write_text("\n".join(L) + "\n", encoding="utf-8", newline="\n")

# ---- private key ------------------------------------------------------------------------------------
Q = OUT / "private_comparison_key"
save(k[["case_id", "sampling_category", "sampling_subcategory", "all_categories", *KEY, "representative_SeriesInstanceUID", "representative_PatientID", "n_series", "n_patient_ids", *INFO]], Q / "comparison_key.csv")
save(s[["case_id", "collection_id", "PatientID", "StudyInstanceUID", "SeriesInstanceUID"]].sort_values(["case_id", "SeriesInstanceUID"]), Q / "case_series_uids.csv")
save(pd.DataFrame(log, columns=["sampling_category", "sampling_subcategory", "target", "combinations_available", "collections_available", "selected", "collections_selected"]), Q / "selection_summary.csv")
print("cases", len(k), "collections", k.collection_id.nunique(), "representative patient ids", k.representative_patient.nunique(), "distinct signatures", k.signature.nunique(), "series behind cases", len(s))
