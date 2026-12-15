"""Round 2: apply the frozen replacement order to the volumes rejected at visual QC by the researcher.
plan:   records the researcher decisions, replays the draw and round 1, finds the next allowed units, writes replacement_round2.csv
        and appends round 2 to the replacement log.
finish: after retrieval and technical QC of round 2 pass, keeps the round-1 manifest and writes the new active manifest
        (replacements still pending visual QC).
Run: .venvs/cohortchar-idc25/Scripts/python.exe -I -B 09_visual_replacements.py plan | finish"""
import sys, datetime, shutil; from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "04_cohort_design/scripts")); sys.path.insert(1, str(Path(__file__).resolve().parent))
from draw import *
import paths as W
REJECT = {"MR023": "PAIR19", "MR064": "PAIR19", "MR038": "PAIR11", "MR054": "PAIR11", "MR048": ""}  # researcher, visual QC: anatomical region mismatch
WHY = {"MR023": "thigh only, no meaningful regional pelvic coverage", "MR064": "thigh only, no meaningful regional pelvic coverage", "MR038": "thigh only, no meaningful regional pelvic coverage",
       "MR054": "thigh only, no meaningful regional pelvic coverage", "MR048": "predominantly abdomen; does not satisfy the pelvic sampling slot"}
PREV = W.SEL / "active_cohort_manifest_after_round1.csv"; R1 = PREV if PREV.exists() else W.ACTIVE

d = Draw(PROT["selection"]["seed"]); places = d.run(); init = W.read(W.SEL / "initial_selection_manifest.csv"); assert [u for p in places for u in p["unit"]] == [m["SeriesInstanceUID"] for m in init], "the draw does not reproduce the manifest"
act = W.read(R1); by = {}; [by.setdefault(m["place"].zfill(2), []).append(m) for m in act]
for p in places:  # current state = draw + round 1
    u = tuple(m["SeriesInstanceUID"] for m in by[p["place"]]); g = by[p["place"]][0]["person_group"]; assert u in d.units[g, p["row"]]; p["person"], p["unit"] = g, u
check(d, places); code = {m["volume_code"]: m for m in act}; assert all(code[c]["pair_code"] == pc for c, pc in REJECT.items())
bad = {code[c]["SeriesInstanceUID"] for c in REJECT} | {r["rejected_series"] for r in W.read(W.SEL / "replacement_log.csv") if r["round"] == "1"}
pop = pd.read_parquet(POP).set_index("SeriesInstanceUID"); n = max(int(m["volume_code"][2:]) for m in init + act); npair = 20; log, new, gone = [], [], set()
now = datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")
for p in places:
    old = by[p["place"]]; f = [m for m in old if m["volume_code"] in REJECT]
    if not f: continue
    same = [u for u in d.ranked(p["person"], p["row"]) if not set(u) & bad]  # same-patient alternatives still allowed, from existing evidence only
    r = d.replace(p, places, bad_series=bad, bad_patients=gone)
    if r is None: raise SystemExit(f"STOP: place {p['place']} ({p['row']}, {p['provenance']}) cannot be refilled within the design")
    gone.add(p["person"]) if r[0] != p["person"] else None; was = p["unit"]; p["person"], p["unit"] = r[0], r[1]; check(d, places)
    pc = old[0]["pair_code"] and (old[0]["pair_code"] if r[0] == old[0]["person_group"] else f"PAIR{(npair := npair + 1):02d}"); rows = []
    for i, x in enumerate(r[1]):
        if x in was: rows.append(next(m for m in old if m["SeriesInstanceUID"] == x)); continue
        n += 1; q = d.rec[x]; m = {k: q.get(k, old[i].get(k)) for k in old[i]}; m |= dict(volume_code=f"MR{n:03d}", pair_code=pc, place=p["place"], sampling_row=p["row"], draw_rank=d.rank[p["person"]], n_units_available=len(d.units[p["person"], p["row"]]), pair_shared_extent=round(d.shared[r[1]], 4) if len(r[1]) == 2 else "", crdc_series_uuid=pop.crdc_series_uuid[x], series_aws_url=pop.series_aws_url[x], source_DOI=pop.source_DOI[x]); rows.append(m)
        log.append(dict(round=2, utc=now, place=p["place"], sampling_row=p["row"], provenance=p["provenance"], rejected_volume=old[i]["volume_code"], rejected_series=old[i]["SeriesInstanceUID"], reason=f"visual QC, researcher: {WHY[old[i]['volume_code']]}", replacement_kind=r[2], replacement_volume=m["volume_code"], replacement_series=x,
                        rank_in_patient_list=d.ranked(p["person"], p["row"]).index(r[1]) + 1, same_patient=p["person"] == old[i]["person_group"], design_rules_rechecked="yes", before_inference="yes",
                        same_patient_alternatives_left=len(same), reserve_draw_rank=d.rank[r[0]], replacement_collection=d.elig[r[0]][0], new_pair_code=pc))
    by[p["place"]] = rows; new += rows
if sys.argv[1] == "plan":
    dec = [dict(code=c, kind="volume", decision="reject", reason=f"anatomical region mismatch: {WHY[c]}") for c in REJECT] + [dict(code=pc, kind="pair", decision="reject", reason="both volumes rejected for region") for pc in ("PAIR11", "PAIR19")]
    dec += [dict(code=c, kind="volume", decision="accept", reason="pelvic imaging, not a dedicated prostate exam (visual and metadata evidence); restricted field of view recorded") for c in ("MR001", "MR010", "MR013", "MR028")]
    dec += [dict(code=pc, kind="pair", decision="accept", reason="shared qualifying structures in both; T1-T2 anatomical displacement recorded, cause uncertain; not an exclusion criterion") for pc in ("PAIR02", "PAIR10", "PAIR14")]
    done = {x["code"] for x in dec}; cv = W.read(W.VIS / "consolidation/consolidated_volumes.csv"); cp = W.read(W.VIS / "consolidation/consolidated_pairs.csv")
    dec += [dict(code=v["volume_code"], kind="volume", decision="accept", reason="screening supported; researcher approved") for v in cv if v["volume_code"] not in done] + [dict(code=v["pair_code"], kind="pair", decision="accept", reason="screening supported; researcher approved") for v in cp if v["pair_code"] not in done]
    assert len(dec) == 84 and sum(x["decision"] == "reject" for x in dec) == 7; [x.update(decided_by="researcher", recorded_utc=now, basis="AI-assisted screening + researcher review; not expert anatomical validation") for x in dec]
    W.write(W.VIS / "researcher_visual_qc_decisions_round1.csv", dec)
    old_log = W.read(W.SEL / "replacement_log.csv"); assert not any(r["round"] == "2" for r in old_log), "round 2 already planned"
    W.write(W.SEL / "replacement_round2.csv", new); W.write(W.SEL / "replacement_log.csv", old_log + log); print(pd.DataFrame(log).T.to_string())
else:
    q = W.read(W.QC / "technical_qc_volumes_replacement_round2.csv") + W.read(W.QC / "technical_qc_pairs_replacement_round2.csv"); assert q and all(r["status"] == "pass" for r in q), "a replacement failed; another round is needed"
    if not PREV.exists(): shutil.copyfile(W.ACTIVE, PREV)
    out = [m | dict(visual_qc="pending (replacement round 2)" if m["volume_code"] in {x["volume_code"] for x in new} else "accepted") for p in places for m in by[p["place"]]]
    W.write(W.ACTIVE, out); print("active manifest:", len(out), "volumes,", len(places), "patients; all design rules hold")
