"""Complete selection for design C: patients, ranked studies, series and pairs, reserves, replacements.

A unit is what one place needs: one series, or one T1/T2 pair from the same study. For each patient and row all suitable units are ranked by nested
random permutations: study, then acquisition variant, then series (for pairs: T1 variant, T1 series, T2 variant, T2 series). The first unit is the
selected one and equals the approved random choice; the rest are the alternatives in order. Ranking uses its own random stream per patient and row,
so it does not depend on who else is selected.
"""
import sys, random, tomllib; from pathlib import Path; from collections import Counter, defaultdict
sys.path.insert(0, str(Path(__file__).resolve().parent))
from _common import *
from selection import select_patients, VARIANT
PROT = tomllib.loads((STEP / "config/protocol.toml").read_text(encoding="utf-8")); SRC, OTH = "ts_source_collection", "other_collection"


class Draw:
    def __init__(s, seed):
        assert sha256(FRAME) == PROT["frame_sha256"], "sampling frame changed"
        s.seed, s.cap = seed, PROT["selection"]["collection_cap"]; cfg = CFG["designs"][PROT["design"]]
        s.quota = {(k, v): n for k, q in cfg.items() if k != "name" for v, n in zip((SRC, OTH), q)}; rows = {k for k, _ in s.quota}
        f = pd.read_parquet(FRAME); f = f[f.candidate_tier.eq("primary")]; s.rec = {r["SeriesInstanceUID"]: r for r in f.to_dict("records")}
        P = pd.read_parquet(TAB / "same_study_t1_t2_pairs.parquet"); P = P[P.shared_extent.ge(PROT["selection"]["min_shared_extent"])]
        s.units = defaultdict(list); s.shared = {}
        for r in s.rec.values():
            if r["cell"] in rows: s.units[r["person_group"], r["cell"]].append((r["SeriesInstanceUID"],))
        for r in P.itertuples():
            if f"{r.region} pair {r.plane}" in rows: s.units[r.person_group, f"{r.region} pair {r.plane}"].append((r.SeriesInstanceUID_1, r.SeriesInstanceUID_2)); s.shared[r.SeriesInstanceUID_1, r.SeriesInstanceUID_2] = r.shared_extent
        info = f.drop_duplicates("person_group").set_index("person_group"); slots = defaultdict(set)
        for g, k in s.units: slots[g].add(k)
        s.elig = {g: (info.collection_id[g], info.provenance[g], slots[g]) for g in sorted(slots)}

    def variant(s, u): return tuple(str(s.rec[u][k]) for k in VARIANT)

    def ranked(s, g, row):
        """All units of patient g for a row, in random order by study, then variant, then series."""
        rng = random.Random(f"{s.seed}|units|{g}|{row}")
        def levels(units, keys):
            if not keys: return sorted(units)
            by = defaultdict(list)
            for u in units: by[keys[0](u)].append(u)
            ks = sorted(by); rng.shuffle(ks); return [u for k in ks for u in levels(by[k], keys[1:])]
        keys = [lambda u: s.rec[u[0]]["StudyInstanceUID"], lambda u: s.variant(u[0]), lambda u: u[0]]
        if "pair" in row: keys += [lambda u: s.variant(u[1]), lambda u: u[1]]
        return levels(s.units[g, row], keys)

    def run(s):
        s.log = []; s.where, s.order = select_patients(s.elig, s.quota, s.cap, random.Random(f"{s.seed}|patients"), log=s.log)
        s.rank = {g: i + 1 for i, g in enumerate(s.order)}
        missing = {k: n - Counter(s.where.values())[k] for k, n in s.quota.items() if Counter(s.where.values())[k] < n}
        if missing: raise RuntimeError(f"allocation cannot be filled: {missing}")
        s.places = []
        for k in s.quota:
            for g in sorted((g for g, w in s.where.items() if w == k), key=s.rank.get): s.places.append(dict(place=f"{len(s.places) + 1:02d}", row=k[0], provenance=k[1], person=g, unit=s.ranked(g, k[0])[0]))
        return s.places

    def reserves(s, k, active, rejected):
        """Patients that may fill row/provenance k, in draw order. Cap and uniqueness are tested when used."""
        return [g for g in s.order if g not in active and g not in rejected and s.elig[g][1] == k[1] and k[0] in s.elig[g][2]]

    def replace(s, place, places, bad_series=frozenset(), bad_studies=frozenset(), bad_patients=frozenset()):
        """Next allowed unit: same study, then other study of the patient, then next reserve of the same row and provenance within the cap.
        Returns (person, unit, kind), or None if the row cannot be filled without changing the design."""
        def first(g, study=None):
            for u in s.ranked(g, place["row"]):
                st = s.rec[u[0]]["StudyInstanceUID"]
                if not set(u) & set(bad_series) and st not in bad_studies and (study is None or st == study): return u
        g = place["person"]; cur = s.rec[place["unit"][0]]["StudyInstanceUID"]
        if g not in bad_patients:
            if u := first(g, cur): return g, u, "same study"
            if u := first(g): return g, u, "same patient, other study"
        others = [p for p in places if p["place"] != place["place"]]; active = {p["person"] for p in others} | {g}; n = Counter(s.elig[p["person"]][0] for p in others)
        for r in s.reserves((place["row"], place["provenance"]), active, bad_patients):
            if n[s.elig[r][0]] < s.cap and (u := first(r)): return r, u, "reserve patient"
        return None


def check(d, places):
    """Every rule of the approved design. Used on test draws, on the real draw and after each replacement."""
    assert Counter((p["row"], p["provenance"]) for p in places) == d.quota, "quota"
    assert len({p["person"] for p in places}) == len(places) == 44, "patient uniqueness"
    assert len({d.rec[p["unit"][0]]["patient_key"] for p in places}) == 44
    assert max(Counter(d.elig[p["person"]][0] for p in places).values()) <= d.cap, "collection cap"
    u = [x for p in places for x in p["unit"]]; assert len(u) == len(set(u)) == 64, "volumes"
    ex = [d.rec[p["unit"][0]]["exam_group"] for p in places]; assert len(set(ex)) == 44, "duplicate examination"
    for p in places:
        R = [d.rec[x] for x in p["unit"]]; reg, kind, plane = p["row"].split()
        assert all(r["person_group"] == p["person"] and r["provenance"] == p["provenance"] and r["region_stratum"] == reg and r["acquisition_plane"] == plane and r["candidate_tier"] == "primary" for r in R)
        if kind == "pair": assert [r["weighting"] for r in R] == ["T1", "T2"] and R[0]["StudyInstanceUID"] == R[1]["StudyInstanceUID"] and d.shared[p["unit"]] >= PROT["selection"]["min_shared_extent"]
        else: assert len(R) == 1 and R[0]["weighting"] == kind
