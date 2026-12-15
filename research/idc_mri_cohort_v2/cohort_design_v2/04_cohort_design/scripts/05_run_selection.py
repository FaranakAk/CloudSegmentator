"""Runs the frozen selection once. Verifies the freeze manifest and that this folder is committed unchanged, then writes to Step 5."""
import sys, csv, json, subprocess, datetime; from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from draw import *
OUT = ROOT / "05_cohort_selection/selection"; assert not OUT.exists(), "selection has already been run"
for r in csv.DictReader(open(STEP / "protocol/freeze_manifest.csv", encoding="utf-8")): assert sha256(STEP / r["file"]) == r["sha256"], f"frozen file changed: {r['file']}"
git = lambda *a: subprocess.run(["git", "-C", str(STEP), *a], capture_output=True, text=True, check=True).stdout.strip()
assert git("status", "--porcelain", "--", ".") == "", "04_cohort_design is not committed"
commit = git("log", "-1", "--format=%H", "--", "."); t0 = datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")
d = Draw(PROT["selection"]["seed"]); places = d.run(); check(d, places); OUT.mkdir(parents=True)

# anonymous codes: random order, independent of place, region, collection and order of selection
rng = random.Random(f"{d.seed}|codes"); vols = [(p["place"], x) for p in places for x in p["unit"]]; n = list(range(1, 65)); rng.shuffle(n); code = {v: f"MR{i:03d}" for v, i in zip(vols, n)}
pp = [p["place"] for p in places if len(p["unit"]) == 2]; m = list(range(1, len(pp) + 1)); rng.shuffle(m); pair = {q: f"PAIR{i:02d}" for q, i in zip(pp, m)}
pop = pd.read_parquet(POP).set_index("SeriesInstanceUID"); rows = []
keep = ["collection_id", "PatientID", "patient_key", "person_group", "StudyInstanceUID", "exam_group", "SeriesInstanceUID", "provenance", "provenance_basis", "region_stratum", "weighting", "weighting_source", "acquisition_plane", "plane_source", "geometry_class", "sequence_family", "contrast_state", "fat_suppression", "dixon_component", "anat_evidence_type", "anat_imaging_focus", "instance_count", "in_plane_mm", "slice_spacing_mm", "slice_thickness_mm", "slab_mm", "grid_extent_LR_mm", "grid_extent_AP_mm", "grid_extent_SI_mm", "field_strength_T", "manufacturer_group", "scanner_model", "acquisition_type", "sex", "age_years", "StudyDate", "SeriesDescription", "StudyDescription", "BodyPartExamined", "license_short_name", "series_size_MB"]
for p in places:
    for x in p["unit"]:
        r = d.rec[x]; rows.append(dict(volume_code=code[p["place"], x], pair_code=pair.get(p["place"], ""), place=p["place"], sampling_row=p["row"], draw_rank=d.rank[p["person"]], n_units_available=len(d.units[p["person"], p["row"]]),
            pair_shared_extent=round(d.shared[p["unit"]], 4) if len(p["unit"]) == 2 else "", **{k: r[k] for k in keep}, crdc_series_uuid=pop.crdc_series_uuid[x], series_aws_url=pop.series_aws_url[x], source_DOI=pop.source_DOI[x]))
M = pd.DataFrame(rows); M.to_csv(OUT / "initial_selection_manifest.csv", index=False)
pd.DataFrame([dict(step=i + 1, person_group=g, collection_id=d.elig[g][0], provenance=d.elig[g][1], eligible_rows="; ".join(sorted(d.elig[g][2])), decision=w, final_row=d.where[g][0] if g in d.where else "") for i, (g, w) in enumerate(d.log)]).to_csv(OUT / "patient_decision_log.csv", index=False)
alt = []
for p in places:
    for i, u in enumerate(d.ranked(p["person"], p["row"])): r = d.rec[u[0]]; alt.append(dict(place=p["place"], sampling_row=p["row"], person_group=p["person"], rank=i + 1, status="selected" if i == 0 else "alternative", StudyInstanceUID=r["StudyInstanceUID"], SeriesInstanceUID_1=u[0], SeriesInstanceUID_2=u[1] if len(u) > 1 else "", description_1=r["SeriesDescription"], description_2=d.rec[u[1]]["SeriesDescription"] if len(u) > 1 else ""))
pd.DataFrame(alt).to_csv(OUT / "ranked_alternatives_same_patient.csv", index=False)
act = {p["person"] for p in places}; nc = Counter(d.elig[g][0] for g in act); res = []
for k in d.quota:
    for i, g in enumerate(d.reserves(k, act, set())): u = d.ranked(g, k[0]); res.append(dict(sampling_row=k[0], provenance=k[1], reserve_rank=i + 1, person_group=g, collection_id=d.elig[g][0], draw_rank=d.rank[g], collection_at_cap_now=nc[d.elig[g][0]] >= d.cap, n_units=len(u), StudyInstanceUID=d.rec[u[0][0]]["StudyInstanceUID"], first_unit_series_1=u[0][0], first_unit_series_2=u[0][1] if len(u[0]) > 1 else ""))
pd.DataFrame(res).to_csv(OUT / "ranked_reserve_patients.csv", index=False)
C = M.drop_duplicates("place"); C.groupby(["collection_id", "provenance", "region_stratum"]).size().rename("patients").reset_index().to_csv(OUT / "collection_contributions.csv", index=False)
M.groupby(["sampling_row", "provenance"]).agg(patients=("place", "nunique"), volumes=("volume_code", "size"), collections=("collection_id", "nunique")).reset_index().to_csv(OUT / "allocation_check.csv", index=False)
json.dump(dict(executed_utc=t0, protocol_version=PROT["version"], design=PROT["design"], idc_version=PROT["idc_version"], seed=d.seed, git_commit_04_cohort_design=commit, frame_sha256=sha256(FRAME), freeze_manifest_sha256=sha256(STEP / "protocol/freeze_manifest.csv"), runs=1, patients=44, volumes=64, all_rules_checked=True), open(OUT / "selection_record.json", "w", encoding="utf-8"), indent=1)
print("selected", len(places), len(M), commit)
