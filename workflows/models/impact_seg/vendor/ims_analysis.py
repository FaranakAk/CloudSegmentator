"""IMPACT-Seg batch: native-grid vote, Eq. 7 disagreement and structure-level agreement (numpy + scipy). Platform-neutral.

Vote / disagreement: the I5-validated chunked algorithm (quality_control/C01/impactseg_i5/eq7_lib_chunked.py, approved
for batch use) in ONE pass that returns both the integer majority counts and the vote, with input validation:
    count_f(v) = sum_g 1[y_g(v) == y_f(v)];  maxcount = max_f count_f;  vote = min{y_f : count_f == maxcount}
    U = 1 - maxcount / F  (Eq. 7, background included), float32 by the identical expression.
Coverage: voxels outside the coverage mask get U = NaN and are excluded from every statistic.

Structure-level metrics (I5 conventions, unchanged): Dice on counts 2|A n B| / (|A|+|B|) (the C01 M05 /
amos_metrics.dice_core formula); fold pairs: both non-empty -> computed; one empty -> 0 (one_empty, included);
both empty -> NA(both_empty) (excluded). Region/band disagreement with region definitions kept separate; empty region
-> NA(absent_region), never 0. ALL active labels are emitted, with explicit status for absent/unscored labels.
"""
from __future__ import annotations

import itertools

import numpy as np

DEFAULT_CHUNK = 1 << 20


def validate_stack(stack) -> np.ndarray:
    s = np.asarray(stack)
    if s.ndim < 2:
        raise ValueError("stack must be [F, ...] with at least one spatial axis")
    if not np.issubdtype(s.dtype, np.integer):
        raise ValueError(f"stack must hold integer labels, got {s.dtype}")
    if not 2 <= s.shape[0] <= 127:
        raise ValueError(f"member count F must be in 2..127, got {s.shape[0]}")
    if np.issubdtype(s.dtype, np.signedinteger) and s.min() < 0:
        raise ValueError("negative labels are not allowed")
    return s


def counts_and_vote(stack, chunk: int = DEFAULT_CHUNK):
    s = validate_stack(stack)
    if chunk < 1:
        raise ValueError("chunk must be >= 1")
    F = s.shape[0]
    flat = s.reshape(F, -1)
    n = flat.shape[1]
    maxc = np.empty(n, dtype=np.int8)
    vote = np.empty(n, dtype=s.dtype)
    big = np.iinfo(s.dtype).max
    for a in range(0, n, chunk):
        b = min(n, a + chunk)
        y = flat[:, a:b]
        cnt = np.zeros((F, b - a), dtype=np.int8)
        for f in range(F):
            for g in range(F):
                cnt[f] += (y[g] == y[f])
        m = cnt.max(axis=0)
        maxc[a:b] = m
        vote[a:b] = np.where(cnt == m, y, big).min(axis=0)
    return maxc.reshape(s.shape[1:]), vote.reshape(s.shape[1:])


def disagreement_from_counts(maxc, F: int, cover=None) -> np.ndarray:
    u = (1.0 - maxc.astype(np.int64) / F).astype(np.float32)
    if cover is not None:
        if cover.shape != u.shape:
            raise ValueError("coverage mask shape differs from the stack")
        u[~cover] = np.nan
    return u


def dice_counts(na: int, nb: int, ni: int):
    den = na + nb
    return None if den == 0 else 2.0 * ni / den


def _band(mask, it=2):
    from scipy import ndimage
    return ndimage.binary_dilation(mask, iterations=it) & ~ndimage.binary_erosion(mask, iterations=it)


def structure_metrics(folds, mean_ens, active_labels: dict, U, cover, voxel_ml: float, vote=None):
    """folds: [5, ...] native fold labels; mean_ens: native probability-mean ensemble; vote: native vote (derived or
    official); U: native Eq. 7 with NaN outside coverage; cover: bool mask. Returns one row per ACTIVE label."""
    F = validate_stack(folds)
    rows = []
    covered = cover & np.isfinite(U)

    def region(mask):
        m = mask & covered
        if not m.any():
            return "NA(absent_region)", "NA(absent_region)"
        bm = _band(mask) & covered
        # means accumulated in float64 (I6 test attempt 2: float32 accumulation differed from I5 by 1 in the 6th decimal)
        return (round(float(U[m].astype(np.float64).mean()), 6),
                round(float(U[bm].astype(np.float64).mean()), 6) if bm.any() else "NA(empty_band)")

    for lab in sorted(active_labels):
        masks = [F[k] == lab for k in range(F.shape[0])]
        vox = [int(m.sum()) for m in masks]
        mv = int((mean_ens == lab).sum())
        vv = int((vote == lab).sum()) if vote is not None else None
        base = {"label_id": lab, "name": active_labels[lab], "fold_presence_count": int(sum(v > 0 for v in vox)),
                **{f"fold{k + 1}_ml": round(vox[k] * voxel_ml, 3) for k in range(F.shape[0])},
                "ens5mean_present": mv > 0, "ens5mean_ml": round(mv * voxel_ml, 3),
                "vote_present": None if vv is None else vv > 0, "vote_ml": None if vv is None else round(vv * voxel_ml, 3)}
        if base["fold_presence_count"] == 0 and mv == 0 and not vv:
            base.update(status="absent_all_folds_and_ensembles", pairs_computed=0, pairs_one_empty=0, pairs_both_empty=10,
                        pairwise_dice_mean="NA(both_empty_all_pairs)", pairwise_dice_min="NA(both_empty_all_pairs)",
                        pairwise_dice_max="NA(both_empty_all_pairs)", present_mean_volume_ml="NA", present_volume_sd_ml="NA",
                        present_volume_cv="NA", volume_range_ml_absent_as_0=0.0,
                        native_mean_region_U="NA(absent_region)", native_mean_band2_U="NA(absent_region)",
                        native_vote_region_U="NA(absent_region)", native_vote_band2_U="NA(absent_region)",
                        native_foldunion_region_U="NA(absent_region)", native_foldunion_band2_U="NA(absent_region)")
            rows.append(base)
            continue
        dices, n1, n0 = [], 0, 0
        pairs = []
        for i, j in itertools.combinations(range(F.shape[0]), 2):
            ni = int((masks[i] & masks[j]).sum())
            if vox[i] and vox[j]:
                d, st = dice_counts(vox[i], vox[j], ni), "computed"
            elif vox[i] or vox[j]:
                d, st = 0.0, "one_empty"
                n1 += 1
            else:
                d, st = None, "NA(both_empty)"
                n0 += 1
            if d is not None:
                dices.append(d)
            pairs.append({"label_id": lab, "fold_a": i + 1, "fold_b": j + 1, "voxels_a": vox[i], "voxels_b": vox[j],
                          "intersection": ni, "dice": "NA" if d is None else round(d, 6), "status": st})
        pres = [v * voxel_ml for v in vox if v]
        mean_ml = float(np.mean(pres)) if pres else None
        sd = float(np.std(pres)) if pres else None
        r_m = region(mean_ens == lab)
        r_v = region(vote == lab) if vote is not None else ("NA(no_vote)", "NA(no_vote)")
        r_u = region(np.any(np.stack(masks), axis=0))
        base.update(status="scored", pairs_computed=len(dices) - n1, pairs_one_empty=n1, pairs_both_empty=n0,
                    pairwise_dice_mean=round(float(np.mean(dices)), 6) if dices else "NA",
                    pairwise_dice_min=round(float(min(dices)), 6) if dices else "NA",
                    pairwise_dice_max=round(float(max(dices)), 6) if dices else "NA",
                    present_mean_volume_ml=round(mean_ml, 6) if mean_ml is not None else "NA",
                    present_volume_sd_ml=round(sd, 6) if sd is not None else "NA",
                    present_volume_cv=round(sd / mean_ml, 6) if (len(pres) >= 2 and mean_ml) else "NA",
                    volume_range_ml_absent_as_0=round((max(vox) - min(vox)) * voxel_ml, 3),
                    native_mean_region_U=r_m[0], native_mean_band2_U=r_m[1], native_vote_region_U=r_v[0],
                    native_vote_band2_U=r_v[1], native_foldunion_region_U=r_u[0], native_foldunion_band2_U=r_u[1])
        base["_pairs"] = pairs
        rows.append(base)
    return rows
