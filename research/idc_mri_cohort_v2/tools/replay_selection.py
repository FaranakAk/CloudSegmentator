"""Deterministic replay of the frozen selection against the lock. No new draw, no network, nothing written.
1. Replays the single frozen draw (seed, frame and design C from 04_cohort_design) and compares it with the initial manifest.
2. Re-applies the recorded rejections round by round with the frozen replacement order (Draw.replace) and checks that it picks
   exactly the logged replacements, with every design rule rechecked after each step.
3. Compares the final places with the locked manifest.
The rejections themselves (technical failure, researcher visual decisions) are inputs taken from replacement_log.csv; this script
does not re-judge them. Package tooling added for the collaborator package; not part of the locked records.
Run: python -I -B tools/replay_selection.py"""
import sys, csv; from pathlib import Path
PKG = Path(__file__).resolve().parents[1]; CD = PKG / "cohort_design_v2"; S5 = CD / "05_cohort_selection"
sys.path.insert(0, str(CD / "04_cohort_design/scripts"))
from draw import Draw, PROT, check
read = lambda p: list(csv.DictReader(open(p, encoding="utf-8-sig", newline="")))

d = Draw(PROT["selection"]["seed"]); places = d.run(); check(d, places)
init = read(S5 / "selection/initial_selection_manifest.csv")
assert [u for p in places for u in p["unit"]] == [m["SeriesInstanceUID"] for m in init], "draw differs from the initial manifest"
print(f"PASS draw replay: {len(places)} places, {len(init)} series equal the initial manifest (seed {PROT['selection']['seed'][:12]}...)")

log = read(S5 / "selection/replacement_log.csv"); bad = set(); by = {p["place"]: p for p in places}
for rnd in sorted({r["round"] for r in log}, key=int):
    R = [r for r in log if r["round"] == rnd]; bad |= {r["rejected_series"] for r in R}; gone = set()
    for p in places:
        rows = [r for r in R if r["place"].zfill(2) == p["place"]]
        if not rows: continue
        old_person = p["person"]; r = d.replace(p, places, bad_series=bad, bad_patients=gone)
        assert r is not None, f"place {p['place']} cannot be refilled"
        logged = {x["replacement_series"] for x in rows}; new = set(r[1]) - set(p["unit"])
        assert new == logged and {x["replacement_kind"] for x in rows} == {r[2]}, f"round {rnd} place {p['place']}: replay {sorted(new)} {r[2]} differs from the log"
        if r[0] != old_person and rnd != "1": gone.add(old_person)
        p["person"], p["unit"] = r[0], r[1]; check(d, places)
        print(f"PASS round {rnd} place {p['place']}: {r[2]}, {len(new)} series as logged")

M = read(S5 / "lock/cohort_lock_manifest.csv"); want = {}
for m in M: want.setdefault(m["place"].zfill(2), []).append(m["SeriesInstanceUID"])
assert {p["place"]: list(p["unit"]) for p in places} == want, "final places differ from the lock"
print(f"PASS final state equals cohort_lock_manifest.csv: {len(M)} volumes in {len(want)} places; all design rules hold")
