"""Exact patient-to-slot assignment by maximum flow (Dinic). Path: source -> collection (cap) -> patient (1) -> slot -> sink (quota).
A slot is a set of acquisitions wanted from one patient. Quotas can be split by provenance, which is a property of the collection."""
from collections import deque


class Flow:
    def __init__(s, n): s.g = [[] for _ in range(n)]
    def add(s, a, b, c): s.g[a].append([b, c, len(s.g[b])]); s.g[b].append([a, 0, len(s.g[a]) - 1]); return (a, len(s.g[a]) - 1)
    def run(s, S, T):
        total = 0
        while True:
            lev = [-1] * len(s.g); lev[S] = 0; q = deque([S])
            while q:
                u = q.popleft()
                for v, c, _ in s.g[u]:
                    if c and lev[v] < 0: lev[v] = lev[u] + 1; q.append(v)
            if lev[T] < 0: return total
            it = [0] * len(s.g)
            def dfs(u, f):
                if u == T: return f
                while it[u] < len(s.g[u]):
                    e = s.g[u][it[u]]
                    if e[1] and lev[e[0]] == lev[u] + 1:
                        r = dfs(e[0], min(f, e[1]))
                        if r: e[1] -= r; s.g[e[0]][e[2]][1] += r; return r
                    it[u] += 1
                return 0
            while (f := dfs(S, 10**9)): total += f


def assign(elig, quotas, cap, order=None):
    """elig: {patient: (collection, provenance, set of slots)}; quotas: {(slot, provenance or None): n}. Returns {patient: slot key}.
    Adjacency follows `order`, so a random order gives a random feasible assignment (not a uniform one)."""
    pats = list(order or sorted(elig)); cols = []
    for p in pats:
        if elig[p][0] not in cols: cols.append(elig[p][0])
    slots = [k for k, n in quotas.items() if n > 0]
    S, T = 0, 1; ci = {c: 2 + i for i, c in enumerate(cols)}; pi = {p: 2 + len(cols) + i for i, p in enumerate(pats)}; si = {k: 2 + len(cols) + len(pats) + i for i, k in enumerate(slots)}
    f = Flow(2 + len(cols) + len(pats) + len(slots)); ref = {}
    for c in cols: f.add(S, ci[c], cap)
    for p in pats:
        c, v, sl = elig[p]; f.add(ci[c], pi[p], 1)
        for k in slots:
            if k[0] in sl and k[1] in (None, v): ref[p, k] = f.add(pi[p], si[k], 1)
    for k in slots: f.add(si[k], T, quotas[k])
    f.run(S, T)
    return {p: k for (p, k), (a, i) in ref.items() if f.g[a][i][1] == 0}
