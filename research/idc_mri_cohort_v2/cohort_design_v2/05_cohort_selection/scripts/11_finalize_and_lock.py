"""Validate the round-2 AI responses, record the final researcher decisions, verify every frozen rule and file hash, and write the cohort lock.
Response files, earlier decisions, consolidated tables and replacement records are read only. Writes new files; the active manifest gets visual_qc=accepted.
Run: .venvs/cohortchar-idc25/Scripts/python.exe -I -B 11_finalize_and_lock.py"""
import sys, json, shutil, datetime, statistics as S; from pathlib import Path; from collections import Counter
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "04_cohort_design/scripts")); sys.path.insert(1, str(Path(__file__).resolve().parent))
from draw import *
import paths as W
LOCK = W.STEP / "lock"; LOCK_ID = "idc-mri-cohort-C-lock-1"; BAT = W.VIS / "ai_review_batches"; CON = W.VIS / "consolidation"; now = datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")
assert not (LOCK / "cohort_lock.json").exists(), "already locked"
VALID = dict(observed_region={"abdomen", "pelvis", "abdomen_and_pelvis", "other", "uncertain"}, dedicated_prostate_exam={"yes", "no", "uncertain"}, focus={"broad_regional", "organ_focused", "uncertain"}, artefact_level={"none_or_mild", "moderate", "severe", "uncertain"},
             reconstruction_problem={"yes", "no", "uncertain"}, suggestion={"accept", "reject", "uncertain"}, confidence={"high", "medium", "low"}, shared_structure_in_both={"yes", "no", "uncertain"}, shift_between_T1_and_T2={"none", "small", "large", "uncertain"})
SV = {"complete", "partial_meaningful", "partial_limited", "not_visible", "surgically_absent", "not_applicable", "uncertain"}; FIX = {"volume_code", "pair_code", "T1", "T2", "sheets_provided", "sheets_inspected", "shared_structure", "notes"}

# 1. validate REPL_R2 responses against their templates
val, R2 = [], {}
for k in ("volumes", "pairs"):
    t, r = W.read(BAT / f"templates/response_REPL_R2_{k}.csv"), W.read(BAT / f"responses/response_REPL_R2_{k}.csv"); tc = list(t[0]); key = tc[0]; iss = Counter()
    iss["columns differ"] += list(r[0]) != tc; iss["rows or codes differ"] += [x[key] for x in t] != [x[key] for x in r]
    for a, x in zip(t, r):
        iss["prefilled value changed"] += sum(bool(a[c]) and a[c] != x[c] for c in tc); iss["empty cell"] += sum(not x[c].strip() for c in tc if c != "pair_code")
        iss["invalid category"] += sum(x[c] not in VALID[c] for c in tc if c in VALID) + sum(x[c] not in SV for c in tc if c not in VALID and c not in FIX)
        iss["inspected sheets differ"] += x["sheets_provided"].split(";") != [s.strip() for s in x["sheets_inspected"].split(";")]; R2[x[key]] = x
    val.append(dict(batch=f"REPL_R2_{k}", rows_expected=len(t), rows_returned=len(r), response_sha256=sha256(BAT / f"responses/response_REPL_R2_{k}.csv")) | {c: iss.get(c, 0) for c in ("columns differ", "rows or codes differ", "prefilled value changed", "empty cell", "invalid category", "inspected sheets differ")})
assert all(not any(v[c] for c in v if c not in ("batch", "rows_expected", "rows_returned", "response_sha256")) for v in val), val
W.write(CON / "response_validation_round2.csv", val)

# 2. final researcher decisions (round 1 file kept as it is)
dec2 = [dict(code=c, kind="volume", decision="accept", reason="replacement round 2; screening supported; researcher approved") for c in ("MR066", "MR067", "MR068", "MR069")]
dec2 += [dict(code="MR070", kind="volume", decision="accept", reason="targeted visual review confirms pelvic anatomy and meaningful bladder coverage; metadata support pelvic imaging, insufficient evidence of a dedicated prostate examination; restricted field of view and uncertain examination focus recorded")]
dec2 += [dict(code=p, kind="pair", decision="accept", reason="replacement round 2; shared qualifying structures in both; researcher approved") for p in ("PAIR21", "PAIR22")]
[x.update(decided_by="researcher", recorded_utc=now, basis="AI-assisted screening + researcher review; not expert anatomical validation") for x in dec2]; W.write(W.VIS / "researcher_visual_qc_decisions_round2.csv", dec2)
dec = {x["code"]: x for x in W.read(W.VIS / "researcher_visual_qc_decisions_round1.csv") + dec2}

# 3. final consolidated tables: every screened volume and pair, with final decision and status
PEND = W.SEL / "active_cohort_manifest_round2_pending.csv"; A0 = W.read(PEND if PEND.exists() else W.ACTIVE); act = {m["volume_code"] for m in A0}; allm = {m["volume_code"]: m for m in W.read(W.SEL / "initial_selection_manifest.csv") + W.read(W.SEL / "replacement_round1.csv") + W.read(W.SEL / "replacement_round2.csv")}
cv = W.read(CON / "consolidated_volumes.csv"); cp = W.read(CON / "consolidated_pairs.csv"); cols = list(cv[0]); pcols = list(cp[0])
for c in sorted(r for r in R2 if r.startswith("MR")):
    m, x = allm[c], R2[c]; cv.append(dict.fromkeys(cols, "") | dict(volume_code=c, pair_code=m["pair_code"], batch="REPL_R2", intended_region=m["sampling_row"].split()[0], intended_plane=m["acquisition_plane"], weighting=m["weighting"], collection_id=m["collection_id"], series_description=m["SeriesDescription"], study_description=m["StudyDescription"], body_part_examined=m["BodyPartExamined"]) | {k: x[k] for k in x if k in cols and k not in ("volume_code", "pair_code")})
for p in sorted(r for r in R2 if r.startswith("PAIR")): x = R2[p]; cp.append(dict.fromkeys(pcols, "") | dict(batch="REPL_R2", intended_region="pelvis", collection_id=allm[x["T1"]]["collection_id"]) | {k: x[k] for k in x if k in pcols})
apairs = {m["pair_code"] for m in A0 if m["pair_code"]}
for v in cv: d = dec[v["volume_code"]]; v |= dict(researcher_decision=d["decision"], researcher_reason=d["reason"], reviewer="researcher", review_date=d["recorded_utc"][:10], cohort_status="active" if v["volume_code"] in act else "rejected (visual QC)")
for p in cp: d = dec[p["pair_code"]]; p |= dict(researcher_decision=d["decision"], researcher_reason=d["reason"], reviewer="researcher", review_date=d["recorded_utc"][:10], cohort_status="active" if p["pair_code"] in apairs else "rejected (visual QC)")
W.write(CON / "final_volumes.csv", cv); W.write(CON / "final_pairs.csv", cp)

# 4. active manifest: all accepted (previous state kept)
PEND.exists() or shutil.copyfile(W.ACTIVE, PEND)
A = [m | dict(visual_qc="accepted") for m in A0]; W.write(W.ACTIVE, A)
assert all(dec[m["volume_code"]]["decision"] == "accept" for m in A) and all(dec[p]["decision"] == "accept" for p in apairs) and len(A) == 64 and len(apairs) == 20

# 5. design rules: replay the draw state from the active manifest and run every frozen check
d = Draw(PROT["selection"]["seed"]); places = d.run(); by = {}; [by.setdefault(m["place"].zfill(2), []).append(m) for m in A]
for p in places: u = tuple(m["SeriesInstanceUID"] for m in by[p["place"]]); g = by[p["place"]][0]["person_group"]; assert u in d.units[g, p["row"]]; p["person"], p["unit"] = g, u
check(d, places); assert len({m["SeriesInstanceUID"] for m in A}) == 64 and len({m["PatientID"] for m in A}) == 44 and len({m["volume_code"] for m in A}) == 64
for pc in apairs: two = [m for m in A if m["pair_code"] == pc]; assert len(two) == 2 and two[0]["StudyInstanceUID"] == two[1]["StudyInstanceUID"] and {m["weighting"] for m in two} == {"T1", "T2"}
cap = Counter(m["collection_id"] for m in {m["place"]: m for m in A}.values()); assert max(cap.values()) <= PROT["selection"]["collection_cap"]

# 6. technical QC, model input and integrity of every active file
qc = {r["volume_code"]: r for n in ("initial", "replacement_round1", "replacement_round2") for r in W.read(W.QC / f"technical_qc_volumes_{n}.csv")}; pq = {r["pair_code"]: r for n in ("initial", "replacement_round1", "replacement_round2") for r in W.read(W.QC / f"technical_qc_pairs_{n}.csv")}
assert all(qc[m["volume_code"]]["status"] == "pass" for m in A) and all(pq[p]["status"] == "pass" and pq[p]["same_frame_of_reference"] == "True" for p in apairs)
assert len({qc[m["volume_code"]]["pixel_sha256"] for m in A}) == 64, "identical volumes"
mi = {M: {r["volume_code"]: r for f in ("", "_replacement_round2") for r in W.read(W.QC / f"model_input_{M}{f}.csv")} for M in ("totalseg", "mrseg", "vibeseg", "impactseg")}
assert all(mi[M][m["volume_code"]]["status"] == "pass" for M in mi for m in A)
files = {}
for n in ("initial", "replacement_round1", "replacement_round2"): files |= {r["file"]: r for r in W.read(W.STEP / f"retrieval/download_files_{n}.csv")}
dcm, rows, nbytes = Counter(), [], Counter()
for m in A:
    uid = m["SeriesInstanceUID"]; rec = sorted(f for f, r in files.items() if r["SeriesInstanceUID"] == uid); local = sorted(p.relative_to(W.PROJECT).as_posix() for p in (W.RAW / uid).rglob("*") if p.is_file())
    assert rec == local and len(rec) == int(m["instance_count"]), uid
    for f in rec: assert sha256(W.PROJECT / f) == files[f]["sha256"], f; dcm[uid] += 1; nbytes["dicom"] += int(files[f]["bytes"])
    q = qc[m["volume_code"]]; assert sha256(W.PROJECT / q["nifti_file"]) == q["nifti_sha256"]; nbytes["nifti"] += int(q["nifti_bytes"])
    rows.append(dict(volume_code=m["volume_code"], pair_code=m["pair_code"], place=m["place"], sampling_row=m["sampling_row"], provenance=m["provenance"], collection_id=m["collection_id"], PatientID=m["PatientID"], StudyInstanceUID=m["StudyInstanceUID"], SeriesInstanceUID=uid, crdc_series_uuid=m["crdc_series_uuid"],
                     weighting=m["weighting"], acquisition_plane=m["acquisition_plane"], selected_in="initial draw" if m["volume_code"] in {x["volume_code"] for x in W.read(W.SEL / "initial_selection_manifest.csv")} else ("replacement round 1" if m["volume_code"] == "MR065" else "replacement round 2"),
                     technical_qc="pass", visual_qc="accepted", dicom_files=len(rec), dicom_series_sha256=hashlib.sha256("\n".join(files[f]["sha256"] for f in rec).encode()).hexdigest(), nifti_file=q["nifti_file"], nifti_sha256=q["nifti_sha256"], pixel_sha256=q["pixel_sha256"], license=m["license_short_name"], source_DOI=m["source_DOI"]))
LOCK.mkdir(exist_ok=True); W.write(LOCK / "cohort_lock_manifest.csv", rows)

# 7. rejected and superseded volumes (files kept on disk, not evaluation data)
log = W.read(W.SEL / "replacement_log.csv"); rej = []
for r in log:
    q = qc[r["rejected_volume"]]; rej.append(dict(volume_code=r["rejected_volume"], SeriesInstanceUID=r["rejected_series"], round=r["round"], stage="technical QC" if r["round"] == "1" else "visual QC", reason=r["reason"], replaced_by=r["replacement_volume"], replacement_kind=r["replacement_kind"], nifti_file=q["nifti_file"], status="rejected; not evaluation data"))
W.write(LOCK / "rejected_and_superseded.csv", rej)

# 8. derived final summaries for the report
G = lambda m: "abdomen" if m["sampling_row"].startswith("abd") else "pelvis"; summ = {}
for g in ("abdomen", "pelvis"):
    M = [m for m in A if G(m) == g]; Q = [qc[m["volume_code"]] for m in M]
    summ[g] = dict(n=len(M), field=dict(Counter(m["field_strength_T"] for m in M)), manufacturer=dict(Counter(m["manufacturer_group"] for m in M)), acquisition=dict(Counter(m["acquisition_type"] for m in M)), contrast=dict(Counter(m["contrast_state"] for m in M)),
                   spacing=(S.median(float(q["slice_spacing_mm"]) for q in Q), min(float(q["slice_spacing_mm"]) for q in Q), max(float(q["slice_spacing_mm"]) for q in Q)), weighting=dict(Counter(m["weighting"] for m in M)), plane=dict(Counter(m["acquisition_plane"] for m in M)))
obs = dict(impactseg_coverage_below_099={c: float(r["native_covered_by_model_grid"]) for c, r in mi["impactseg"].items() if c in act and r["native_covered_by_model_grid"] and float(r["native_covered_by_model_grid"]) < .99},
           vibeseg_max_above_10000=sorted(c for c, r in mi["vibeseg"].items() if c in act and "10,000" in r["note"]), common_rescale_recorded=sorted(c for c in act if qc[c]["rescale"] and qc[c]["rescale"] != "1/0"),
           max_voxel_displacement_mm=max(float(qc[c]["max_voxel_displacement_mm"]) for c in act), pair_shared_extent=(min(float(pq[p]["shared_extent"]) for p in apairs), max(float(pq[p]["shared_extent"]) for p in apairs)),
           collections=len(cap), collection_patients=dict(cap.most_common()), provenance_patients=dict(Counter(m["provenance"] for m in {m["place"]: m for m in A}.values())), storage_bytes=dict(nbytes), dicom_files=sum(dcm.values()))
json.dump(dict(by_region=summ, observations=obs), open(LOCK / "final_cohort_summary.json", "w"), indent=1, default=str)

# 9. the lock
for f in ("selection_and_qc_protocol.md", "freeze_manifest.csv"): shutil.copyfile(W.DESIGN / "protocol" / f, LOCK / f)
shutil.copyfile(W.DESIGN / "config/protocol.toml", LOCK / "protocol.toml")
fm = {r["file"]: r["sha256"] for r in W.read(W.DESIGN / "protocol/freeze_manifest.csv")}; assert all(sha256(W.DESIGN / f) == h for f, h in fm.items()), "frozen design files changed"
recs = ["selection/initial_selection_manifest.csv", "selection/active_cohort_manifest.csv", "selection/replacement_log.csv", "selection/replacement_round1.csv", "selection/replacement_round2.csv", "selection/selection_record.json",
        "visual_qc/researcher_visual_qc_decisions_round1.csv", "visual_qc/researcher_visual_qc_decisions_round2.csv", "visual_qc/consolidation/final_volumes.csv", "visual_qc/consolidation/final_pairs.csv",
        "lock/cohort_lock_manifest.csv", "lock/rejected_and_superseded.csv", "lock/final_cohort_summary.json", "lock/selection_and_qc_protocol.md", "lock/protocol.toml", "lock/freeze_manifest.csv"]
lock = dict(lock_id=LOCK_ID, locked_utc=now, idc_version="v25", design="C", design_commit="fe0f510a318c32787878dc6e72a46161c28d11aa", seed=PROT["selection"]["seed"], frame_sha256=PROT["frame_sha256"],
            protocol_sha256=fm["protocol/selection_and_qc_protocol.md"], protocol_toml_sha256=fm["config/protocol.toml"], volumes=64, pairs=20, patients=44, collections=len(cap),
            evaluation_data="the 64 volumes in cohort_lock_manifest.csv only; rejected and superseded volumes stay on disk and are listed in rejected_and_superseded.csv",
            visual_qc_basis="AI-assisted screening plus researcher decisions; not expert anatomical validation", records={f: sha256(W.STEP / f) for f in recs})
(LOCK / "cohort_lock.json").write_text(json.dumps(lock, indent=1), encoding="utf-8"); print(LOCK_ID, "lock sha256", sha256(LOCK / "cohort_lock.json")); print(json.dumps(obs, default=str)[:1500]); print(json.dumps(summ, default=str))
