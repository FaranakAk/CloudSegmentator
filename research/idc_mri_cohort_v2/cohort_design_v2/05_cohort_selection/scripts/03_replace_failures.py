"""Applies the frozen replacement procedure to technical failures. Writes the next volumes to retrieve, the decision log and the active manifest.
Run: .venvs/cohortchar-idc25/Scripts/python.exe -I -B 03_replace_failures.py plan | finish"""
import sys, datetime; from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "04_cohort_design/scripts")); sys.path.insert(1, str(Path(__file__).resolve().parent))
from draw import *
import paths as W
d = Draw(PROT["selection"]["seed"]); places = d.run(); init = W.read(W.SEL / "initial_selection_manifest.csv"); assert [u for p in places for u in p["unit"]] == [m["SeriesInstanceUID"] for m in init], "the draw does not reproduce the manifest"
qc = {r["volume_code"]: r for r in W.read(W.QC / "technical_qc_volumes_initial.csv")}; pq = {r["pair_code"]: r for r in W.read(W.QC / "technical_qc_pairs_initial.csv")}; bad = {r["SeriesInstanceUID"] for r in qc.values() if r["status"] != "pass"}
log, new, gone, n = [], [], set(), 64; cur = {p["place"]: [m for m in init if m["place"].zfill(2) == p["place"]] for p in places}; pop = pd.read_parquet(POP).set_index("SeriesInstanceUID")
for p in places:
    old = cur[p["place"]]; f = [m for m in old if m["SeriesInstanceUID"] in bad]
    if not f and not (old[0]["pair_code"] and pq[old[0]["pair_code"]]["status"] != "pass"): continue
    r = d.replace(p, places, bad_series=bad)
    if r is None: raise SystemExit(f"STOP: place {p['place']} ({p['row']}, {p['provenance']}) cannot be refilled within the design")
    was = p["unit"]; p["person"], p["unit"] = r[0], r[1]; check(d, places); rows = []
    for i, x in enumerate(r[1]):
        if x in was: rows.append(next(m for m in old if m["SeriesInstanceUID"] == x)); continue
        n += 1; q = d.rec[x]; m = {k: q.get(k, old[i].get(k)) for k in old[i]}; m |= dict(volume_code=f"MR{n:03d}", pair_code=old[0]["pair_code"], place=p["place"], sampling_row=p["row"], draw_rank=d.rank[p["person"]], n_units_available=len(d.units[p["person"], p["row"]]), pair_shared_extent=round(d.shared[r[1]], 4) if len(r[1]) == 2 else "", crdc_series_uuid=pop.crdc_series_uuid[x], series_aws_url=pop.series_aws_url[x], source_DOI=pop.source_DOI[x]); rows.append(m)
        log.append(dict(round=1, utc=datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"), place=p["place"], sampling_row=p["row"], provenance=p["provenance"], rejected_volume=old[i]["volume_code"], rejected_series=old[i]["SeriesInstanceUID"], reason=qc[old[i]["volume_code"]]["failures"] or "pair", replacement_kind=r[2], replacement_volume=m["volume_code"], replacement_series=x, rank_in_patient_list=d.ranked(p["person"], p["row"]).index(r[1]) + 1, same_patient=p["person"] == old[i]["person_group"], design_rules_rechecked="yes", before_inference="yes"))
    cur[p["place"]] = rows; new += rows
if sys.argv[1] == "plan": W.write(W.SEL / "replacement_round1.csv", new) if new else None; W.write(W.SEL / "replacement_log.csv", log) if log else None; print(pd.DataFrame(log).T.to_string() if log else "no replacement needed")
else:
    q1 = W.read(W.QC / "technical_qc_volumes_replacement_round1.csv") + W.read(W.QC / "technical_qc_pairs_replacement_round1.csv") if new else []; assert all(r["status"] == "pass" for r in q1), "a replacement failed; another round is needed"
    W.write(W.ACTIVE, [m for p in places for m in cur[p["place"]]]); print("active manifest:", sum(len(v) for v in cur.values()), "volumes,", len(cur), "patients; all design rules hold")
