"""Validate the returned AI-review batches, unblind, apply the frozen visual criteria (protocol section 5)
as a screening category, and build the targeted researcher-review package. Response files are read only.
Run: .venvs/cohortchar-idc25/Scripts/python.exe -I -B 08_consolidate_ai_review.py"""
import sys, zipfile; from pathlib import Path; from collections import Counter
sys.path.insert(0, str(Path(__file__).resolve().parent))
from paths import *
BAT = VIS / "ai_review_batches"; OUT = VIS / "consolidation"; OUT.mkdir(exist_ok=True)
A = {m["volume_code"]: m for m in read(ACTIVE)}; idx = read(BAT / "batch_index.csv")
before = {p: sha256(p) for p in sorted((BAT / "responses").glob("*"))}
ABDQ = ["liver", "spleen", "kidney_right", "kidney_left", "stomach", "pancreas", "gallbladder", "inferior_vena_cava"]
PELQ = ["urinary_bladder", "sacrum", "hip_bones", "femurs", "gluteal_muscles", "iliopsoas"]
MEAN = ("complete", "partial_meaningful")
VALID = dict(observed_region={"abdomen", "pelvis", "abdomen_and_pelvis", "other", "uncertain"}, dedicated_prostate_exam={"yes", "no", "uncertain"}, focus={"broad_regional", "organ_focused", "uncertain"},
             artefact_level={"none_or_mild", "moderate", "severe", "uncertain"}, reconstruction_problem={"yes", "no", "uncertain"}, suggestion={"accept", "reject", "uncertain"}, confidence={"high", "medium", "low"},
             shared_structure_in_both={"yes", "no", "uncertain"}, shift_between_T1_and_T2={"none", "small", "large", "uncertain"})
SV = {"complete", "partial_meaningful", "partial_limited", "not_visible", "surgically_absent", "not_applicable", "uncertain"}

# 1. validation
val, V, P = [], {}, {}
for b in idx:
    t, r = read(BAT / b["response_template"]), read(BAT / b["expected_response_file"]); tc, rc = list(t[0]), list(r[0]); key = tc[0]; issues = Counter()
    if tc != rc: issues["columns differ"] += 1
    if [x[key] for x in t] != [x[key] for x in r]: issues["rows or codes differ"] += 1
    st = [c for c in tc if c not in VALID and c not in ("volume_code", "pair_code", "T1", "T2", "sheets_provided", "sheets_inspected", "shared_structure", "notes")]
    for a, x in zip(t, r):
        issues["prefilled value changed"] += sum(bool(a[k]) and a[k] != x[k] for k in tc)
        issues["empty cell"] += sum(not x[k].strip() for k in rc if k != "pair_code")
        issues["invalid category"] += sum(x[k] not in VALID[k] for k in rc if k in VALID) + sum(x[k] not in SV for k in st)
        prov, insp = x["sheets_provided"].split(";"), [s.strip() for s in x["sheets_inspected"].split(";")]
        if prov != insp:
            if sorted(Path(s).stem for s in prov) == sorted(Path(s).stem for s in insp): issues["sheet extension differs, normalized"] += 1; x["sheets_inspected"] = ";".join(prov)
            else: issues["inspected sheets differ"] += 1
        (V if b["kind"] == "volumes" else P)[x[key]] = x | dict(batch=b["batch"])
    val.append(dict(batch=b["batch"], rows_expected=len(t), rows_returned=len(r), response_sha256=sha256(BAT / b["expected_response_file"])) | {k: issues.get(k, 0) for k in ("columns differ", "rows or codes differ", "prefilled value changed", "empty cell", "invalid category", "sheet extension differs, normalized", "inspected sheets differ")})
assert sorted(V) == sorted(A) and len(P) == 20, "every volume and pair exactly once"
write(OUT / "response_validation.csv", val)

# 2-3. unblind, internal consistency, screening category under the frozen criteria
def obs_has(region, x): return (region == "abdomen" and x in ("abdomen", "abdomen_and_pelvis")) or (region == "pelvis" and x in ("pelvis", "abdomen_and_pelvis"))
cons, vol = [], []
for c in sorted(V):
    r, m = V[c], A[c]; intended = "abdomen" if m["sampling_row"].startswith("abd") else "pelvis"; q = ABDQ if intended == "abdomen" else PELQ; qm = [k for k in q if r[k] in MEAN]
    flags = []
    if not obs_has(intended, r["observed_region"]): flags.append(f"observed region {r['observed_region']} is not the intended {intended}")
    if r["dedicated_prostate_exam"] != "no": flags.append(f"dedicated prostate exam {r['dedicated_prostate_exam']}")
    if not qm: flags.append("no qualifying structure of the intended region with meaningful coverage")
    if r["artefact_level"] == "severe": flags.append("severe artefacts")
    # internal contradictions in the AI row
    obs_regions = [g for g in ("abdomen", "pelvis") if obs_has(g, r["observed_region"])]
    na_bad = [k for g, ks in (("abdomen", ABDQ), ("pelvis", PELQ)) if g in obs_regions for k in ks if r[k] == "not_applicable"]
    if na_bad: cons.append(dict(code=c, issue="not_applicable inside observed region", detail=";".join(na_bad)))
    if r["suggestion"] == "accept" and (r["observed_region"] in ("other", "uncertain") or r["artefact_level"] == "severe" or r["dedicated_prostate_exam"] == "yes"): cons.append(dict(code=c, issue="accept against the AI's own region or artefact answer", detail=""))
    if r["suggestion"] == "accept" and not obs_has(intended, r["observed_region"]): cons.append(dict(code=c, issue="AI accept although observed region differs from the intended region (AI was blind to it)", detail=f"{intended} -> {r['observed_region']}"))
    if r["reconstruction_problem"] != "no" and r["suggestion"] == "accept": cons.append(dict(code=c, issue=f"reconstruction_problem {r['reconstruction_problem']} with accept; automated slice-order, spacing and missing-slice checks passed", detail=""))
    region_fail = r["observed_region"] == "other" or (r["observed_region"] in ("abdomen", "pelvis") and r["observed_region"] != intended)
    cat = "potential_rejection" if region_fail or r["dedicated_prostate_exam"] == "yes" or not qm or r["artefact_level"] == "severe" else "targeted_review" if flags or r["suggestion"] != "accept" else "accept_supported"
    vol.append(dict(volume_code=c, pair_code=m["pair_code"], batch=r["batch"], intended_region=intended, intended_plane=m["acquisition_plane"], weighting=m["weighting"], collection_id=m["collection_id"], series_description=m["SeriesDescription"], study_description=m["StudyDescription"], body_part_examined=m["BodyPartExamined"])
               | {k: r[k] for k in r if k not in ("volume_code", "pair_code", "batch", "sheets_provided")} | dict(qualifying_meaningful=";".join(qm), n_qualifying_meaningful=len(qm), screening_flags="; ".join(flags), screening_category=cat,
               researcher_decision="", researcher_reason="", reviewer="", review_date=""))
vd = {v["volume_code"]: v for v in vol}
pairs = []
for p in sorted(P):
    r = P[p]; t1, t2 = vd[r["T1"]], vd[r["T2"]]; intended = t1["intended_region"]; q = ABDQ if intended == "abdomen" else PELQ
    both = [k for k in q if t1[k] in MEAN and t2[k] in MEAN]; claimed = [s for s in r["shared_structure"].split(";") if s]
    unsupported = [s for s in claimed if s in ABDQ + PELQ and not (V[r["T1"]][s] in MEAN and V[r["T2"]][s] in MEAN)]
    if unsupported: cons.append(dict(code=p, issue="pair shared structure not meaningful in both volume rows", detail=";".join(unsupported)))
    mem = {t1["screening_category"], t2["screening_category"]}
    cat = "potential_rejection" if "potential_rejection" in mem or not both else "targeted_review" if r["suggestion"] != "accept" or "targeted_review" in mem else "accept_supported"
    pairs.append(dict(pair_code=p, T1=r["T1"], T2=r["T2"], batch=r["batch"], intended_region=intended, collection_id=t1["collection_id"]) | {k: r[k] for k in ("sheets_inspected", "shared_structure_in_both", "shared_structure", "shift_between_T1_and_T2", "suggestion", "confidence", "notes")}
                 | dict(qualifying_meaningful_in_both_volume_rows=";".join(both), T1_category=t1["screening_category"], T2_category=t2["screening_category"], screening_category=cat, researcher_decision="", researcher_reason="", reviewer="", review_date=""))
write(OUT / "consolidated_volumes.csv", vol); write(OUT / "consolidated_pairs.csv", pairs); write(OUT / "consistency_findings.csv", cons or [dict(code="", issue="none", detail="")])

# 4. targeted review: frozen criterion, recommended disposition, sheets
img = {}; [img.setdefault(x["volume_code"] or x["pair_code"], []).append(x["file"]) for x in read(VIS / "image_index.csv")]
CRIT = dict(region="Section 5, Region: images show the intended region; reject other region or dedicated prostate examination",
            pair="Section 5, Pair: at least one qualifying structure meaningful in both volumes; uncertain leads to a second look, not replacement")
REC = {  # screening recommendation per flagged case; researcher decides
    "region_other": ("potential_rejection", "reject (region)", "AI sees thigh only, no pelvic cavity; the only meaningful qualifying structure is the femur. Metadata say pelvis but the collection is sarcoma, and the extent fits a limb slab", "acquired + cross sheets; open the NIfTI if the upper edge reaches the hip joint"),
    "region_abdomen": ("potential_rejection", "reject (region), or accept if the researcher judges the pelvis to be shown", "AI sees kidneys, liver, spleen and stomach, with only the upper sacrum and iliac crests at the lower edge. Study says pelvis, BodyPartExamined says kidney", "cross sheet (coronal) for the inferior extent; acquired sheets 1-2"),
    "prostate": ("targeted_review", "accept, after confirming", "AI could not exclude a dedicated prostate exam from a narrow midline sagittal slab. The metadata describe a bladder or rectal exam (no prostate exam), and pelvic qualifying structures are meaningful", "midline acquired slices; study description in this table"),
    "shift": ("targeted_review", "accept; record the shift", "AI saw a large superior-inferior organ offset between T1 and T2. Both share the same frame of reference; matched levels are placed in patient coordinates, so the offset is most likely breath-hold position. Shift is not a frozen criterion, and the shared structures are meaningful in both", "matched sheet"),
}
tr = []
for v in vol:
    if v["screening_category"] == "accept_supported": continue
    k = "region_other" if v["observed_region"] == "other" else "region_abdomen" if v["observed_region"] == "abdomen" and v["intended_region"] == "pelvis" else "prostate"
    assert k != "prostate" or v["dedicated_prostate_exam"] == "uncertain", v["volume_code"]
    cat, rec, why, need = REC[k]
    tr.append(dict(case=v["volume_code"], pair_code=v["pair_code"], intended=f"{v['intended_region']} {v['intended_plane']} {v['weighting']}", observed=v["observed_region"], collection_id=v["collection_id"], study_description=v["study_description"], series_description=v["series_description"], category=cat, reason=v["screening_flags"] or f"AI suggestion {v['suggestion']}",
                   ai_observations=f"suggestion {v['suggestion']} ({v['confidence']}); meaningful: {v['qualifying_meaningful'] or 'none'}; {v['notes']}", frozen_criterion=CRIT["region"], recommended_disposition=rec, rationale=why, sheets=";".join(Path(f).name for f in img[v["volume_code"]]), additional_views=need))
for p in pairs:
    if p["screening_category"] == "accept_supported": continue
    if p["screening_category"] == "potential_rejection":
        tr.append(dict(case=p["pair_code"], pair_code=p["pair_code"], intended=f"{p['intended_region']} axial T1/T2", observed=f"{vd[p['T1']]['observed_region']} / {vd[p['T2']]['observed_region']}", collection_id=p["collection_id"], study_description=vd[p["T1"]]["study_description"], series_description="", category="potential_rejection", reason=f"follows its volumes {p['T1']} and {p['T2']}",
                       ai_observations=f"suggestion {p['suggestion']} ({p['confidence']}); shared {p['shared_structure']}; {p['notes']}", frozen_criterion=CRIT["region"] + "; " + CRIT["pair"], recommended_disposition="decided by its volumes", rationale="A pair is usable only if both volumes are", sheets=Path(img[p["pair_code"]][0]).name, additional_views="volume sheets of both members"))
    else:
        cat, rec, why, need = REC["shift"]
        tr.append(dict(case=p["pair_code"], pair_code=p["pair_code"], intended=f"{p['intended_region']} axial T1/T2", observed=f"{vd[p['T1']]['observed_region']} / {vd[p['T2']]['observed_region']}", collection_id=p["collection_id"], study_description=vd[p["T1"]]["study_description"], series_description="", category=cat, reason=f"AI suggestion {p['suggestion']}; shift {p['shift_between_T1_and_T2']}",
                       ai_observations=f"shared {p['shared_structure']}; {p['notes']}", frozen_criterion=CRIT["pair"], recommended_disposition=rec, rationale=why, sheets=Path(img[p["pair_code"]][0]).name, additional_views=need))
for x in tr: x |= dict(researcher_decision="", researcher_reason="")
write(OUT / "targeted_review.csv", tr)
z = OUT / "targeted_review.zip"; files = sorted({f for x in tr for c in ([x["case"]] if x["case"].startswith("MR") else [x["case"], *[v for v in (P[x["case"]]["T1"], P[x["case"]]["T2"])]]) for f in img[c]})
with zipfile.ZipFile(z, "w") as f:
    put = lambda n, d: f.writestr(zipfile.ZipInfo(f"targeted_review/{n}", (2026, 12, 14, 0, 0, 0)), d, zipfile.ZIP_DEFLATED)
    put("README.md", (OUT / "targeted_review_README.md").read_bytes()); put("targeted_review.csv", (OUT / "targeted_review.csv").read_bytes())
    for p in files: put(f"images/{Path(p).name}", (VIS / p).read_bytes())
with zipfile.ZipFile(z) as f: assert f.testzip() is None; ids = {m[k] for m in A.values() for k in ("PatientID", "StudyInstanceUID", "SeriesInstanceUID", "crdc_series_uuid") if len(m[k]) > 4}; assert not any(i.encode() in f.read(n) for n in f.namelist() for i in ids)
assert before == {p: sha256(p) for p in sorted((BAT / "responses").glob("*"))}, "responses changed"
print(Counter(v["screening_category"] for v in vol), Counter(p["screening_category"] for p in pairs), len(tr), "review rows,", len(files), "sheets,", round(z.stat().st_size / 1e6, 1), "MB", sha256(z)); print(len(cons), "consistency findings")
