"""Downstream IMPACT-Seg fold agreement (CPU only; never runs the model). Consumes a delivered Boundary-B tree (the
extracted segmentations.tar.lz4) and writes its results outside it.

Needs numpy, scipy and SimpleITK: the analysis venv of the IMPACT-Seg image (/opt/impact_seg/venv-analysis, from
lock/analysis.linux.lock.txt), or any environment with the same versions (recorded in every output).

  derive        one series: <boundary_b>/<uid>/impact_seg  ->  <out-dir>
  cohort        every series of a Boundary-B tree: auxiliary completeness (and, with --derive, derive each complete one)
  derive-files  explicit files (fold1..5, ensemble, coverage, label map), each with its expected SHA-256; for
                reproducing earlier validated derivations

Inputs are only the retained standardized predictions (segmentations/<uid>.nii.gz = official ens5mean,
uncertainty/folds/fold_0..fold_4.nii.gz, i.e. members fold1..fold5 in the validated order), the coverage mask and the records. Before anything is computed: the auxiliary state
must be 'complete' and bound to this primary; every file's SHA-256 must equal its record; every image must be on
the same grid as the primary (size, origin, spacing, direction exactly). The computation is the validated
impact_seg_derive.derive (vendored ims_analysis.counts_and_vote / disagreement_from_counts / structure_metrics),
unchanged: absent labels keep their explicit status, ties are broken as in the research code, uncovered voxels get
max-vote count 0 and are excluded from the Eq. 7 statistics, volumes use the input voxel size.

Outputs (in <out-dir>, never inside a Boundary-B tree): max_vote_count.mha, per_structure.csv, pairwise.csv,
summary.json (from derive) and analysis_record.json (inputs, bindings, code and dependency identities, outputs).
"""
from __future__ import annotations

import argparse
import datetime
import importlib.metadata
import json
import platform
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE / 'vendor'))
import impact_seg_common as C  # noqa: E402

STATUS_FILE = 'uncertainty_status.json'
DERIVE_OUTPUTS = ('max_vote_count.mha', 'per_structure.csv', 'pairwise.csv', 'summary.json')


def _now():
    return datetime.datetime.now(datetime.timezone.utc).isoformat()


def _json(path):
    return json.loads(Path(path).read_text(encoding='utf-8'))


def _write(path, obj):
    Path(path).write_text(C.dumps(obj, indent=2, sort_keys=True, default=str), encoding='utf-8')


def code_identity():
    """Analysis code and dependency identities (recorded separately from the inference identity)."""
    def ver(n):
        try:
            return importlib.metadata.version(n)
        except importlib.metadata.PackageNotFoundError:
            return None
    return {'code_sha256': {f: C.sha256_file(HERE / f) for f in C.ANALYSIS_CODE + ('impact_seg_common.py',)},
            'vendor_sha256': {'ims_analysis.py': C.sha256_file(HERE / 'vendor' / 'ims_analysis.py')},
            'dependencies': {'python': platform.python_version(), 'numpy': ver('numpy'), 'scipy': ver('scipy'),
                             'simpleitk': ver('SimpleITK') or ver('simpleitk')},
            'platform': platform.platform()}


def _inside_boundary_b(path):
    """True if path is (inside) a Boundary-B tree or an inference model folder."""
    p = Path(path).resolve()
    for q in (p, *p.parents):
        if (q / 'engine_provenance.json').is_file() or (q / 'output_record.json').is_file() or \
                (q / 'reference.nii.gz').is_file():
            return True
    return False


def grid_errors(paths):
    """Errors unless every image has exactly the grid of the first one (size, origin, spacing, direction)."""
    import SimpleITK as sitk
    ref, errs = None, []
    for name, p in paths.items():
        r = sitk.ImageFileReader()
        r.SetFileName(str(p))
        r.ReadImageInformation()
        g = (r.GetSize(), r.GetOrigin(), r.GetSpacing(), r.GetDirection(), r.GetNumberOfComponents())
        if ref is None:
            ref = (name, g)
        elif g != ref[1]:
            errs.append(f'{name}: grid differs from {ref[0]}')
    return errs


def series_inputs(model_dir, uid):
    """(inputs, bindings, errors) for one Boundary-B model folder, from its records only."""
    model_dir = Path(model_dir)
    errs = []
    st = _json(model_dir / STATUS_FILE) if (model_dir / STATUS_FILE).is_file() else None
    if st is None or st.get('schema') != C.SCHEMA_UNCERTAINTY_STATUS:
        return None, None, [f'{STATUS_FILE} missing or of another schema']
    if st.get('state') != 'complete':
        return None, None, [f"auxiliary state is {st.get('state')!r}, not 'complete'"
                            + (f": {(st.get('failure') or {}).get('error')}" if st.get('state') == 'failed' else '')]
    rec = _json(model_dir / 'output_record.json')
    lm = _json(model_dir / 'label_map.json')
    if rec.get('schema') != C.SCHEMA_OUTPUT_RECORD or lm.get('model_id') != C.MODEL_ID:
        errs.append('output_record.json / label_map.json are not IMPACT-Seg records of this version')
    if [m.get('fold') for m in st.get('fold_masks') or []] != list(C.FOLDS) or st.get('fold_mapping') != C.fold_mapping():
        errs.append('status does not list the five fold masks in the fold_k -> channel k -> fold<k+1> order')
    if st.get('mode') not in ('stack', 'folds') or st.get('method') != C.UNCERTAINTY_METHODS.get(st.get('mode')):
        errs.append(f"unknown auxiliary method {st.get('method')!r}")
    inputs = {'ens5mean': model_dir / 'segmentations' / f'{uid}.nii.gz',
              'coverage': model_dir / 'coverage' / f'{uid}.nii.gz',
              **{f: model_dir / 'uncertainty' / C.FOLD_OUTPUT[f] for f in C.FOLDS}}
    expected = {'ens5mean': rec.get('output_sha256'), 'coverage': (rec.get('coverage') or {}).get('mask_sha256'),
                **{m['fold']: m.get('sha256') for m in st.get('fold_masks') or [] if m.get('fold') in C.FOLDS}}
    files = st.get('files_sha256') or {}
    for f in C.FOLDS:
        if files.get(C.FOLD_OUTPUT[f]) != expected.get(f):
            errs.append(f'{f}: status file hash and fold_masks disagree')
    got = {}
    for k, p in inputs.items():
        got[k] = C.sha256_file(p) if p.is_file() else None
        if got[k] is None or got[k] != expected.get(k):
            errs.append(f'{k}: {p.name} sha256 {got[k]} != recorded {expected.get(k)}')
    binding = st.get('primary') or {}
    if binding.get('output_sha256') != rec.get('output_sha256') or \
            binding.get('coverage_mask_sha256') != expected['coverage'] or \
            binding.get('input_sha256') != rec.get('input_sha256') or \
            binding.get('output_record_sha256') != C.sha256_file(model_dir / 'output_record.json'):
        errs.append('auxiliary status is bound to a different primary output')
    if (model_dir / 'uncertainty' / 'uncertainty_run.json').is_file():
        if C.sha256_file(model_dir / 'uncertainty' / 'uncertainty_run.json') != files.get('uncertainty_run.json'):
            errs.append('uncertainty_run.json sha256 differs from the status record')
    else:
        errs.append('uncertainty_run.json missing')
    errs += grid_errors(inputs) if not errs else []
    bindings = {'uid': uid, 'input_sha256': rec.get('input_sha256'), 'mode': st.get('mode'),
                'method': st.get('method'), 'auxiliary_identity_sha256': st.get('identity_sha256'),
                'inference_identity_sha256': rec.get('identity_sha256'),
                'status_sha256': C.sha256_file(model_dir / STATUS_FILE),
                'output_record_sha256': C.sha256_file(model_dir / 'output_record.json'),
                'label_map_sha256': C.sha256_file(model_dir / 'label_map.json'),
                'fold_mapping': C.fold_mapping()}
    return {k: str(v) for k, v in inputs.items()}, bindings, errs


def _run_derive(inputs, labels_json, out_dir, bindings, expected_sha=None):
    import impact_seg_derive as D
    out_dir = Path(out_dir)
    if _inside_boundary_b(out_dir):
        raise RuntimeError(f'{out_dir} is inside a Boundary-B tree or model folder; write downstream results elsewhere')
    if out_dir.exists() and any(out_dir.iterdir()):
        raise RuntimeError(f'{out_dir} exists and is not empty')
    if expected_sha:
        bad = [k for k, p in inputs.items() if C.sha256_file(p) != expected_sha.get(k)]
        if bad:
            raise RuntimeError(f'input sha256 differs from the expected value: {bad}')
        gerrs = grid_errors(inputs)
        if gerrs:
            raise RuntimeError('; '.join(gerrs))
    labels = _json(labels_json)['labels']
    if C.canonical_sha256(labels) != C.LABEL_MAP_SHA256:
        raise RuntimeError('label map differs from the validated IMPACT-Seg label map')
    summary = D.derive([inputs[f] for f in C.FOLDS], inputs['ens5mean'], inputs['coverage'], labels, out_dir)
    rec = {'schema': C.SCHEMA_ANALYSIS, 'utc': _now(), 'bindings': bindings,
           'inputs_sha256': {k: C.sha256_file(p) for k, p in inputs.items()},
           'label_map_sha256': C.sha256_file(labels_json), 'analysis': code_identity(),
           'algorithm': summary.get('algorithm'),
           'outputs_sha256': {n: C.sha256_file(out_dir / n) for n in DERIVE_OUTPUTS},
           'semantics': {'ties': 'ims_analysis.counts_and_vote (research tie rule, unchanged)',
                         'absent_labels': 'explicit per-structure status for every one of the 126 supported labels',
                         'uncovered_voxels': 'max_vote_count 0; excluded from the Eq. 7 statistics',
                         'volumes': 'input-grid voxel volume (mm^3 / 1000 = mL)'}}
    _write(out_dir / 'analysis_record.json', rec)
    return rec


def cmd_derive(a):
    mdir = Path(a.model_dir)
    uid = a.uid or mdir.parent.name
    inputs, bindings, errs = series_inputs(mdir, uid)
    if errs:
        print('refused: ' + '; '.join(errs), file=sys.stderr)
        return 2
    rec = _run_derive(inputs, mdir / 'label_map.json', a.out_dir, bindings)
    print(json.dumps({'uid': uid, 'outputs_sha256': rec['outputs_sha256']}, indent=1))
    return 0


def cmd_derive_files(a):
    inputs = {'ens5mean': a.ensemble, 'coverage': a.coverage, **dict(zip(C.FOLDS, a.folds))}
    expected = dict(x.split('=', 1) for x in a.expect)
    if set(expected) != set(inputs):
        print(f'--expect must give a sha256 for each of {sorted(inputs)}', file=sys.stderr)
        return 2
    rec = _run_derive(inputs, a.labels, a.out_dir, {'source': 'explicit files'}, expected)
    print(json.dumps({'outputs_sha256': rec['outputs_sha256']}, indent=1))
    return 0


AUX_CLASSES = ('disabled', 'pending', 'failed', 'complete', 'corrupted')
PRIMARY_FILES = {'native', 'segmentations', 'coverage', 'label_map.json', 'output_record.json', 'engine_run.json'}


def _read(path):
    """(object, error): a JSON object, or None and the reason (absent, unreadable, not an object)."""
    p = Path(path)
    if not p.is_file():
        return None, f'{p.name} missing'
    try:
        obj = json.loads(p.read_text(encoding='utf-8'))
    except (OSError, UnicodeDecodeError, ValueError) as exc:
        return None, f'{p.name} unreadable: {type(exc).__name__}'
    return (obj, None) if isinstance(obj, dict) else (None, f'{p.name} is not a JSON object')


def primary_errors(sdir, uid):
    """Archive-only checks of one delivered primary (no model, no input outside the archive): records, label map,
    hashes, the input binding (reference.nii.gz) and the mandatory coverage mask and record."""
    import numpy as np
    import SimpleITK as sitk
    mdir = Path(sdir) / C.MODEL_ID
    if not mdir.is_dir():
        return [f'{C.MODEL_ID}/ missing']
    present = {p.name for p in mdir.iterdir()}
    if not PRIMARY_FILES <= present:
        return [f'primary files missing: {sorted(PRIMARY_FILES - present)}']
    errs = []
    rec, e = _read(mdir / 'output_record.json')
    if rec is None or rec.get('schema') != C.SCHEMA_OUTPUT_RECORD:
        return [e or 'output_record.json schema differs']
    lm, e = _read(mdir / 'label_map.json')
    if lm is None or lm.get('model_id') != C.MODEL_ID or C.canonical_sha256(lm.get('labels')) != C.LABEL_MAP_SHA256 \
            or (rec.get('identity') or {}).get('label_map_sha256') != C.LABEL_MAP_SHA256:
        errs.append(e or 'label map is not the validated IMPACT-Seg label map')
    seg, cover = mdir / 'segmentations' / f'{uid}.nii.gz', mdir / 'coverage' / f'{uid}.nii.gz'
    native, ref = mdir / 'native' / f'{uid}.mha', Path(sdir) / 'reference.nii.gz'
    for name, p, want in (('segmentation', seg, rec.get('output_sha256')), ('native', native, rec.get('native_output_sha256')),
                          ('engine_run.json', mdir / 'engine_run.json', rec.get('engine_run_sha256')),
                          ('reference.nii.gz (input)', ref, rec.get('input_sha256')),
                          ('coverage mask', cover, (rec.get('coverage') or {}).get('mask_sha256')),
                          ('coverage record', mdir / 'coverage' / 'coverage.json', (rec.get('coverage') or {}).get('record_sha256'))):
        if not p.is_file():
            errs.append(f'{name} missing')
        elif not want or C.sha256_file(p) != want:
            errs.append(f'{name} sha256 differs from output_record.json')
    crec, e = _read(mdir / 'coverage' / 'coverage.json')
    if crec is None:
        errs.append(e)
    else:
        # coverage.json's own mask_sha256 is the launcher's mask before nb2 standardizes it: the archived mask is
        # bound by output_record.json (checked above), the record by its hash, the count by both.
        if crec.get('status') != 'OK' or crec.get('input_sha256') != rec.get('input_sha256') \
                or crec.get('uncovered') != (rec.get('coverage') or {}).get('uncovered'):
            errs.append('coverage record inconsistent with output_record.json / the input')
        if cover.is_file() and seg.is_file() and not errs:
            img = sitk.ReadImage(str(cover))
            a = sitk.GetArrayViewFromImage(img)
            if img.GetPixelID() != sitk.sitkUInt8 or not set(np.unique(a).tolist()) <= {0, 1}:
                errs.append('coverage mask is not binary uint8')
            elif int((a == 0).sum()) != crec.get('uncovered'):
                errs.append('coverage mask uncovered count differs from its record')
            errs += [f'coverage: {x}' for x in grid_errors({'segmentation': seg, 'coverage': cover})]
    return errs


def auxiliary_class(sdir, uid, mode):
    """(class, details): disabled / pending / failed / complete (verified) / corrupted (unreadable, wrong schema,
    unknown state, inconsistent with the requested mode or the primary, or a 'complete' that fails verification)."""
    mdir = Path(sdir) / C.MODEL_ID
    st, e = _read(mdir / STATUS_FILE)
    if st is None:
        return 'corrupted', [e]
    state, errs = st.get('state'), []
    if st.get('schema') != C.SCHEMA_UNCERTAINTY_STATUS or state not in C.UNCERTAINTY_STATES:
        return 'corrupted', [f"status schema {st.get('schema')!r} state {state!r}"]
    if mode is not None and st.get('mode') != mode:
        errs.append(f"status mode {st.get('mode')!r} != delivered mode {mode!r}")
    if (st.get('mode') == 'none') != (state == 'disabled'):
        errs.append(f"state {state!r} with mode {st.get('mode')!r}")
    rec, _ = _read(mdir / 'output_record.json')
    if (st.get('primary') or {}).get('output_sha256') != (rec or {}).get('output_sha256'):
        errs.append('status is bound to a different primary output')
    if state == 'complete':
        errs += series_inputs(mdir, uid)[2]
    elif (mdir / 'uncertainty').exists():
        errs.append(f'uncertainty/ present in state {state!r}')
    if state == 'failed' and not (st.get('failure') or {}).get('error'):
        errs.append('failed state without failure details')
    if errs:
        return 'corrupted', errs
    return state, ({k: (st.get('failure') or {}).get(k) for k in ('stage', 'error')} if state == 'failed' else [])


def _uid_list(path):
    """Expected UIDs: a JSON list, or one UID per line ('#' comments allowed)."""
    text = Path(path).read_text(encoding='utf-8')
    if text.lstrip().startswith('['):
        return [str(u) for u in json.loads(text)]
    return [ln.strip() for ln in text.splitlines() if ln.strip() and not ln.strip().startswith('#')]


def _dups(xs):
    return sorted({x for x in xs if xs.count(x) > 1})


def cohort_status(root, expected=None):
    """Completeness of a delivered Boundary-B tree, from the archive alone (plus an optional independent expected-UID
    list, e.g. the batch manifest): every target series delivered with a valid primary and mandatory coverage,
    engine_provenance.json's own series and uncertainty records consistent with what is present, no unexpected,
    missing or duplicate UIDs, and (uncertainty requested) every target auxiliary output complete and verified.
    Disabled uncertainty is never a primary failure; pending, failed and corrupted are reported separately."""
    root = Path(root)
    errors = []
    prov, e = _read(root / 'engine_provenance.json')
    if prov is None:
        errors.append(e)
        prov = {}
    elif prov.get('model_id') != C.MODEL_ID:
        errors.append(f"engine_provenance.json model_id {prov.get('model_id')!r}")
    ps, unc = prov.get('series') or {}, prov.get('uncertainty') or {}
    requested, delivered, failed = (list(ps.get(k) or []) for k in ('requested', 'delivered', 'failed'))
    mode = unc.get('mode') or prov.get('uncertainty_mode')
    if mode not in ('none', 'stack', 'folds'):
        errors.append(f'uncertainty mode {mode!r} not recorded / unknown')
        mode = None
    if prov and (unc.get('mode') or mode) != prov.get('uncertainty_mode'):
        errors.append('engine_provenance uncertainty mode and uncertainty summary disagree')
    for name, xs in (('requested', requested), ('delivered', delivered), ('failed', failed),
                     ('expected', list(expected or []))):
        if _dups(xs):
            errors.append(f'duplicate UIDs in the {name} list: {_dups(xs)}')
    if sorted(set(delivered) | set(failed)) != sorted(set(requested)) or set(delivered) & set(failed):
        errors.append('engine_provenance series: delivered + failed is not a partition of requested')
    present = sorted(p.name for p in root.iterdir() if p.is_dir())
    series = {}
    for uid in present:
        perrs = primary_errors(root / uid, uid)
        entry = {'primary_valid': not perrs, 'primary_errors': perrs}
        if not perrs:
            cls, det = auxiliary_class(root / uid, uid, mode)
            entry.update(uncertainty=cls, **({'failure': det} if cls == 'failed' else {'uncertainty_errors': det}))
        series[uid] = entry
    valid = sorted(u for u, s in series.items() if s['primary_valid'])
    if sorted(delivered) != present:
        errors.append(f'engine_provenance delivered list {sorted(delivered)} != series present {present}')
    targets = list(expected) if expected is not None else requested
    target_set = set(targets)
    by_class = {c: sorted(u for u, s in series.items() if s.get('uncertainty') == c) for c in AUX_CLASSES}
    pstates = {c: sorted((unc.get('states') or {}).get(c) or []) for c in AUX_CLASSES}
    out = {'schema': 'cloudsegmentator.impact_seg_cohort_status/2', 'utc': _now(), 'root': str(root), 'mode': mode,
           'series': series, 'counts': {c: len(v) for c, v in by_class.items()},
           'requested_series': requested, 'expected_series': list(expected) if expected is not None else None,
           'requested_without_primary': sorted(set(requested) - set(valid)),
           'missing': sorted(target_set - set(valid)),
           'unexpected': sorted(set(present) - target_set - (set(requested) if expected is None else set())),
           'expected_not_requested': sorted(target_set - set(requested)) if expected is not None else [],
           'requested_not_expected': sorted(set(requested) - target_set) if expected is not None else [],
           'invalid_primary': sorted(set(present) - set(valid)),
           'primary_failures_recorded': sorted(failed),
           'unverified_complete': sorted(u for u, s in series.items()
                                         if s.get('uncertainty') == 'corrupted' and pstates['complete'].count(u)),
           'provenance_states_match': pstates == by_class,
           'errors': errors}
    out['primary_complete'] = bool(targets) and not errors and not (out['missing'] or out['unexpected']
                                                                    or out['invalid_primary'] or out['expected_not_requested'])
    want = 'disabled' if mode == 'none' else 'complete'
    out['uncertainty_complete'] = out['primary_complete'] and out['provenance_states_match'] and \
        all(series[u].get('uncertainty') == want for u in targets)
    out['complete_for_all_requested'] = out['uncertainty_complete']
    return out


def cmd_cohort(a):
    st = cohort_status(a.boundary_b, _uid_list(a.expected_uids) if a.expected_uids else None)
    if a.out_dir:
        out = Path(a.out_dir)
        if _inside_boundary_b(out):
            print(f'refused: {out} is inside a Boundary-B tree', file=sys.stderr)
            return 2
        out.mkdir(parents=True, exist_ok=True)
        if a.derive:
            for uid, e in st['series'].items():
                if e.get('uncertainty') == 'complete':
                    mdir = Path(a.boundary_b) / uid / C.MODEL_ID
                    inputs, bindings, errs = series_inputs(mdir, uid)
                    e['derived'] = _run_derive(inputs, mdir / 'label_map.json', out / uid, bindings)['outputs_sha256'] \
                        if not errs else None
        _write(out / 'cohort_status.json', st)
    print(json.dumps({k: st[k] for k in ('mode', 'counts', 'missing', 'unexpected', 'invalid_primary',
                                         'expected_not_requested', 'unverified_complete', 'provenance_states_match',
                                         'errors', 'primary_complete', 'uncertainty_complete')}, indent=1))
    return 0 if st['uncertainty_complete'] else 1


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    sub = ap.add_subparsers(dest='cmd', required=True)
    p = sub.add_parser('derive')
    p.add_argument('--model-dir', required=True, help='<boundary_b>/<uid>/impact_seg')
    p.add_argument('--uid', help='default: the parent folder name')
    p.add_argument('--out-dir', required=True)
    p = sub.add_parser('cohort')
    p.add_argument('--boundary-b', required=True)
    p.add_argument('--out-dir')
    p.add_argument('--derive', action='store_true')
    p.add_argument('--expected-uids', help='independent expected SeriesInstanceUID list (JSON list or one per line); '
                                           'default: the archive\'s own requested list')
    p = sub.add_parser('derive-files')
    p.add_argument('--folds', nargs=5, required=True)
    p.add_argument('--ensemble', required=True)
    p.add_argument('--coverage', required=True)
    p.add_argument('--labels', required=True, help='label_map.json')
    p.add_argument('--expect', nargs='+', required=True, help='name=sha256 for ens5mean, coverage, fold1..fold5')
    p.add_argument('--out-dir', required=True)
    a = ap.parse_args(argv)
    return {'derive': cmd_derive, 'cohort': cmd_cohort, 'derive-files': cmd_derive_files}[a.cmd](a)


if __name__ == '__main__':
    sys.exit(main())
