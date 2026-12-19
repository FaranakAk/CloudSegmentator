"""Within-model fold agreement for one series (optional uncertainty mode 'folds'). Runs in the analysis venv
(numpy, scipy, SimpleITK); never runs the model.

Inputs are the five native single-fold engine outputs, the native official ens5mean output and the engine coverage
mask, all on the input grid. Uses the validated research code unchanged (vendor/ims_analysis.py):
  maxcount, vote = counts_and_vote(folds)      U = disagreement_from_counts(maxcount, 5, cover)   (Eq. 7)
  structure_metrics(folds, ens5mean, labels, U, cover, voxel_ml, vote)

Writes (only these):
  max_vote_count.mha       uint8 on the input grid: maximum number of folds agreeing on the voxel label (1..5);
                           0 = uncovered voxel (outside the model grid)
  per_structure.csv        one row per supported label (all 126, explicit status for absent labels)
  pairwise.csv             fold-pair Dice per scored label
  summary.json             counts, maximum-vote-count histogram over covered voxels, inputs' SHA-256
The vote map and the Eq. 7 map exist in memory only (no vote, float uncertainty, probability, entropy or mutual
information map is written).
"""
from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE / 'vendor'))
import impact_seg_common as C  # noqa: E402

GEOMETRY_TOL = 1e-4


def _read(path, ref=None):
    import numpy as np
    import SimpleITK as sitk
    img = sitk.ReadImage(str(path))
    if ref is not None:
        if img.GetSize() != ref.GetSize():
            raise RuntimeError(f'{Path(path).name}: size {img.GetSize()} != {ref.GetSize()}')
        for a, b in ((img.GetOrigin(), ref.GetOrigin()), (img.GetSpacing(), ref.GetSpacing()),
                     (img.GetDirection(), ref.GetDirection())):
            if not np.allclose(a, b, atol=GEOMETRY_TOL, rtol=0):
                raise RuntimeError(f'{Path(path).name}: grid differs from the ens5mean output')
    return img, sitk.GetArrayFromImage(img)


def derive(folds, ensemble, coverage, labels, out_dir):
    import numpy as np
    import SimpleITK as sitk
    import ims_analysis as A
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    if len(folds) != len(C.FOLDS):
        raise RuntimeError(f'{len(folds)} fold outputs, expected {len(C.FOLDS)}')
    ref, ens = _read(ensemble)
    stack = []
    for f in folds:
        _, a = _read(f, ref)
        stack.append(a)
    _, cov = _read(coverage, ref)
    cover = cov > 0
    stack = np.stack(stack)
    for name, arr in [('ens5mean', ens)] + [(f'fold{k + 1}', stack[k]) for k in range(len(folds))]:
        if arr.dtype != np.uint8:
            raise RuntimeError(f'{name}: voxel type {arr.dtype}, expected uint8')
        errs = C.label_value_errors(np.unique(arr).tolist())
        if errs:
            raise RuntimeError(f'{name}: ' + '; '.join(errs))
        if (arr[~cover] != 0).any():
            raise RuntimeError(f'{name}: nonzero labels in voxels outside the model grid')
    maxc, vote = A.counts_and_vote(stack)
    U = A.disagreement_from_counts(maxc, stack.shape[0], cover)
    mvc = maxc.astype(np.uint8)
    mvc[~cover] = 0
    if mvc[cover].min(initial=1) < 1:
        raise RuntimeError('maximum vote count below 1 in a covered voxel')
    img = sitk.GetImageFromArray(mvc)
    img.CopyInformation(ref)
    sitk.WriteImage(img, str(out_dir / 'max_vote_count.mha'), True)

    voxel_ml = float(np.prod(ref.GetSpacing())) / 1000.0
    active = {int(k): v for k, v in labels.items()}
    rows = A.structure_metrics(stack, ens, active, U, cover, voxel_ml, vote=vote)
    pairs = [p for r in rows for p in r.pop('_pairs', [])]
    fields = list(rows[0].keys())
    with open(out_dir / 'per_structure.csv', 'w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=fields, lineterminator='\n')
        w.writeheader()
        w.writerows(rows)
    with open(out_dir / 'pairwise.csv', 'w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=['label_id', 'fold_a', 'fold_b', 'voxels_a', 'voxels_b', 'intersection',
                                          'dice', 'status'], lineterminator='\n')
        w.writeheader()
        w.writerows(pairs)
    hist = {str(k): int((mvc[cover] == k).sum()) for k in range(1, stack.shape[0] + 1)}
    summary = {'schema': C.SCHEMA_UNCERTAINTY, 'members': list(C.FOLDS), 'member_count': int(stack.shape[0]),
               'algorithm': 'ims_analysis.counts_and_vote / disagreement_from_counts / structure_metrics (vendored)',
               'voxels': int(cover.size), 'covered': int(cover.sum()), 'uncovered': int((~cover).sum()),
               'max_vote_count_histogram_covered': hist,
               'unanimous_fraction_covered': round(hist[str(stack.shape[0])] / max(1, int(cover.sum())), 9),
               'mean_eq7_disagreement_covered': round(float(U[cover].astype(np.float64).mean()), 9)
               if cover.any() else None,
               'labels_scored': sum(r['status'] == 'scored' for r in rows), 'labels_total': len(rows),
               'vote_differs_from_ens5mean_voxels': int((vote[cover] != ens[cover]).sum()),
               'inputs_sha256': {'ens5mean': C.sha256_file(ensemble), 'coverage': C.sha256_file(coverage),
                                 **{f'fold{k + 1}': C.sha256_file(p) for k, p in enumerate(folds)}},
               'vendor_sha256': {n: C.sha256_file(HERE / 'vendor' / n) for n in ('ims_analysis.py', 'ims_geometry.py')},
               'outputs_sha256': {n: C.sha256_file(out_dir / n) for n in ('max_vote_count.mha', 'per_structure.csv',
                                                                          'pairwise.csv')}}
    (out_dir / 'summary.json').write_text(C.dumps(summary, indent=2, sort_keys=True), encoding='utf-8')
    return summary


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--folds', nargs=5, required=True, help='native fold1..fold5 outputs, in order')
    ap.add_argument('--ensemble', required=True, help='native ens5mean output')
    ap.add_argument('--coverage', required=True, help='engine coverage mask on the input grid (1 = covered)')
    ap.add_argument('--labels', required=True, help='label_map.json')
    ap.add_argument('--out-dir', required=True)
    a = ap.parse_args(argv)
    labels = json.loads(Path(a.labels).read_text(encoding='utf-8'))['labels']
    derive(a.folds, a.ensemble, a.coverage, labels, a.out_dir)
    return 0


if __name__ == '__main__':
    sys.exit(main())
