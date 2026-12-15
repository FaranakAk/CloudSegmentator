"""Patient-level selection (approved method). Simulations call it with test seeds; draw.py calls it once with the frozen seed.

1. Random order: each patient gets a random rank within the collection. All rank-1 patients come first, then rank 2, and so on; collections are shuffled within a rank.
2. Go through the order. Accept a patient if the collection is below the cap and all quotas still fit (patients already accepted may move between slots).
3. One study per patient, one acquisition variant, one series (or one T1/T2 pair), each at random among the suitable ones.
"""
from collections import defaultdict


def draw_order(pats, rng, spread=True):
    if not spread: v = sorted(p for p, _ in pats); rng.shuffle(v); return v  # plain random order, for comparison only
    by = defaultdict(list)
    for p, c in pats: by[c].append(p)
    out = []
    for c in sorted(by):
        v = sorted(by[c]); rng.shuffle(v); out += [(i, rng.random(), p) for i, p in enumerate(v)]
    return [p for _, _, p in sorted(out)]


def place(p, elig, quota, held, where, rng):
    """Try to give patient p a slot, moving accepted patients if needed (augmenting path)."""
    seen = set()
    def go(q):
        _, prov, sl = elig[q]; keys = [(s, prov) for s in sorted(sl) if (s, prov) in quota and (s, prov) not in seen]; rng.shuffle(keys)
        for k in keys:
            if k in seen: continue
            seen.add(k)
            if len(held[k]) < quota[k]: held[k].append(q); where[q] = k; return True
            for r in list(held[k]):
                if go(r): held[k].remove(r); held[k].append(q); where[q] = k; return True
        return False
    return go(p)


def select_patients(elig, quota, cap, rng, reject=frozenset(), spread=True, log=None):
    """Returns accepted {patient: (slot, provenance)} and the full order. `reject` holds patients that fail QC: they are skipped, so the next in order replaces them."""
    order = draw_order([(p, v[0]) for p, v in elig.items()], rng, spread); held, where, n = defaultdict(list), {}, defaultdict(int); need = sum(quota.values())
    for p in order:
        if len(where) == need: break
        c = elig[p][0]
        if p in reject or n[c] >= cap:
            if log is not None: log.append((p, "skipped: collection at cap" if p not in reject else "skipped: rejected"))
            continue
        ok = place(p, elig, quota, held, where, rng); n[c] += ok
        if log is not None: log.append((p, "accepted" if ok else "skipped: no free place in the rows this patient fits"))
    return where, order


VARIANT = ["contrast_state", "fat_suppression", "dixon_component"]
def pick_series(rows, rng):
    """rows: list of dicts. Random study, then random acquisition variant, then random series."""
    s = rng.choice(sorted({r["StudyInstanceUID"] for r in rows})); rows = [r for r in rows if r["StudyInstanceUID"] == s]
    v = rng.choice(sorted({tuple(str(r[k]) for k in VARIANT) for r in rows})); rows = [r for r in rows if tuple(str(r[k]) for k in VARIANT) == v]
    return rng.choice(sorted(rows, key=lambda r: r["SeriesInstanceUID"]))
