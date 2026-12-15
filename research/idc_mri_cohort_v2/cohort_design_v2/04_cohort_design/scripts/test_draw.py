"""Tests with test seeds only. The frozen seed is never used here."""
import sys; from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from draw import *
N = 150; kinds = Counter(); stuck = 0; first = Counter()
for i in range(N):
    seed = f"test-{i}"; assert seed != PROT["selection"]["seed"]
    d = Draw(seed) if i == 0 else d; d.seed = seed; a = d.run(); check(d, a)
    assert [p["unit"] for p in d.run()] == [p["unit"] for p in a]  # same seed, same result
    for p in a:
        r = d.ranked(p["person"], p["row"]); assert sorted(r) == sorted(d.units[p["person"], p["row"]]) and r[0] == p["unit"]
        st = [d.rec[u[0]]["StudyInstanceUID"] for u in r]; assert len([1 for x, y in zip(st, st[1:]) if x != y]) == len(set(st)) - 1  # one study is exhausted before the next
    # random failures of series, studies and patients, handled one place after the other
    rng = random.Random(i); bs, bt, bp = set(), set(), set(); places = [dict(p) for p in a]; used = {p["person"] for p in places}
    for p in places:
        while rng.random() < 0.35:
            x = rng.random()
            if x < .6: bs.add(rng.choice(p["unit"]))
            elif x < .8: bt.add(d.rec[p["unit"][0]]["StudyInstanceUID"])
            else: bp.add(p["person"])
            r = d.replace(p, places, bs, bt, bp)
            if r is None: stuck += 1; break
            if r[2] == "reserve patient": bp.add(p["person"]); assert r[0] not in used; used.add(r[0])
            p["person"], p["unit"] = r[0], r[1]; kinds[r[2]] += 1; check(d, places)
            assert not set(p["unit"]) & bs and p["person"] not in bp and d.rec[p["unit"][0]]["StudyInstanceUID"] not in bt
# the top-ranked unit follows the approved random choice: study, variant and series uniform at each level
g, row = max((k for k in d.units if "pair" not in k[1]), key=lambda k: len({d.rec[u[0]]["StudyInstanceUID"] for u in d.units[k]}))
for i in range(4000): d.seed = f"freq-{i}"; first[d.rec[d.ranked(g, row)[0][0]]["StudyInstanceUID"]] += 1
k = len({d.rec[u[0]]["StudyInstanceUID"] for u in d.units[g, row]}); assert len(first) == k and all(abs(v - 4000 / k) < 5 * (4000 / k) ** .5 for v in first.values())
print(f"{N} test draws passed; replacements {dict(kinds)}; places that could not be refilled {stuck}; study frequencies uniform over {k} studies")
