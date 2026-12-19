"""IMPACT-Seg nb2 logic (system Python of the image: nibabel, numpy, SimpleITK; shared segmentator_mri.py).

The notebook only sets parameters and calls these functions. The engine runs in its own venv through the launcher
(Engine); everything written to Boundary B is checked here, fresh or restored. Primary and auxiliary (uncertainty)
outputs have separate identities and separate validation: a valid primary survives any auxiliary failure.

Boundary-B layout per series (only segmentations/ is converted by nb3; it ignores the other entries of an MRI model):
  <uid>/impact_seg/segmentations/<uid>.nii.gz   official ens5mean labels, standardized on the input grid   (primary)
  <uid>/impact_seg/native/<uid>.mha             engine Output.mha, byte for byte                           (primary)
  <uid>/impact_seg/coverage/<uid>.nii.gz        uint8 input-grid mask, 1 = covered by the model grid       (primary)
  <uid>/impact_seg/coverage/coverage.json       counts, fractions, method, grids, obliquity                (primary)
  <uid>/impact_seg/engine_run.json              launcher record of the ens5mean run                        (primary)
  <uid>/impact_seg/label_map.json, output_record.json                                                      (primary)
  <uid>/impact_seg/uncertainty_status.json      auxiliary state: disabled | pending | complete | failed
  <uid>/impact_seg/uncertainty/folds/fold_0..fold_4.nii.gz   only when complete: standardized per-checkpoint labels,
                                                fold_k = stack channel k = fold<k+1>.safetensors
  <uid>/impact_seg/uncertainty/uncertainty_run.json   execution / restoration provenance (only when complete)
  <uid>/reference.nii.gz
Fold agreement (max-vote count, Eq. 7, pairwise and per-structure metrics) is derived downstream, on CPU, by
impact_seg_analysis.py from these files only.
"""
from __future__ import annotations

import datetime
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import traceback
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))
import impact_seg_common as C  # noqa: E402

PRIMARY_FILES = {'segmentations', 'native', 'coverage', 'label_map.json', 'output_record.json', 'engine_run.json'}
STATUS_FILE = 'uncertainty_status.json'
AUXILIARY_ENTRIES = {STATUS_FILE, 'uncertainty'}
UNCERTAINTY_FILES = tuple([C.FOLD_OUTPUT[f] for f in C.FOLDS] + ['uncertainty_run.json'])   # under uncertainty/
COVER_LABELS = {'1': 'covered'}


def _utc():
    return datetime.datetime.now(datetime.timezone.utc).isoformat()


def _mri():
    import segmentator_mri as mri   # fetched next to the notebook by the WDL
    return mri


# ---------------------------------------------------------------------------------------------------- input check
def on_disk_scaling(nii):
    """(scl_slope, scl_inter) as stored in the file. nibabel consumes them on load (img.header then holds NaN and the
    effective values move to img.dataobj), so the raw header is read separately."""
    import nibabel as nib
    from nibabel.openers import ImageOpener
    with ImageOpener(str(nii)) as f:
        hdr = nib.Nifti1Header.from_fileobj(f)
    return float(hdr['scl_slope']), float(hdr['scl_inter'])


def intensity_record(nii):
    """Informational record of how the engine reads the input intensities, established from KonfAI 1.9.0's reader and
    verified with SimpleITK 2.5.8 (the engine's): sitk.ReadImage applies scl_slope/scl_inter and reads a scaled image as
    float32; a zero or non-finite slope counts as 1 while the intercept is still added (nibabel ignores both); stored
    NaN/inf voxels are read as 0; KonfAI interpolates uint8/int64 data with nearest neighbour and everything else
    linearly. on_disk_* are the stored header fields; nibabel_* what nibabel applies; engine_* what ITK returns;
    stored_non_finite_voxels counts the stored values. Whether the network input is valid is decided by the launcher
    with the engine's own reader, Canonical and Standardize (coverage record, network_input)."""
    import nibabel as nib
    import numpy as np
    import SimpleITK as sitk
    img = nib.load(str(nii))
    raw_slope, raw_inter = on_disk_scaling(nii)
    stored = np.asanyarray(img.dataobj.get_unscaled())
    stored_non_finite = int(stored.size - np.isfinite(stored).sum()) if stored.dtype.kind == 'f' else 0
    del stored
    data = sitk.GetArrayFromImage(sitk.ReadImage(str(nii)))
    engine_type = str(data.dtype)
    finite = np.isfinite(data)
    n_fin = int(finite.sum())
    lo = float(data[finite].min()) if n_fin else None
    hi = float(data[finite].max()) if n_fin else None
    return {'storage_dtype': str(img.get_data_dtype()), 'on_disk_scl_slope': C.json_number(raw_slope),
            'on_disk_scl_inter': C.json_number(raw_inter),
            'nibabel_slope_intercept': [C.json_number(img.dataobj.slope), C.json_number(img.dataobj.inter)],
            'engine_read_type': engine_type,
            'engine_interpolation': 'nearest' if engine_type in C.NEAREST_STORAGE else 'linear',
            'voxels': int(data.size), 'stored_non_finite_voxels': stored_non_finite,
            'engine_non_finite_voxels': int(data.size - n_fin),
            'engine_min': lo, 'engine_max': hi, 'constant': bool(n_fin == 0 or lo == hi)}


def input_errors(series_dir, uid):
    """(nii, errors, intensity record): the shared MRI input check plus a readable intensity record. No encoding is
    refused here; an input the engine would standardize to non-finite values (e.g. a constant orthogonal image, or a
    scale factor that overflows float32) is refused by the launcher's engine-exact network-input check before any
    inference."""
    mri = _mri()
    nii, errors = mri.input_nifti_errors(series_dir, uid, mri.MAX_VOXEL_OFFSET)
    if errors:
        return nii, errors, None
    try:
        rec = intensity_record(nii)
    except Exception as exc:  # noqa: BLE001
        return nii, [f'intensities unreadable: {type(exc).__name__}: {exc}'], None
    return nii, [], rec


# ----------------------------------------------------------------------------------------------- MHA <-> NIfTI
def mha_to_temp_nifti(mha, out_nii):
    """Temporary NIfTI of an engine MHA (SimpleITK), for the shared nibabel-based grid checks."""
    import SimpleITK as sitk
    sitk.WriteImage(sitk.ReadImage(str(mha)), str(out_nii), True)
    return out_nii


def voxel_identity_errors(mha, nii):
    """Errors unless the NIfTI holds exactly the MHA's voxel values at the same indices."""
    import nibabel as nib
    import numpy as np
    import SimpleITK as sitk
    a = sitk.GetArrayFromImage(sitk.ReadImage(str(mha))).transpose(2, 1, 0)
    b = np.asanyarray(nib.load(str(nii)).dataobj)
    if a.shape != b.shape:
        return [f'voxel arrays differ in shape: {a.shape} vs {b.shape}']
    if not np.issubdtype(b.dtype, np.integer) or not np.array_equal(a, b):
        return ['standardized NIfTI voxels differ from the native MHA']
    return []


def standardize(input_nii, native_mha, out_nii, labels):
    """Native MHA checked on the input grid and saved as the standardized NIfTI (shared save_on_input_grid), then
    checked voxel for voxel against the MHA. Returns the native grid offsets."""
    mri = _mri()
    with tempfile.TemporaryDirectory() as tmp:
        t = mha_to_temp_nifti(native_mha, Path(tmp) / 'native.nii.gz')
        offsets = mri.save_on_input_grid(input_nii, t, out_nii, labels, mri.MAX_VOXEL_OFFSET)
    errs = voxel_identity_errors(native_mha, out_nii)
    if errs:
        raise RuntimeError('; '.join(errs))
    return offsets


def _array(nii):
    import nibabel as nib
    import numpy as np
    return np.asanyarray(nib.load(str(nii)).dataobj)


def label_errors(seg_nii):
    import numpy as np
    return C.label_value_errors(np.unique(_array(seg_nii)).tolist())


def uncovered_label_errors(seg_nii, cover_nii, name='segmentation'):
    """Empirical coverage check: the engine writes background in every uncovered voxel; anything else is an error."""
    seg, cov = _array(seg_nii), _array(cover_nii)
    if seg.shape != cov.shape:
        return [f'{name}: shape differs from the coverage mask']
    n = int((seg[cov == 0] != 0).sum())
    return [f'{name}: {n} labelled voxels outside the model grid'] if n else []


# ------------------------------------------------------------------------------------------------------- engine
class Engine:
    """Subprocess calls into the inference venv (launcher). The downstream fold-agreement analysis is not run here."""

    def __init__(self, home, inference_python, hf_home, timeout_s=0):
        self.home = Path(home)
        self.inference_python = str(inference_python)
        self.hf_home = str(hf_home)
        self.timeout_s = int(timeout_s or 0)
        self.launcher = self.home / 'impact_seg_launcher.py'
        self.restore_module = self.home / 'impact_seg_restore.py'
        self.manifest = self.home / 'weights' / 'snapshot_sha256.txt'

    def _call(self, cmd, record, timeout=None):
        try:
            res = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
                                 timeout=timeout)
        except subprocess.TimeoutExpired:
            raise RuntimeError(f'TIMEOUT: {Path(cmd[3]).name} {cmd[4]} exceeded {timeout} s')
        rec = json.loads(Path(record).read_text(encoding='utf-8')) if record and Path(record).exists() else {}
        if res.returncode != 0 or (record and rec.get('status') != 'OK'):
            raise RuntimeError(f"{rec.get('status', 'FAILED')}: {Path(cmd[3]).name} {cmd[4]} rc={res.returncode}: "
                               f"{rec.get('error')}\n{res.stderr[-2000:]}")
        return rec

    def _launcher(self, *args):
        return [self.inference_python, '-B', '-I', str(self.launcher), *map(str, args)]

    def verify_install(self, record):
        return self._call(self._launcher('verify-install', '--hf-home', self.hf_home, '--manifest', self.manifest,
                                         '--provenance', record), record)

    def cuda_gate(self, record):
        return self._call(self._launcher('cuda-gate', '--provenance', record), record)

    def coverage(self, nii, out_mha, record):
        return self._call(self._launcher('coverage', '--input', nii, '--output', out_mha, '--record', record), record)

    def _outer(self):
        # The launcher enforces the engine timeout (process-group kill); the outer cap only guards the launcher.
        return self.timeout_s + 600 if self.timeout_s else None

    def run(self, variant, nii, out_mha, work, record):
        return self._call(self._launcher('run', '--variant', variant, '--input', nii, '--output', out_mha,
                                         '--work', work, '--hf-home', self.hf_home, '--manifest', self.manifest,
                                         '--timeout', self.timeout_s, '--provenance', record), record, self._outer())

    def run_uncertainty(self, nii, out_dir, work, record):
        return self._call(self._launcher('run-uncertainty', '--input', nii, '--out-dir', out_dir, '--work', work,
                                         '--hf-home', self.hf_home, '--manifest', self.manifest,
                                         '--timeout', self.timeout_s, '--provenance', record), record, self._outer())


# ------------------------------------------------------------------------------------------------------ identity
def expected_identity(engine, image_build):
    """Primary (inference) identity: what a valid primary output, fresh or restored, must be bound to besides its
    input. The uncertainty mode is not part of it (a primary is reused whatever auxiliary work is requested), and
    neither is the downstream analysis code (C.inference_build_sha256)."""
    mri = _mri()
    return {'model': C.MODEL_ID, 'launcher_sha256': C.sha256_file(engine.launcher),
            'restore_sha256': C.sha256_file(engine.restore_module),
            'common_sha256': C.sha256_file(HERE / 'impact_seg_common.py'),
            'nb2_module_sha256': C.sha256_file(Path(__file__)),
            'segmentator_mri_sha256': C.sha256_file(mri.__file__),
            'manifest_sha256': C.sha256_file(engine.manifest),
            'inference_build_sha256': C.inference_build_sha256(image_build),
            'effective_prediction_lf_sha256': C.EFFECTIVE_PREDICTION_LF_SHA256, 'label_map_sha256': C.LABEL_MAP_SHA256}


def auxiliary_identity(identity, mode):
    """Auxiliary identity for a requested uncertainty mode, checked independently of the primary identity: the method,
    its effective configuration, the ordered checkpoints and (stack) the restoration code and KonfAI sources."""
    if mode not in C.UNCERTAINTY_MODES:
        raise ValueError(f'uncertainty_mode must be one of {C.UNCERTAINTY_MODES}, got {mode!r}')
    if mode == 'none':
        return {'mode': 'none'}
    aux = {'mode': mode, 'method': C.UNCERTAINTY_METHODS[mode], 'members': list(C.FOLDS),
           'checkpoints_sha256': [C.FOLD_SHA256[f] for f in C.FOLDS],
           'inference_identity_sha256': C.canonical_sha256(identity), 'launcher_sha256': identity['launcher_sha256']}
    if mode == 'stack':
        aux.update(effective_uncertainty_lf_sha256=C.EFFECTIVE_UNCERTAINTY_LF_SHA256,
                   restore_sha256=identity['restore_sha256'],
                   konfai_restore_sources_sha256=dict(C.KONFAI_RESTORE_SOURCES_SHA256))
    else:
        aux.update(effective_prediction_lf_sha256=C.EFFECTIVE_PREDICTION_LF_SHA256)
    return aux


# ------------------------------------------------------------------------------------------------ primary
def run_primary(engine, uid, nii, model_dir, work, labels, identity, intensity, image_build_sha256=None):
    """Coverage + official ens5mean + standardization + records for one series. Raises on any failure (the caller
    removes model_dir); never touches auxiliary outputs."""
    model_dir, work = Path(model_dir), Path(work)
    for d in ('segmentations', 'native', 'coverage'):
        (model_dir / d).mkdir(parents=True, exist_ok=False)
    timings = {}

    t = time.time()
    cov_mha = work / 'coverage.mha'
    cov_rec = engine.coverage(nii, cov_mha, work / 'coverage.json')
    cover_nii = model_dir / 'coverage' / f'{uid}.nii.gz'
    standardize(nii, cov_mha, cover_nii, COVER_LABELS)
    shutil.copyfile(work / 'coverage.json', model_dir / 'coverage' / 'coverage.json')
    timings['coverage_s'] = round(time.time() - t, 1)

    t = time.time()
    ens_mha = work / 'ens5mean.mha'
    run = engine.run('ens5mean', nii, ens_mha, work / 'run_ens5mean', work / 'engine_run.json')
    native = model_dir / 'native' / f'{uid}.mha'
    shutil.copyfile(ens_mha, native)
    if C.sha256_file(native) != run['output_sha256']:
        raise RuntimeError('native copy differs from the engine output')
    seg = model_dir / 'segmentations' / f'{uid}.nii.gz'
    offsets = standardize(nii, native, seg, labels)
    errs = label_errors(seg) + uncovered_label_errors(seg, cover_nii)
    if errs:
        raise RuntimeError('; '.join(errs))
    shutil.copyfile(work / 'engine_run.json', model_dir / 'engine_run.json')
    timings['ens5mean_s'] = round(time.time() - t, 1)

    (model_dir / 'label_map.json').write_text(C.dumps(
        {'model': C.MODEL_ID, 'model_id': C.MODEL_ID, 'labels': labels}, indent=2), encoding='utf-8')
    record = {'schema': C.SCHEMA_OUTPUT_RECORD, 'identity': identity,
              'identity_sha256': C.canonical_sha256(identity), 'image_build_sha256': image_build_sha256,
              'input_sha256': C.sha256_file(nii), 'intensity': intensity,
              'native_file': f'native/{uid}.mha', 'native_output_sha256': run['output_sha256'],
              'native_grid_vs_input': offsets, 'output_sha256': C.sha256_file(seg),
              'engine_run_sha256': C.sha256_file(model_dir / 'engine_run.json'),
              'checkpoints_resident': run.get('checkpoints_resident'),
              'coverage': {'mask_sha256': C.sha256_file(cover_nii),
                           'record_sha256': C.sha256_file(model_dir / 'coverage' / 'coverage.json'),
                           'method': cov_rec.get('method'), 'covered': cov_rec.get('covered'),
                           'uncovered': cov_rec.get('uncovered'),
                           'uncovered_fraction': cov_rec.get('uncovered_fraction'),
                           'empirical_check': 'no labelled voxel outside the model grid (ens5mean)'},
              'timings': timings}
    (model_dir / 'output_record.json').write_text(C.dumps(record, indent=2, sort_keys=True, default=str),
                                                 encoding='utf-8')
    errs = validate_primary(model_dir, uid, nii, labels, identity)
    if errs:
        raise RuntimeError('primary output validation failed: ' + '; '.join(errs))
    return record


def validate_primary(model_dir, uid, input_nii, labels, identity):
    """Errors (list of str) for the primary part of a <uid>/impact_seg/ directory, fresh or restored. It must be bound
    to the current input and inference identity, hold exactly the expected primary files, and pass every grid,
    label, coverage and hash check. Auxiliary entries (uncertainty_status.json, uncertainty/) are not read here."""
    mri = _mri()
    model_dir = Path(model_dir)
    errs = []
    try:
        present = {p.name for p in model_dir.iterdir()}
        if not PRIMARY_FILES <= present or present - PRIMARY_FILES - AUXILIARY_ENTRIES:
            return [f'model directory holds {sorted(present)}, expected {sorted(PRIMARY_FILES)} '
                    f'(+ {sorted(AUXILIARY_ENTRIES)})']
        seg = model_dir / 'segmentations' / f'{uid}.nii.gz'
        if sorted(p.name for p in (model_dir / 'segmentations').iterdir()) != [seg.name]:
            return [f'segmentations/ must hold exactly {seg.name}']
        native = model_dir / 'native' / f'{uid}.mha'
        if sorted(p.name for p in (model_dir / 'native').iterdir()) != [native.name]:
            return [f'native/ must hold exactly {native.name}']
        cover = model_dir / 'coverage' / f'{uid}.nii.gz'
        if sorted(p.name for p in (model_dir / 'coverage').iterdir()) != sorted([cover.name, 'coverage.json']):
            return [f'coverage/ must hold exactly {cover.name} and coverage.json']
        lm = json.loads((model_dir / 'label_map.json').read_text(encoding='utf-8'))
        if lm != {'model': C.MODEL_ID, 'model_id': C.MODEL_ID, 'labels': labels}:
            errs.append('label_map.json differs from the IMPACT-Seg label map')
        rec = json.loads((model_dir / 'output_record.json').read_text(encoding='utf-8'))
        if rec.get('schema') != C.SCHEMA_OUTPUT_RECORD:
            errs.append('output_record.json schema differs')
        if rec.get('identity') != identity or rec.get('identity_sha256') != C.canonical_sha256(identity):
            diff = sorted(k for k in set(identity) | set(rec.get('identity') or {})
                          if (rec.get('identity') or {}).get(k) != identity.get(k))
            errs.append(f'output identity differs from this run ({diff})')
        input_sha = C.sha256_file(input_nii)
        if rec.get('input_sha256') != input_sha:
            errs.append('output is bound to a different input NIfTI')
        run = json.loads((model_dir / 'engine_run.json').read_text(encoding='utf-8'))
        if C.sha256_file(model_dir / 'engine_run.json') != rec.get('engine_run_sha256'):
            errs.append('engine_run.json differs from output_record.json')
        errs += run_record_errors(run, 'ens5mean', input_sha, identity)
        if C.sha256_file(native) != run.get('output_sha256') or rec.get('native_output_sha256') != run.get('output_sha256'):
            errs.append('native/ file is not the engine output recorded by the launcher')
        if C.sha256_file(seg) != rec.get('output_sha256'):
            errs.append('segmentation SHA-256 differs from output_record.json')
        e, _ = mri.mask_errors(input_nii, seg, labels, mri.MAX_VOXEL_OFFSET)
        errs += e + label_errors(seg) + voxel_identity_errors(native, seg)
        cov = rec.get('coverage') or {}
        if C.sha256_file(cover) != cov.get('mask_sha256'):
            errs.append('coverage mask SHA-256 differs from output_record.json')
        crec = json.loads((model_dir / 'coverage' / 'coverage.json').read_text(encoding='utf-8'))
        if (C.sha256_file(model_dir / 'coverage' / 'coverage.json') != cov.get('record_sha256')
                or crec.get('status') != 'OK' or crec.get('input_sha256') != input_sha
                or crec.get('launcher_sha256') != identity['launcher_sha256']):
            errs.append('coverage record is not a valid record for this input and launcher')
        e, _ = mri.mask_errors(input_nii, cover, COVER_LABELS, mri.MAX_VOXEL_OFFSET)
        errs += [f'coverage: {x}' for x in e]
        if int((_array(cover) == 0).sum()) != crec.get('uncovered'):
            errs.append('coverage mask uncovered count differs from its record')
        errs += uncovered_label_errors(seg, cover)
    except Exception as exc:  # noqa: BLE001
        errs.append(f'unreadable or incomplete primary output: {type(exc).__name__}: {exc}')
    return errs


def run_record_errors(run, variant, input_sha, identity):
    errs = []
    if run.get('status') != 'OK' or run.get('command') != 'run' or run.get('variant') != variant:
        errs.append(f"{variant}: launcher record status {run.get('status')!r} variant {run.get('variant')!r}")
    if run.get('schema') != C.SCHEMA_RUN or run.get('app_ref') != C.APP_REF or run.get('revision') != C.REVISION:
        errs.append(f'{variant}: launcher record is not for {C.APP_REF}')
    if run.get('input_sha256') != input_sha:
        errs.append(f'{variant}: run is bound to a different input')
    if run.get('launcher_sha256') != identity['launcher_sha256']:
        errs.append(f"{variant}: run made by a different launcher")
    if run.get('weights_json') != C.expected_weights_order(variant):
        errs.append(f'{variant}: Weights.json differs from the pinned checkpoints')
    if run.get('plan') != C.EXPECTED_PLAN:
        errs.append(f'{variant}: Plan.json differs from the default plan')
    if run.get('effective_prediction_lf_sha256') != C.EFFECTIVE_PREDICTION_LF_SHA256:
        errs.append(f'{variant}: effective configuration differs from the validated one')
    return errs


# ---------------------------------------------------------------------------------------------- auxiliary
def _primary_binding(model_dir, uid):
    """The primary files an auxiliary output is bound to (it is never valid for another primary)."""
    rec = json.loads((Path(model_dir) / 'output_record.json').read_text(encoding='utf-8'))
    return {'input_sha256': rec.get('input_sha256'), 'native_output_sha256': rec.get('native_output_sha256'),
            'output_sha256': rec.get('output_sha256'),
            'coverage_mask_sha256': (rec.get('coverage') or {}).get('mask_sha256'),
            'output_record_sha256': C.sha256_file(Path(model_dir) / 'output_record.json')}


def write_status(model_dir, aux_identity, state, binding, extra=None):
    """uncertainty_status.json, written atomically (temporary file + rename in the same folder)."""
    if state not in C.UNCERTAINTY_STATES:
        raise ValueError(f'unknown uncertainty state {state!r}')
    st = {'schema': C.SCHEMA_UNCERTAINTY_STATUS, 'state': state, 'mode': aux_identity['mode'],
          'method': aux_identity.get('method'), 'identity': aux_identity,
          'identity_sha256': C.canonical_sha256(aux_identity), 'primary': binding, 'utc': _utc(), **(extra or {})}
    path = Path(model_dir) / STATUS_FILE
    tmp = path.with_name(f'.{STATUS_FILE}.tmp')
    tmp.write_text(C.dumps(st, indent=2, sort_keys=True, default=str), encoding='utf-8')
    os.replace(tmp, path)
    return st


def read_status(model_dir):
    """The status record; None when absent; {'_unreadable': reason} when it is not a readable JSON object
    (never raises: a corrupted status is reported, rejected and replaced, never trusted)."""
    p = Path(model_dir) / STATUS_FILE
    if not p.is_file():
        return None
    try:
        st = json.loads(p.read_text(encoding='utf-8'))
    except (OSError, UnicodeDecodeError, ValueError) as exc:
        return {'_unreadable': f'{type(exc).__name__}: {exc}'}
    return st if isinstance(st, dict) else {'_unreadable': f'not a JSON object ({type(st).__name__})'}


def status_class(st):
    """Auxiliary classification of one status record: None (absent), 'corrupted' (unreadable, wrong schema or
    unknown state) or its recorded state ('disabled', 'pending', 'complete', 'failed'). A recorded 'complete' is
    only a claim: validate_auxiliary decides whether it is valid."""
    if st is None:
        return None
    if '_unreadable' in st or st.get('schema') != C.SCHEMA_UNCERTAINTY_STATUS or st.get('state') not in C.UNCERTAINTY_STATES:
        return 'corrupted'
    return st['state']


def uncertainty_run_errors(run, mode, input_sha, aux_identity):
    """Checks of uncertainty/uncertainty_run.json against the auxiliary identity (method-specific)."""
    errs = []
    if mode not in C.UNCERTAINTY_METHODS:
        return [f'no uncertainty run record is valid for mode {mode!r}'], {}
    if run.get('schema') != C.SCHEMA_UNCERTAINTY_RUN or run.get('method') != C.UNCERTAINTY_METHODS[mode]:
        return [f"uncertainty_run.json schema/method {run.get('schema')!r}/{run.get('method')!r}"], {}
    if mode == 'folds':
        runs = run.get('runs') or []
        if [r.get('variant') for r in runs] != list(C.FOLDS):
            return ['uncertainty_run.json does not hold the five fold runs in order'], {}
        for f, r in zip(C.FOLDS, runs):
            errs += run_record_errors(r, f, input_sha, aux_identity)
        run_sha = {f: r.get('output_sha256') for f, r in zip(C.FOLDS, runs)}
    else:
        e = run.get('engine') or {}
        if e.get('status') != 'OK' or e.get('command') != 'run-uncertainty':
            errs.append(f"uncertainty engine record status {e.get('status')!r}")
        if e.get('app_ref') != C.APP_REF or e.get('revision') != C.REVISION:
            errs.append('uncertainty engine record is not for the pinned app')
        if e.get('input_sha256') != input_sha:
            errs.append('uncertainty run is bound to a different input')
        if e.get('launcher_sha256') != aux_identity['launcher_sha256']:
            errs.append('uncertainty run made by a different launcher')
        if e.get('restore_module_sha256') != aux_identity['restore_sha256'] or \
                (e.get('restoration') or {}).get('restore_module_sha256') != aux_identity['restore_sha256']:
            errs.append('restoration code differs from the auxiliary identity')
        if (e.get('restoration') or {}).get('konfai_sources_sha256') != aux_identity['konfai_restore_sources_sha256']:
            errs.append('KonfAI restoration sources differ from the pinned ones')
        if e.get('weights_json') != aux_identity['checkpoints_sha256']:
            errs.append('uncertainty Weights.json differs from the ordered checkpoints')
        if [(c.get('channel'), c.get('fold'), c.get('checkpoint_sha256')) for c in e.get('channel_order') or []] != \
                [(k, f, C.FOLD_SHA256[f]) for k, f in enumerate(C.FOLDS)]:
            errs.append('channel-to-fold order differs from the checkpoint order')
        if e.get('plan') != C.EXPECTED_PLAN:
            errs.append('uncertainty Plan.json differs from the default plan')
        if e.get('effective_uncertainty_lf_sha256') != aux_identity['effective_uncertainty_lf_sha256']:
            errs.append('uncertainty effective configuration differs from the validated one')
        rs = e.get('restoration') or {}
        if rs.get('stack_errors') != [] or (rs.get('stack') or {}).get('components') != len(C.FOLDS) or \
                (rs.get('stack') or {}).get('size_xyz') != (rs.get('model_grid') or {}).get('size_xyz'):
            errs.append('stack checks missing or failed in the uncertainty record')
        if not e.get('stack_sha256') or not e.get('vote_sha256'):
            errs.append('stack / vote hashes missing from the uncertainty record')
        run_sha = e.get('restored_sha256') or {}
        if [c.get('fold') for c in rs.get('channels') or []] != list(C.FOLDS) or \
                {c['fold']: c.get('sha256') for c in rs.get('channels')} != run_sha:
            errs.append('restored channel records differ')
    return errs, run_sha


def validate_auxiliary(model_dir, uid, input_nii, labels, aux_identity):
    """(state, errors) of the auxiliary part of a <uid>/impact_seg/ directory whose primary is valid. A 'complete'
    output must hold exactly the five standardized fold masks and uncertainty_run.json, every hash, grid, label and
    coverage check must pass, and it must be bound to this primary, input and auxiliary identity. 'pending' and
    'failed' must hold no uncertainty/ folder. Nothing incomplete is ever 'complete'."""
    mri = _mri()
    model_dir = Path(model_dir)
    udir = model_dir / 'uncertainty'
    st = read_status(model_dir)
    if st is None:
        return None, [f'{STATUS_FILE} missing']
    if '_unreadable' in st:
        return 'corrupted', [f"{STATUS_FILE} unreadable: {st['_unreadable']}"]
    state = st.get('state')
    errs = []
    try:
        if status_class(st) == 'corrupted':
            return 'corrupted', [f"{STATUS_FILE} schema {st.get('schema')!r} state {state!r}"]
        mode = aux_identity['mode']
        if st.get('mode') != mode:
            errs.append(f"uncertainty mode {st.get('mode')!r} != requested {mode!r}")
        if st.get('identity') != aux_identity or st.get('identity_sha256') != C.canonical_sha256(aux_identity):
            diff = sorted(k for k in set(aux_identity) | set(st.get('identity') or {})
                          if (st.get('identity') or {}).get(k) != aux_identity.get(k))
            errs.append(f'auxiliary identity differs from this run ({diff})')
        if st.get('primary') != _primary_binding(model_dir, uid):
            errs.append('auxiliary status is bound to a different primary output')
        if (mode == 'none') != (state == 'disabled'):
            errs.append(f'state {state!r} with mode {mode!r}')
        if mode not in C.UNCERTAINTY_METHODS:
            # Uncertainty disabled for this run (or an unknown requested mode): nothing auxiliary is validated
            # as reusable; a restored stack/folds output is reported by the mismatch errors above and removed.
            if mode != 'none':
                errs.append(f'requested uncertainty mode {mode!r} is not one of {sorted(C.UNCERTAINTY_METHODS)}')
            if udir.exists():
                errs.append(f'uncertainty/ present with requested mode {mode!r}')
            return state, errs
        if state != 'complete':
            if udir.exists():
                errs.append(f'uncertainty/ present in state {state!r} (incomplete auxiliary output)')
            if state == 'failed' and not (st.get('failure') or {}).get('error'):
                errs.append('failed state without failure details')
            return state, errs
        names = sorted(p.relative_to(udir).as_posix() for p in udir.rglob('*') if p.is_file()) \
            if udir.is_dir() else None
        if udir.is_dir() and sorted(p.name for p in udir.iterdir()) != ['folds', 'uncertainty_run.json']:
            names = sorted(p.name for p in udir.iterdir())
        if names != sorted(UNCERTAINTY_FILES):
            return state, errs + [f'uncertainty/ holds {names}, expected {sorted(UNCERTAINTY_FILES)}']
        got = {n: C.sha256_file(udir / n) for n in UNCERTAINTY_FILES}
        if got != st.get('files_sha256'):
            errs.append('uncertainty file hashes differ from the status record')
        input_sha = C.sha256_file(input_nii)
        run = json.loads((udir / 'uncertainty_run.json').read_text(encoding='utf-8'))
        e, run_sha = uncertainty_run_errors(run, mode, input_sha, aux_identity)
        errs += e
        masks = st.get('fold_masks') or []
        if st.get('fold_mapping') != C.fold_mapping() or run.get('fold_mapping') != C.fold_mapping():
            errs.append('fold mapping (output -> channel -> checkpoint) differs from the convention')
        if [m.get('fold') for m in masks] != list(C.FOLDS):
            errs.append('status fold_masks are not the five folds in order')
        cover = _array(model_dir / 'coverage' / f'{uid}.nii.gz')
        for m in masks:
            f = m.get('fold')
            p = udir / C.FOLD_OUTPUT.get(f, f'{f}.nii.gz')
            if m.get('checkpoint_sha256') != C.FOLD_SHA256.get(f) or m.get('sha256') != got.get(C.FOLD_OUTPUT.get(f)) \
                    or m.get('channel') != C.FOLDS.index(f) or m.get('checkpoint') != C.FOLD_CHECKPOINT_NAME[f] \
                    or m.get('file') != f'uncertainty/{C.FOLD_OUTPUT[f]}':
                errs.append(f'{f}: status record differs from the file / checkpoint')
            if m.get('native_sha256') != run_sha.get(f):
                errs.append(f'{f}: not the engine / restored output recorded by the run')
            e, _ = mri.mask_errors(input_nii, p, labels, mri.MAX_VOXEL_OFFSET)
            errs += [f'{f}: {x}' for x in e] + [f'{f}: {x}' for x in label_errors(p)]
            a = _array(p)
            if a.shape != cover.shape or int((a[cover == 0] != 0).sum()):
                errs.append(f'{f}: labelled voxels outside the model grid (or shape differs from coverage)')
    except Exception as exc:  # noqa: BLE001
        errs.append(f'unreadable or incomplete auxiliary output: {type(exc).__name__}: {exc}')
    return state, errs


def _aux_folds(engine, nii, work, stage):
    """Validation reference: five standalone single-fold runs. Returns ({fold: native mha}, run record)."""
    natives, runs = {}, []
    for f in C.FOLDS:
        out = work / f'{f}.mha'
        runs.append(engine.run(f, nii, out, work / f'run_{f}', work / f'{f}_run.json'))
        natives[f] = out
    rec = {'schema': C.SCHEMA_UNCERTAINTY_RUN, 'method': C.UNCERTAINTY_METHODS['folds'], 'members': list(C.FOLDS),
           'fold_mapping': C.fold_mapping(),
           'note': 'Validation reference: sequential single-fold runs (konfai-apps --ensemble_models '
                   'foldK.safetensors); auxiliary only, never the primary segmentation.', 'runs': runs}
    return natives, rec, {f: r['output_sha256'] for f, r in zip(C.FOLDS, runs)}


def _aux_stack(engine, nii, work, stage):
    """Optimized: one official -uncertainty run, restored by the launcher. Returns ({fold: mha}, run record)."""
    restored = work / 'restored'
    rec = engine.run_uncertainty(nii, restored, work / 'run_uncertainty', work / 'uncertainty_engine.json')
    run = {'schema': C.SCHEMA_UNCERTAINTY_RUN, 'method': C.UNCERTAINTY_METHODS['stack'], 'members': list(C.FOLDS),
           'fold_mapping': C.fold_mapping(),
           'note': 'One separate official konfai-apps -uncertainty run; InferenceStack channel k = checkpoint k of '
                   'Weights.json, restored to the input grid with KonfAI inverse transforms. InferenceStack.mha '
                   'and the official vote were temporary (hashes only). Auxiliary only, never the primary.',
           'engine': rec}
    return {f: restored / f'{f}.mha' for f in C.FOLDS}, run, dict(rec.get('restored_sha256') or {})


def run_auxiliary(engine, uid, nii, model_dir, work, labels, aux_identity):
    """Auxiliary uncertainty for one series whose primary is valid. Staged in the work folder, validated there and
    in place, then finalized: uncertainty/ appears only with a 'complete' status. Any failure leaves the primary
    untouched, removes partial auxiliary output and records state 'failed' with the stage and error. Returns the
    status record; never raises for an auxiliary failure."""
    model_dir, work = Path(model_dir), Path(work)
    mode = aux_identity['mode']
    udir = model_dir / 'uncertainty'
    binding = _primary_binding(model_dir, uid)
    t0, stage_name = time.time(), 'engine'
    timings = {}
    try:
        aw = work / 'aux'
        shutil.rmtree(aw, ignore_errors=True)
        aw.mkdir(parents=True)
        stage = aw / 'stage' / 'uncertainty'
        stage.mkdir(parents=True)
        natives, run, native_sha = (_aux_stack if mode == 'stack' else _aux_folds)(engine, nii, aw, stage)
        timings['engine_and_restore_s'] = round(time.time() - t0, 1)
        stage_name = 'standardize'
        t = time.time()
        cover_nii = model_dir / 'coverage' / f'{uid}.nii.gz'
        masks = []
        (stage / 'folds').mkdir()
        for f in C.FOLDS:
            std = stage / C.FOLD_OUTPUT[f]
            if C.sha256_file(natives[f]) != native_sha.get(f):
                raise RuntimeError(f'{f}: fold output differs from the launcher record')
            standardize(nii, natives[f], std, labels)
            e = label_errors(std) + uncovered_label_errors(std, cover_nii, f)
            if e:
                raise RuntimeError('; '.join(e))
            masks.append({'fold': f, 'channel': C.FOLDS.index(f), 'checkpoint': C.FOLD_CHECKPOINT_NAME[f],
                          'checkpoint_sha256': C.FOLD_SHA256[f], 'file': f'uncertainty/{C.FOLD_OUTPUT[f]}',
                          'sha256': C.sha256_file(std),
                          'native_sha256': native_sha[f]})
        (stage / 'uncertainty_run.json').write_text(C.dumps(run, indent=2, sort_keys=True, default=str),
                                                    encoding='utf-8')
        timings['standardize_s'] = round(time.time() - t, 1)
        stage_name = 'finalize'
        files = {n: C.sha256_file(stage / n) for n in UNCERTAINTY_FILES}
        if _primary_binding(model_dir, uid) != binding:
            raise RuntimeError('primary output changed during auxiliary work')
        if udir.exists():
            shutil.rmtree(udir)
        os.replace(stage, udir) if _same_fs(stage, model_dir) else shutil.move(str(stage), str(udir))
        timings['auxiliary_total_s'] = round(time.time() - t0, 1)
        st = write_status(model_dir, aux_identity, 'complete', binding,
                          {'files_sha256': files, 'fold_masks': masks, 'fold_mapping': C.fold_mapping(),
                           'timings': timings})
        state, errs = validate_auxiliary(model_dir, uid, nii, labels, aux_identity)
        if state != 'complete' or errs:
            raise RuntimeError('auxiliary validation failed after finalization: ' + '; '.join(errs))
        return st
    except Exception as exc:  # noqa: BLE001
        shutil.rmtree(udir, ignore_errors=True)
        return write_status(model_dir, aux_identity, 'failed', binding,
                            {'failure': {'stage': stage_name, 'error': f'{type(exc).__name__}: {exc}'[:4000],
                                         'traceback': traceback.format_exc()[-3000:]},
                             'timings': {**timings, 'auxiliary_total_s': round(time.time() - t0, 1)}})


def _same_fs(a, b):
    try:
        return os.stat(a).st_dev == os.stat(b).st_dev
    except OSError:
        return False


def reset_auxiliary(model_dir, uid, aux_identity):
    """Remove any auxiliary output and record the starting state for the requested mode: 'disabled' (mode none) or
    'pending' (auxiliary work still to do). Never touches the primary."""
    shutil.rmtree(Path(model_dir) / 'uncertainty', ignore_errors=True)
    state = 'disabled' if aux_identity['mode'] == 'none' else 'pending'
    return write_status(model_dir, aux_identity, state, _primary_binding(model_dir, uid))


def process_series(engine, uid, nii, model_dir, work, labels, identity, aux_identity, intensity,
                   restored=False, save_checkpoint=None, image_build_sha256=None):
    """One series, primary then auxiliary, each validated separately. Returns a summary dict.

    Primary: a restored primary is reused only if it validates against this input and inference identity; otherwise
    model_dir is removed and the primary re-run. A failed primary raises (the caller removes the series): it is never
    accepted. With checkpointing, the validated primary is saved (auxiliary state 'pending' or 'disabled') before any
    auxiliary work starts.
    Auxiliary: a restored 'complete' output is kept only if it validates against this primary and the auxiliary
    identity; anything else (pending, failed, tampered, other mode or identity) is removed and recomputed without
    repeating the primary. An auxiliary failure records state 'failed'; the primary survives. The checkpoint is
    updated after a successful auxiliary completion."""
    model_dir, work = Path(model_dir), Path(work)
    out = {'primary': None, 'uncertainty': None, 'primary_reused': False, 'auxiliary_reused': False,
           'primary_rejected': None, 'auxiliary_rejected': None, 'timings': {}}
    if restored and model_dir.is_dir():
        perrs = validate_primary(model_dir, uid, nii, labels, identity)
        if perrs:
            out['primary_rejected'] = perrs
        else:
            out['primary_reused'] = True
    if not out['primary_reused']:
        shutil.rmtree(model_dir, ignore_errors=True)
        t = time.time()
        rec = run_primary(engine, uid, nii, model_dir, work, labels, identity, intensity, image_build_sha256)
        out['timings'].update(rec['timings'])
        out['timings']['primary_s'] = round(time.time() - t, 1)
    out['primary'] = 'reused' if out['primary_reused'] else 'computed'

    state, aerrs = validate_auxiliary(model_dir, uid, nii, labels, aux_identity)
    ok_disabled = aux_identity['mode'] == 'none' and state == 'disabled' and not aerrs
    ok_complete = aux_identity['mode'] != 'none' and state == 'complete' and not aerrs
    if ok_disabled or ok_complete:
        out['auxiliary_reused'] = ok_complete
        out['uncertainty'] = read_status(model_dir)
        if not out['primary_reused'] and save_checkpoint:
            save_checkpoint()
        return out
    if state is not None:
        out['auxiliary_rejected'] = {'state': state, 'errors': aerrs}
    st = reset_auxiliary(model_dir, uid, aux_identity)
    if save_checkpoint and (not out['primary_reused'] or aerrs or state != st['state']):
        save_checkpoint()                    # validated primary first, auxiliary 'pending' / 'disabled'
    if aux_identity['mode'] != 'none':
        st = run_auxiliary(engine, uid, nii, model_dir, work, labels, aux_identity)
        out['timings'].update(st.get('timings') or {})
        if st['state'] == 'complete' and save_checkpoint:
            save_checkpoint()                # updated after successful completion
    perrs = validate_primary(model_dir, uid, nii, labels, identity)
    if perrs:                                 # never expected: auxiliary work does not touch the primary
        raise RuntimeError('primary output invalid after auxiliary work: ' + '; '.join(perrs))
    out['uncertainty'] = st
    return out


def prune_invalid_outputs(seg_dir, nifti_dir, labels, identity, aux_identity):
    """Final Boundary-B gate: remove every <uid>/impact_seg/ whose primary fails validation, every series whose
    reference.nii.gz is not the input NIfTI byte for byte, and the series if nothing valid remains. An invalid
    auxiliary output alone never removes a valid primary: it is removed and recorded as 'failed'.
    Returns ({uid: [errors]} removed, {uid: [errors]} auxiliary outputs downgraded to failed)."""
    removed, downgraded = {}, {}
    for sdir in sorted(p for p in Path(seg_dir).iterdir() if p.is_dir()):
        uid = sdir.name
        mdir = sdir / C.MODEL_ID
        inp = Path(nifti_dir) / uid / f'{uid}.nii.gz'
        ref = sdir / 'reference.nii.gz'
        if not ref.is_file() or not inp.is_file() or C.sha256_file(ref) != C.sha256_file(inp):
            removed[uid] = ['reference.nii.gz missing or not the input NIfTI']
            shutil.rmtree(sdir, ignore_errors=True)
            continue
        if mdir.is_dir():
            errs = validate_primary(mdir, uid, inp, labels, identity)
            if errs:
                shutil.rmtree(mdir, ignore_errors=True)
                removed[uid] = errs
            else:
                state, aerrs = validate_auxiliary(mdir, uid, inp, labels, aux_identity)
                if aerrs:
                    downgraded[uid] = aerrs
                    shutil.rmtree(mdir / 'uncertainty', ignore_errors=True)
                    for n in (p for p in mdir.iterdir() if p.name not in PRIMARY_FILES):
                        shutil.rmtree(n) if n.is_dir() else n.unlink()
                    binding = _primary_binding(mdir, uid)
                    if aux_identity['mode'] == 'none':
                        write_status(mdir, aux_identity, 'disabled', binding)
                    else:
                        write_status(mdir, aux_identity, 'failed', binding,
                                     {'failure': {'stage': 'final_gate', 'error': '; '.join(aerrs)[:4000]}})
        extra = [p.name for p in sdir.iterdir() if p.name not in (C.MODEL_ID, 'reference.nii.gz')]
        if extra:
            removed.setdefault(uid, []).append(f'unexpected entries removed: {extra}')
            for n in extra:
                p = sdir / n
                shutil.rmtree(p, ignore_errors=True) if p.is_dir() else p.unlink()
        if not (mdir / 'segmentations').is_dir():
            shutil.rmtree(sdir, ignore_errors=True)
    return removed, downgraded


def uncertainty_summary(seg_dir, series_uids, aux_identity):
    """Cohort-level auxiliary completeness (engine_provenance.json 'uncertainty')."""
    by_state = {s: [] for s in (*C.UNCERTAINTY_STATES, 'corrupted')}
    failures, missing = {}, []
    for uid in series_uids:
        mdir = Path(seg_dir) / uid / C.MODEL_ID
        if not (mdir / 'segmentations').is_dir():
            missing.append(uid)
            continue
        st = read_status(mdir)
        by_state[status_class(st) or 'corrupted'].append(uid)          # a primary without a status: corrupted
        if status_class(st) == 'failed':
            failures[uid] = {k: (st.get('failure') or {}).get(k) for k in ('stage', 'error')}
    delivered = [u for s in by_state.values() for u in s]
    requested = aux_identity['mode'] != 'none'
    return {'mode': aux_identity['mode'], 'method': aux_identity.get('method'),
            'identity_sha256': C.canonical_sha256(aux_identity),
            'series_with_primary': len(delivered), 'states': {k: sorted(v) for k, v in by_state.items()},
            'failed': failures, 'series_without_primary': sorted(missing),
            'complete_for_all_delivered': (not requested) or (len(by_state['complete']) == len(delivered)),
            'complete_for_all_requested': (not requested) or (sorted(by_state['complete']) == sorted(series_uids))}


# ------------------------------------------------------------------------------------------- image and archives
def image_build_errors(home, build):
    """Errors unless image_build.json exists and every file it fingerprints is the file this run uses: inference code,
    vendored geometry, Dockerfile, locks, snapshot manifest, and (section 'analysis') the downstream analysis code,
    its vendored module and lock. Real execution refuses to run on a mismatch."""
    home = Path(home)
    if not build:
        return ['image_build.json missing: not running in a built IMPACT-Seg image']
    errs = []
    if build.get('schema') != C.SCHEMA_IMAGE_BUILD:
        errs.append(f"image_build.json schema {build.get('schema')!r}")
    files, want = {}, {}
    for sec in (build, build.get('analysis') or {}):
        for f, sha in (sec.get('code_sha256') or {}).items():
            files[f], want[f] = home / f, sha
        for f, sha in (sec.get('vendor_sha256') or {}).items():
            files[f'vendor/{f}'], want[f'vendor/{f}'] = home / 'vendor' / f, sha
        for f, sha in (sec.get('locks_sha256') or {}).items():
            files[f'lock/{f}'], want[f'lock/{f}'] = home / 'lock' / f, sha
    files['Dockerfile'], want['Dockerfile'] = home / 'Dockerfile', build.get('dockerfile_sha256')
    for rel in C.INFERENCE_CODE + C.ANALYSIS_CODE + ('vendor/ims_analysis.py', 'vendor/ims_geometry.py'):
        if rel not in want:
            errs.append(f'image_build.json does not fingerprint {rel}')
    if set(build.get('code_sha256') or {}) != set(C.INFERENCE_CODE) or \
            set((build.get('analysis') or {}).get('code_sha256') or {}) != set(C.ANALYSIS_CODE):
        errs.append('image_build.json inference / analysis code sections differ from the expected files')
    for rel, p in files.items():
        if not p.is_file() or C.sha256_file(p) != want[rel]:
            errs.append(f'{rel} differs from the image build record')
    man = home / 'weights' / 'snapshot_sha256.txt'
    if not man.is_file() or C.sha256_file(man) != build.get('snapshot_manifest_sha256'):
        errs.append('snapshot manifest differs from the image build record')
    return errs


def _pipeline(cmd):
    """Run a shell pipeline with pipefail, so a failure of any stage (lz4 or tar) fails the call."""
    res = subprocess.run(['bash', '-o', 'pipefail', '-c', cmd], stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                         text=True)
    if res.returncode != 0:
        raise RuntimeError(f'archive command failed (rc={res.returncode}): {cmd}\n{res.stderr[-2000:]}')
    return res.stdout


def unpack_archive(archive, dest_parent):
    """lz4 | tar -x with pipefail, then check that every member listed in the archive exists after extraction."""
    import shlex
    a, d = shlex.quote(str(archive)), shlex.quote(str(dest_parent))
    members = [m for m in _pipeline(f'lz4 -d -c {a} | tar -tf -').splitlines() if m and not m.endswith('/')]
    if not members:
        raise RuntimeError(f'{archive} holds no files')
    _pipeline(f'lz4 -d -c {a} | tar -xf - -C {d}')
    missing = [m for m in members if not (Path(dest_parent) / m).is_file()]
    if missing:
        raise RuntimeError(f'{len(missing)} archive members missing after extraction: {missing[:5]}')
    return members


def pack_archive(src_dir, archive):
    """tar | lz4 with pipefail, then verify the archive: it decompresses and lists exactly the files of src_dir."""
    import shlex
    src_dir = Path(src_dir)
    s, n, a = shlex.quote(str(src_dir.parent)), shlex.quote(src_dir.name), shlex.quote(str(archive))
    _pipeline(f'tar -cf - -C {s} {n} | lz4 -q -f - {a}')
    listed = sorted(m.rstrip('/') for m in _pipeline(f'lz4 -d -c {a} | tar -tf -').splitlines()
                    if m and not m.endswith('/'))
    want = sorted(f'{src_dir.name}/{p.relative_to(src_dir).as_posix()}' for p in src_dir.rglob('*') if p.is_file())
    if listed != want:
        raise RuntimeError(f'archive lists {len(listed)} files, {src_dir} holds {len(want)}')
    return len(want)


# ------------------------------------------------------------------------------------------------ archive root
def bundle_snomed(snomed_dir, seg_dir):
    """Baked SNOMED mapping (optional; supplied to the image build from outside the repository). Same rules as
    totalseg_mr: one snomed_mapping_impact_seg*.csv, its status file, the approval record only when approved."""
    snomed_dir, seg_dir = Path(snomed_dir), Path(seg_dir)
    csvs = sorted(snomed_dir.glob(f'snomed_mapping_{C.MODEL_ID}*.csv')) if snomed_dir.is_dir() else []
    if len(csvs) > 1:
        raise RuntimeError(f'more than one baked SNOMED mapping: {[c.name for c in csvs]}')
    if not csvs:
        return {'snomed_table': None}
    status_file = snomed_dir / 'snomed_mapping_status.json'
    if not status_file.exists():
        raise RuntimeError(f'{csvs[0].name} has no snomed_mapping_status.json; refusing to bundle')
    st = json.loads(status_file.read_text(encoding='utf-8'))
    if st.get('sha256') != C.sha256_file(csvs[0]):
        raise RuntimeError('snomed_mapping_status.json sha256 does not match the baked mapping')
    shutil.copy(str(csvs[0]), str(seg_dir / 'snomed_mapping.csv'))
    shutil.copy(str(status_file), str(seg_dir / 'snomed_mapping_status.json'))
    approval = snomed_dir / 'snomed_mapping_approval.json'
    if approval.exists():
        shutil.copy(str(approval), str(seg_dir / 'snomed_mapping_approval.json'))
    return {'snomed_table': str(csvs[0]), 'snomed_mapping_status': st.get('status'),
            'snomed_mapping_sha256': C.sha256_file(seg_dir / 'snomed_mapping.csv'),
            'snomed_mapping_source': st.get('source'),
            'snomed_mapping_approval_sha256': C.sha256_file(approval) if approval.exists() else None}


def engine_provenance(identity, aux_identity, install, gate, mapping, image_build, restored, extra=None):
    """engine_provenance.json at the Boundary-B root. nb3 reads engine/version (SEG algorithm name and series
    description), model_id and the snomed_mapping_* governance fields."""
    dists = (install or {}).get('distributions') or {}
    return {'engine': C.ENGINE_NAME, 'version': C.ENGINE_VERSION, 'build': 'pypi', 'model_id': C.MODEL_ID,
            'framework': {'konfai': dists.get('konfai'), 'konfai-apps': dists.get('konfai-apps'),
                          'impact-seg-konfai': dists.get('impact-seg-konfai'), 'torch': dists.get('torch'),
                          'numpy': dists.get('numpy'), 'simpleitk': dists.get('simpleitk')},
            'inference_distributions_sha256': (install or {}).get('distributions_sha256'),
            'application': {'app_ref': C.APP_REF, 'repository': C.HF_REPO, 'revision': C.REVISION,
                            'app': C.APP_NAME, 'files_sha256': (install or {}).get('snapshot_files_sha256')},
            'checkpoints': [{'fold': f, 'sha256': C.FOLD_SHA256[f]} for f in C.FOLDS],
            'primary': 'official ens5mean: konfai-apps infer without --ensemble_models; probability Mean of the five '
                       'folds (KonfAI rewrites combine/reduction to Mean without -uncertainty); suppressed IDs '
                       f'{list(C.SUPPRESSED_IDS)} via ignore_classes',
            'effective_prediction_lf_sha256': C.EFFECTIVE_PREDICTION_LF_SHA256, 'expected_plan': C.EXPECTED_PLAN,
            'identity': identity, 'identity_sha256': C.canonical_sha256(identity),
            'uncertainty_mode': aux_identity['mode'], 'auxiliary_identity': aux_identity,
            'auxiliary_identity_sha256': C.canonical_sha256(aux_identity),
            'coverage_method': 'engine_transform (konfai Canonical + Resample inverse)',
            'image_build': image_build, 'image_build_sha256': C.canonical_sha256(image_build) if image_build else None,
            'inference_build_sha256': identity['inference_build_sha256'],
            'cuda_gate': (gate or {}).get('cuda_gate'), 'checkpoint_restored_series': restored,
            'snomed_mapping_governance': 'cloudsegmentator.snomed_mapping_approval/1', **(mapping or {}),
            **(extra or {})}
