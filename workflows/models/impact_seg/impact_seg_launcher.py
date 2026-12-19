"""IMPACT-Seg launcher: the only way nb2 runs the engine. Runs in the inference venv (KonfAI 1.9.0, torch, SimpleITK).

Subcommands (each writes one JSON record with --provenance / --record; exit code 0 only on success):
  verify-install  snapshot files against the manifest, exact package versions, app terminology
  cuda-gate       CUDA device usable for float16/float32 3-D convolution, matches CPU within tolerance
  coverage        input-grid voxels the engine can predict, from KonfAI's own transforms (no model involved)
  run             one official konfai-apps call (variant ens5mean or a single fold), then checks the records
  run-uncertainty one separate official `-uncertainty` call (auxiliary), stack checks, KonfAI-inverse restoration

The run is the pinned official configuration, unchanged: `konfai-apps infer HCedric/IMPACTSeg@<rev>:fine-3d` with no
--set, no preset and no -uncertainty (KonfAI then rewrites the app to a probability Mean over the checkpoints).
run-uncertainty is the same call with -uncertainty only; it never produces the primary segmentation.
Nothing is retried or changed after a failure: a timeout, an out-of-memory failure, a re-planned run (Plan.json differs
from the default plan), a different effective configuration or a CPU run is an error.
"""
from __future__ import annotations

import argparse
import datetime
import importlib.metadata
import json
import os
import re
import shutil
import signal
import subprocess
import sys
import time
import traceback
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import impact_seg_common as C  # noqa: E402

STRIP_ENV = ('PYTHONPATH', 'PYTHONHOME', 'HF_TOKEN', 'HUGGING_FACE_HUB_TOKEN', 'HF_HUB_CACHE', 'HUGGINGFACE_HUB_CACHE')
OOM_PATTERNS = re.compile(r'out of memory|OutOfMemoryError|CUDA error: out of memory|MemoryError|'
                          r'std::bad_alloc|Killed', re.IGNORECASE)
ENGINE_MODULE = 'konfai_apps'   # `python -m konfai_apps` == the konfai-apps console script (konfai_apps:main_apps)
GEOMETRY_TOL = 1e-4     # engine output header vs input header (mm / direction cosine); nb2 applies the 0.1-voxel test


def _now():
    return datetime.datetime.now(datetime.timezone.utc).isoformat()


def _write(path, rec):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    # Strict JSON: a NaN or infinity is an error here, never a non-standard literal in a record.
    Path(path).write_text(C.dumps(rec, indent=2, sort_keys=True, default=str), encoding='utf-8')


def distributions():
    out = {}
    for d in importlib.metadata.distributions():
        name = (d.metadata.get('Name') or '').lower().replace('_', '-')
        if name:
            out[name] = d.version
    return dict(sorted(out.items()))


def distribution_errors(dists):
    return [f'{n}=={dists.get(n)} (expected {v})' for n, v in C.INFERENCE_DISTRIBUTIONS.items() if dists.get(n) != v]


def child_env(hf_home, tmp):
    """Offline engine environment (as the research runner): pinned HF cache, no network, no requirement install."""
    env = {k: v for k, v in os.environ.items() if not k.upper().startswith('PIP_') and k.upper() not in STRIP_ENV}
    dead = 'http://127.0.0.1:9'
    env.update({'HF_HOME': str(hf_home), 'HF_HUB_OFFLINE': '1', 'HF_HUB_DISABLE_TELEMETRY': '1',
                'KONFAI_APPS_INSTALL_REQUIREMENTS': '0', 'HTTP_PROXY': dead, 'HTTPS_PROXY': dead, 'http_proxy': dead,
                'https_proxy': dead, 'NO_PROXY': '', 'PYTHONDONTWRITEBYTECODE': '1', 'PYTHONNOUSERSITE': '1',
                'PYTHONUTF8': '1', 'TEMP': str(tmp), 'TMP': str(tmp), 'TMPDIR': str(tmp)})
    return env


# ------------------------------------------------------------------------------------------------- verify-install
def snapshot_errors(hf_home, manifest):
    snap = C.snapshot_dir(hf_home)
    want = C.read_manifest(manifest)
    errs, files = [], {}
    for rel, sha in sorted(want.items()):
        p = snap / rel
        got = C.sha256_file(p) if p.is_file() else None
        files[rel] = got
        if got != sha:
            errs.append(f'{rel}: sha256 {got} != manifest {sha}')
    present = sorted(p.relative_to(snap).as_posix() for p in snap.rglob('*') if p.is_file()) if snap.is_dir() else []
    extra = sorted(set(present) - set(want))
    if extra:
        errs.append(f'files in the snapshot that the manifest does not list: {extra[:10]}')
    for f, sha in C.FOLD_SHA256.items():
        if want.get(f'{C.APP_NAME}/{f}.safetensors') != sha:
            errs.append(f'manifest {f} sha256 differs from the pinned fold hash')
    return errs, files


def cmd_verify_install(a):
    rec = {'schema': 'cloudsegmentator.impact_seg_install/1', 'command': 'verify-install', 'utc': _now(),
           'app_ref': C.APP_REF, 'launcher_sha256': C.sha256_file(__file__)}
    errs, files = snapshot_errors(a.hf_home, a.manifest)
    rec['snapshot_files_sha256'] = files
    dists = distributions()
    rec['distributions'] = dists
    rec['distributions_sha256'] = C.canonical_sha256(dists)
    errs += distribution_errors(dists)
    try:
        labels = C.label_map_from_app(C.snapshot_dir(a.hf_home) / C.APP_NAME / 'app.json')
        rec['label_count'] = len(labels)
    except Exception as exc:  # noqa: BLE001
        errs.append(f'label map: {exc}')
    rec['errors'] = errs
    rec['status'] = 'OK' if not errs else 'FAILED'
    _write(a.provenance, rec)
    return 0 if not errs else 1


# ------------------------------------------------------------------------------------------------------ cuda-gate
def nvidia_smi():
    try:
        out = subprocess.run(['nvidia-smi', '--query-gpu=name,driver_version,memory.total', '--format=csv,noheader'],
                             stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, timeout=60)
        head = subprocess.run(['nvidia-smi'], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, timeout=60)
        m = re.search(r'CUDA Version:\s*([0-9.]+)', head.stdout)
        return {'rc': out.returncode, 'query': out.stdout.strip(), 'driver_cuda_version': m.group(1) if m else None}
    except Exception as exc:  # noqa: BLE001
        return {'error': f'{type(exc).__name__}: {exc}'}


def cmd_cuda_gate(a):
    rec = {'schema': C.SCHEMA_GATE, 'command': 'cuda-gate', 'utc': _now(), 'launcher_sha256': C.sha256_file(__file__)}
    ev = {'nvidia_smi': nvidia_smi()}
    passed, err = False, None
    try:
        import torch
        ev.update(torch=torch.__version__, torch_cuda_runtime=torch.version.cuda, cudnn=torch.backends.cudnn.version(),
                  cuda_available=torch.cuda.is_available())
        if not torch.cuda.is_available():
            raise RuntimeError('torch.cuda.is_available() is False')
        dev = torch.device('cuda:0')
        ev.update(device_name=torch.cuda.get_device_name(0),
                  capability='.'.join(map(str, torch.cuda.get_device_capability(0))),
                  arch_list=torch.cuda.get_arch_list(), total_memory_gib=round(
                      torch.cuda.get_device_properties(0).total_memory / 2 ** 30, 2))
        g = torch.Generator().manual_seed(0)
        x = torch.randn(1, 1, 32, 32, 32, generator=g)
        w = torch.randn(4, 1, 3, 3, 3, generator=g)
        ref = torch.nn.functional.conv3d(x, w, padding=1)
        got32 = torch.nn.functional.conv3d(x.to(dev), w.to(dev), padding=1).cpu()
        with torch.autocast('cuda', dtype=torch.float16):
            got16 = torch.nn.functional.conv3d(x.to(dev), w.to(dev), padding=1).float().cpu()
        ev['max_abs_diff_fp32'] = float((ref - got32).abs().max())
        ev['max_abs_diff_autocast_fp16'] = float((ref - got16).abs().max())
        scale = float(ref.abs().max())
        if not (ev['max_abs_diff_fp32'] <= 1e-3 * scale and ev['max_abs_diff_autocast_fp16'] <= 2e-2 * scale):
            raise RuntimeError(f"GPU convolution differs from CPU: fp32 {ev['max_abs_diff_fp32']:.3g}, "
                               f"fp16 {ev['max_abs_diff_autocast_fp16']:.3g} (scale {scale:.3g})")
        passed = True
    except Exception as exc:  # noqa: BLE001
        err = f'{type(exc).__name__}: {exc}'
    rec['cuda_gate'] = {'passed': passed, 'evidence': ev}
    rec['error'] = err
    rec['status'] = 'OK' if passed else 'FAILED'
    _write(a.provenance, rec)
    return 0 if passed else 1


# ------------------------------------------------------------------------------------------------------- coverage
def engine_coverage(nii):
    """Input-grid voxels the engine writes from the model grid: KonfAI's own Canonical and Resample transforms
    (effective configuration: Canonical RAS fill 0, Resample 1.5/1.5/2.0 align extent, both inverted on output)
    applied to a zero volume, then the inverse of a ones volume. Returns (covered bool [z,y,x], model grid xyz)."""
    import torch
    from konfai.data.transform.resample import Resample
    from konfai.data.transform.shape import Canonical
    from konfai.utils.dataset.attribute import get_infos
    size, attr = get_infos(str(nii))
    can = Canonical(inverse=True)
    res = Resample(spacing=list(C.MODEL_SPACING), align='extent', inverse=True, fill=0.0, precision='exact')
    z = res('Volume', can('Volume', torch.zeros((1, *size[1:]), dtype=torch.float32), attr), attr)
    back = can.inverse('Volume', res.inverse('Volume', torch.ones_like(z, dtype=torch.uint8), attr), attr)
    return back[0].numpy() > 0, [int(n) for n in z.shape[1:]][::-1]


def network_input_check(nii):
    """The engine's own reader and first two input stages, on the real image: sitk.ReadImage + image_to_data (the
    KonfAI dataset reader), Canonical (RAS, oblique inputs resampled with fill 0), then Standardize (global z-score,
    statistics in float64 applied in float32), with the effective configuration's parameters. The network input is
    invalid only if a value is non-finite after these stages (e.g. a constant orthogonal image, or a scale factor that
    overflows float32); no encoding is refused otherwise. Returns the record; raises nothing."""
    import numpy as np
    import SimpleITK as sitk
    import torch
    from konfai.data.transform.intensity import Standardize
    from konfai.data.transform.shape import Canonical
    from konfai.utils.dataset.attribute import get_infos, image_to_data
    _, attr = get_infos(str(nii))
    data, _ = image_to_data(sitk.ReadImage(str(nii)))
    x = torch.from_numpy(np.asarray(data))
    after_reader = int(x.numel() - torch.isfinite(x).sum()) if x.is_floating_point() else 0
    canon = Canonical(inverse=True)('Volume', x, attr)
    z = Standardize(lazy=False, mean=None, std=None, mask=None, inverse=False, nonzero=False)('Volume', canon, attr)
    bad = int(z.numel() - torch.isfinite(z).sum())
    return {'reader_dtype': str(x.dtype).replace('torch.', ''), 'non_finite_after_reader': after_reader,
            'canonical_voxels': int(canon.numel()), 'non_finite_after_standardize': bad, 'valid': bad == 0}


def cmd_coverage(a):
    import numpy as np
    import SimpleITK as sitk
    sys.path.insert(0, str(HERE / 'vendor'))
    import ims_geometry as G
    rec = {'schema': C.SCHEMA_COVERAGE, 'command': 'coverage', 'utc': _now(), 'launcher_sha256': C.sha256_file(__file__),
           'input_sha256': C.sha256_file(a.input)}
    try:
        rec['network_input'] = network_input_check(a.input)
        if not rec['network_input']['valid']:
            raise RuntimeError(f"invalid network input: {rec['network_input']['non_finite_after_standardize']} "
                               'non-finite values after the engine reader, Canonical and Standardize')
        native = sitk.ReadImage(str(a.input))
        cover, model_xyz = engine_coverage(a.input)
        if cover.shape != tuple(native.GetSize())[::-1]:
            raise RuntimeError(f'engine coverage shape {cover.shape} != input array {tuple(native.GetSize())[::-1]}')
        recon = G.coverage_masks(native)
        canon = recon['canonical']
        predicted = recon['native_covered']
        n = int(cover.size)
        unc = int((~cover).sum())
        D = np.array(native.GetDirection()).reshape(3, 3)
        obl = G.obliquity_deg(D)
        P = np.round(np.linalg.inv(D) @ np.diag([-1.0, -1.0, 1.0]))
        perm = bool(np.allclose(np.linalg.inv(D) @ np.diag([-1.0, -1.0, 1.0]), P, atol=1e-6))
        mg = G.model_grid_from_canonical(canon, C.MODEL_SPACING)
        rec.update({
            'method': 'engine_transform', 'engine': 'konfai 1.9.0 Canonical(inverse=True) + Resample(1.5,1.5,2.0, '
                      'align=extent, fill=0, inverse=True); inverse of a ones volume, nonzero = covered',
            'basis': 'predicted from the engine transforms; confirmed per series after inference only in the sense '
                     'that the output is background in every uncovered voxel (nb2)',
            'voxels': n, 'covered': n - unc, 'uncovered': unc,
            'covered_fraction': round((n - unc) / n, 9), 'uncovered_fraction': round(unc / n, 9),
            'native_grid': {'size_xyz': list(native.GetSize()), 'spacing_xyz': list(native.GetSpacing()),
                            'origin_lps': list(native.GetOrigin()), 'direction': list(native.GetDirection())},
            'canonical_grid': {'size_xyz': list(canon.GetSize()), 'spacing_xyz': list(canon.GetSpacing()),
                               'origin_lps': list(canon.GetOrigin()), 'direction': list(canon.GetDirection())},
            'canonical_is_signed_permutation': perm,
            'canonical_mapping': 'exact signed permutation' if perm else 'world-space resample (oblique input)',
            'obliquity_deg': round(obl, 6),
            'model_grid': {'size_xyz': model_xyz, 'spacing_xyz': mg['spacing_xyz'],
                           'reconstructed_size_xyz': mg['size_xyz']},
            'patches_128_overlap_0.5': _patch_count(model_xyz),
            'reconstruction': {'method': 'ims_geometry.coverage_masks (world-space nearest-neighbour containment)',
                               'uncovered': int((~predicted).sum()),
                               'disagreement_voxels': int((predicted != cover).sum())},
        })
        if mg['size_xyz'] != model_xyz:
            raise RuntimeError(f'model grid {model_xyz} differs from the reconstruction {mg["size_xyz"]}')
        if unc == n:
            raise RuntimeError('no input voxel is covered by the model grid')
        out = sitk.GetImageFromArray(cover.astype(np.uint8))
        out.CopyInformation(native)
        sitk.WriteImage(out, str(a.output), True)
        rec['mask_sha256'] = C.sha256_file(a.output)
        rec['status'] = 'OK'
    except Exception as exc:  # noqa: BLE001
        rec.update(status='FAILED', error=f'{type(exc).__name__}: {exc}', traceback=traceback.format_exc()[-3000:])
    _write(a.record, rec)
    return 0 if rec['status'] == 'OK' else 1


def _patch_count(model_xyz):
    import math
    step = int(C.PATCH_SIZE[0] * (1 - C.PATCH_OVERLAP))
    out = 1
    for n in model_xyz:
        out *= 1 + max(0, math.ceil((n - C.PATCH_SIZE[0]) / step))
    return out


# ------------------------------------------------------------------------------------------------------------ run
def effective_config_errors(pred, uncertainty=False):
    """Semantic checks of the effective Prediction.yml (independent of the hash). uncertainty=False: the primary
    probability Mean; uncertainty=True: the official -uncertainty configuration (Concat of the checkpoint outputs,
    InferenceStack in Seg mode, then uint8)."""
    import yaml
    cfg = yaml.safe_load(Path(pred).read_text(encoding='utf-8'))['Predictor']
    errs = []
    want = 'Concat' if uncertainty else 'Mean'
    if cfg.get('combine') != want:
        errs.append(f"combine {cfg.get('combine')!r} != {want!r}")
    if cfg.get('train_name') != C.TRAIN_NAME:
        errs.append(f"train_name {cfg.get('train_name')!r}")
    ds = cfg.get('Dataset') or {}
    if ds.get('augmentations') not in ({}, None):
        errs.append('test-time augmentations present')
    p = ds.get('Patch') or {}
    if (list(p.get('patch_size') or []) != list(C.PATCH_SIZE) or p.get('overlap') != C.PATCH_OVERLAP
            or p.get('pad_value') != -2 or p.get('mode') != 'tile'):
        errs.append(f'patching differs: {p}')
    outs = cfg.get('outputs_dataset') or {}
    if len(outs) != 1:
        errs.append(f'{len(outs)} output datasets (expected 1)')
    for name, o in outs.items():
        od = (o or {}).get('OutputDataset') or {}
        if od.get('reduction') != want:
            errs.append(f"{name}: reduction {od.get('reduction')!r} != {want!r}")
        if list(od.get('ignore_classes') or []) != list(C.SUPPRESSED_IDS):
            errs.append(f"{name}: ignore_classes {od.get('ignore_classes')} != {list(C.SUPPRESSED_IDS)}")
        if uncertainty:
            after = od.get('after_reduction_transforms') or {}
            stack = after.get('InferenceStack') or {}
            if list(after) != ['InferenceStack', 'TensorCast'] or stack.get('mode') != 'Seg' \
                    or (after.get('TensorCast') or {}).get('dtype') != 'uint8':
                errs.append(f'{name}: after_reduction_transforms {after} differ from InferenceStack(Seg) + uint8')
        elif 'InferenceStack' in json.dumps(od):
            errs.append(f'{name}: InferenceStack present (uncertainty configuration)')
        if od.get('dataset_filename') != 'Output:mha':
            errs.append(f"{name}: dataset_filename {od.get('dataset_filename')!r}")
    tr = ((((ds.get('groups_src') or {}).get('Volume_0') or {}).get('groups_dest') or {}).get('Volume') or {})
    rs = (tr.get('transforms') or {}).get('Resample') or {}
    if list(rs.get('spacing') or []) != list(C.MODEL_SPACING) or rs.get('align') != 'extent':
        errs.append(f'resample differs: {rs.get("spacing")} {rs.get("align")}')
    return errs


def output_errors(out_mha, input_nii):
    """(errors, info): engine output on the input grid (header), uint8 labels, only supported IDs."""
    import numpy as np
    import SimpleITK as sitk
    o, i = sitk.ReadImage(str(out_mha)), sitk.ReadImage(str(input_nii))
    errs = []
    if o.GetSize() != i.GetSize():
        errs.append(f'output size {o.GetSize()} != input {i.GetSize()}')
    for what, x, y in (('origin', o.GetOrigin(), i.GetOrigin()), ('spacing', o.GetSpacing(), i.GetSpacing()),
                       ('direction', o.GetDirection(), i.GetDirection())):
        if not np.allclose(x, y, atol=GEOMETRY_TOL, rtol=0):
            errs.append(f'output {what} differs from the input')
    if o.GetNumberOfComponentsPerPixel() != 1 or o.GetPixelIDTypeAsString() != '8-bit unsigned integer':
        errs.append(f'output pixel type {o.GetPixelIDTypeAsString()} x{o.GetNumberOfComponentsPerPixel()}')
    vals = np.unique(sitk.GetArrayFromImage(o)).tolist()
    errs += C.label_value_errors(vals)
    return errs, {'labels_present': [int(v) for v in vals if v]}


def classify_failure(rc, text):
    """OOM: killed by SIGKILL (kernel OOM killer: -9, or 137 through a shell) or an out-of-memory message."""
    if rc in (-9, 137) or OOM_PATTERNS.search(text or ''):
        return 'OOM'
    return 'FAILED'


def _start(a, rec, work):
    """Fresh work folder, exact distributions, a private input copy. Returns the copy."""
    if work.exists():
        shutil.rmtree(work)
    for d in ('input', 'systemp'):
        (work / d).mkdir(parents=True)
    dists = distributions()
    rec['distributions_sha256'] = C.canonical_sha256(dists)
    rec['engine_distributions'] = {n: dists.get(n) for n in C.INFERENCE_DISTRIBUTIONS}
    errs = distribution_errors(dists)
    # The full snapshot is hashed once per notebook (verify-install); each run is bound to the checkpoints by the
    # SHA-256 list KonfAI records in Weights.json and to the app code by the workspace file hashes.
    if errs:
        raise RuntimeError('installation check failed: ' + '; '.join(errs))
    copy = work / 'input' / Path(a.input).name
    shutil.copyfile(a.input, copy)
    return copy


def _invoke(a, rec, work, cmd):
    """Run the engine command once (no retry). Returns (finished_status_or_None, stdout, t0)."""
    rec['engine_command'] = cmd
    t0 = time.time()
    with open(work / 'stdout.log', 'wb') as so, open(work / 'stderr.log', 'wb') as se:
        proc = subprocess.Popen(cmd, stdout=so, stderr=se, cwd=str(work), env=child_env(a.hf_home, work / 'systemp'),
                                start_new_session=(os.name == 'posix'))
        try:
            rc = proc.wait(timeout=a.timeout or None)
        except subprocess.TimeoutExpired:
            if os.name == 'posix':
                os.killpg(proc.pid, signal.SIGKILL)
            else:
                proc.kill()
            proc.wait()
            rec.update(status='TIMEOUT', error=f'engine exceeded {a.timeout} s and was killed', returncode=None)
            return 'TIMEOUT', '', t0
    rec['returncode'] = rc
    rec['wall_s'] = round(time.time() - t0, 1)
    stdout = (work / 'stdout.log').read_text(encoding='utf-8', errors='replace')
    stderr = (work / 'stderr.log').read_text(encoding='utf-8', errors='replace')
    rec['engine_notices'] = [l.strip() for l in stdout.splitlines() if l.startswith('[KonfAI')][:50]
    if rc != 0:
        rec.update(status=classify_failure(rc, stderr[-20000:] + stdout[-5000:]),
                   error=f'konfai-apps exited with {rc}', stderr_tail=stderr[-3000:])
        return rec['status'], stdout, t0
    return None, stdout, t0


def _record_checks(a, rec, work, out_dir, stdout, weights_expected, config_sha, uncertainty):
    """Checks shared by the primary and the uncertainty call: device, residency, Weights.json order, the official
    call record, Plan.json, the effective configuration (hash and semantics) and the workspace app files."""
    errs = []
    tdir = out_dir / C.TRAIN_NAME
    if '[KonfAI] Running on cuda:0' not in stdout:
        errs.append('no evidence that the engine ran on cuda:0')
    rec['checkpoints_resident'] = C.RESIDENCY_LINE in stdout
    weights = json.loads((tdir / 'Weights.json').read_text(encoding='utf-8'))
    rec['weights_json'] = weights
    if weights != weights_expected:
        errs.append(f'Weights.json {weights} differs from the expected checkpoint order')
    run_rec = json.loads((out_dir / 'konfai-run.json').read_text(encoding='utf-8'))
    rec['konfai_run'] = run_rec
    if (run_rec.get('app') != C.APP_REF or run_rec.get('revision') != C.REVISION or run_rec.get('preset')
            or run_rec.get('set')):
        errs.append(f'konfai-run.json differs from the official call: {run_rec}')
    plan = json.loads((tdir / 'Plan.json').read_text(encoding='utf-8'))
    rec['plan'] = plan
    if plan != C.EXPECTED_PLAN:
        errs.append(f'Plan.json differs from the default plan (altered inference, e.g. OOM re-plan): {plan}')
    pred = tdir / 'Prediction.yml'
    key = 'effective_uncertainty_lf_sha256' if uncertainty else 'effective_prediction_lf_sha256'
    rec['effective_prediction_sha256'] = C.sha256_file(pred)
    rec[key] = C.sha256_lf(pred)
    if rec[key] != config_sha:
        errs.append('effective Prediction.yml differs from the validated '
                    + ('uncertainty configuration' if uncertainty else 'configuration'))
    errs += effective_config_errors(pred, uncertainty=uncertainty)
    ws_pred = work / 'workspace' / 'Prediction.yml'
    if ws_pred.is_file() and C.sha256_lf(ws_pred) != rec[key]:
        errs.append('workspace Prediction.yml differs from the recorded effective configuration')
    want = C.read_manifest(a.manifest)
    app_files = {}
    for p in sorted((work / 'workspace').rglob('*')) if (work / 'workspace').is_dir() else []:
        if p.is_file() and p.name != 'Prediction.yml' and p.suffix != '.safetensors':
            rel = f'{C.APP_NAME}/' + p.relative_to(work / 'workspace').as_posix()
            app_files[rel] = C.sha256_file(p)
            if rel in want and want[rel] != app_files[rel]:
                errs.append(f'workspace {rel} differs from the snapshot')
    rec['workspace_app_files_sha256'] = app_files
    for f in ('app.json', 'model.py', 'fusion.py'):
        if f'{C.APP_NAME}/{f}' not in app_files:
            errs.append(f'workspace has no {f}')
    rec['records'] = {'prediction_yml': pred.read_text(encoding='utf-8'),
                      'log_0_tail': (tdir / 'log_0.txt').read_text(encoding='utf-8', errors='replace')[-4000:]
                      if (tdir / 'log_0.txt').is_file() else None}
    return errs


def _input_and_stray_errors(a, rec, work, copy):
    errs = []
    if C.sha256_file(copy) != rec['input_sha256'] or C.sha256_file(a.input) != rec['input_sha256']:
        errs.append('input changed during the run')
    stray = [p.name for p in work.rglob('*.safetensors')]
    if stray:
        errs.append(f'weight files inside the run folder: {stray}')
    return errs


def cmd_run(a):
    variant = a.variant
    work = Path(a.work)
    rec = {'schema': C.SCHEMA_RUN, 'command': 'run', 'variant': variant, 'utc_start': _now(), 'app_ref': C.APP_REF,
           'revision': C.REVISION, 'launcher_sha256': C.sha256_file(__file__), 'device': 'cuda:0',
           'expected_weights_sha256': C.expected_weights_order(variant), 'timeout_s': a.timeout or None,
           'input_sha256': C.sha256_file(a.input)}
    t0 = time.time()
    try:
        copy = _start(a, rec, work)
        out_dir = work / 'output'
        cmd = [sys.executable, '-m', ENGINE_MODULE, 'infer', C.APP_REF, '-i', str(copy), '-o', str(out_dir),
               *C.variant_args(variant), '--gpu', '0', '--tmp_dir', str(work / 'workspace')]
        done, stdout, t0 = _invoke(a, rec, work, cmd)
        if done:
            return _finish(a, rec, work, t0)
        out_mha = out_dir / C.TRAIN_NAME / 'Output' / 'P000' / 'Output.mha'
        if not out_mha.is_file():
            raise RuntimeError(f'engine output missing: {out_mha}')
        errs = _record_checks(a, rec, work, out_dir, stdout, C.expected_weights_order(variant),
                              C.EFFECTIVE_PREDICTION_LF_SHA256, uncertainty=False)
        oerrs, info = output_errors(out_mha, a.input)
        errs += oerrs
        rec.update(info)
        rec['output_sha256'] = C.sha256_file(out_mha)
        rec['output_bytes'] = out_mha.stat().st_size
        errs += _input_and_stray_errors(a, rec, work, copy)
        if errs:
            rec.update(status='INVALID', error='; '.join(errs))
        else:
            shutil.copyfile(out_mha, a.output)
            if C.sha256_file(a.output) != rec['output_sha256']:
                raise RuntimeError('copied output differs from the engine output')
            rec['status'] = 'OK'
        return _finish(a, rec, work, t0)
    except Exception as exc:  # noqa: BLE001
        rec.update(status=rec.get('status') if rec.get('status') in ('TIMEOUT', 'OOM') else 'FAILED',
                   error=f'{type(exc).__name__}: {exc}', traceback=traceback.format_exc()[-3000:])
        _write(a.provenance, rec)
        return 1


def cmd_run_uncertainty(a):
    """One separate official `konfai-apps infer <app> -uncertainty` call (auxiliary; the primary is never taken from
    it), its records and InferenceStack checked, then the five channels restored to the input grid (impact_seg_restore).
    Writes <out-dir>/fold1..5.mha only when every check passes. InferenceStack.mha and the official vote stay in the
    work folder (temporary; only their hashes and sizes are recorded)."""
    import impact_seg_restore as R
    work, out_dir_final = Path(a.work), Path(a.out_dir)
    weights = C.expected_weights_order('ens5mean')
    rec = {'schema': C.SCHEMA_UNCERTAINTY_RUN, 'command': 'run-uncertainty', 'utc_start': _now(),
           'app_ref': C.APP_REF, 'revision': C.REVISION, 'launcher_sha256': C.sha256_file(__file__),
           'restore_module_sha256': C.sha256_file(R.__file__), 'device': 'cuda:0',
           'expected_weights_sha256': weights, 'timeout_s': a.timeout or None, 'input_sha256': C.sha256_file(a.input)}
    t0 = time.time()
    try:
        if out_dir_final.exists():
            raise RuntimeError(f'output folder {out_dir_final} already exists')
        copy = _start(a, rec, work)
        out_dir = work / 'output'
        cmd = [sys.executable, '-m', ENGINE_MODULE, 'infer', C.APP_REF, '-i', str(copy), '-o', str(out_dir),
               '-uncertainty', '--gpu', '0', '--tmp_dir', str(work / 'workspace')]
        done, stdout, t0 = _invoke(a, rec, work, cmd)
        rec['engine_s'] = rec.get('wall_s')
        if done:
            return _finish(a, rec, work, t0)
        p0 = out_dir / C.TRAIN_NAME / 'Output' / 'P000'
        present = sorted(p.name for p in p0.iterdir()) if p0.is_dir() else []
        if present != sorted([C.STACK_FILE, C.VOTE_FILE]):
            raise RuntimeError(f'engine output folder holds {present}, expected {sorted([C.STACK_FILE, C.VOTE_FILE])}')
        errs = _record_checks(a, rec, work, out_dir, stdout, weights, C.EFFECTIVE_UNCERTAINTY_LF_SHA256,
                              uncertainty=True)
        rec['channel_order'] = [{'channel': k, 'fold': f, 'checkpoint_sha256': C.FOLD_SHA256[f]}
                                for k, f in enumerate(C.FOLDS)]
        stack, vote = p0 / C.STACK_FILE, p0 / C.VOTE_FILE
        rec['stack_sha256'], rec['stack_bytes'] = C.sha256_file(stack), stack.stat().st_size
        rec['vote_sha256'], rec['vote_bytes'] = C.sha256_file(vote), vote.stat().st_size
        verrs, vinfo = output_errors(vote, a.input)
        errs += [f'official vote: {e}' for e in verrs]
        rec['vote_labels_present'] = vinfo['labels_present']
        if errs:
            rec.update(status='INVALID', error='; '.join(errs))
            return _finish(a, rec, work, t0)
        t1 = time.time()
        staged = work / 'restored'
        try:
            rec['restoration'] = R.restore(copy, stack, staged)
        except Exception as exc:  # noqa: BLE001
            rec.update(status='INVALID', error=f'restoration: {type(exc).__name__}: {exc}')
            return _finish(a, rec, work, t0)
        rec['restore_s'] = round(time.time() - t1, 2)
        if C.sha256_file(stack) != rec['stack_sha256']:
            errs.append('InferenceStack changed during restoration')
        for ch in rec['restoration']['channels']:
            oerrs, _ = output_errors(staged / ch['file'], a.input)
            errs += [f"{ch['fold']}: {e}" for e in oerrs]
        errs += _input_and_stray_errors(a, rec, work, copy)
        rec['restored_sha256'] = {ch['fold']: ch['sha256'] for ch in rec['restoration']['channels']}
        rec['restored_bytes'] = sum((staged / ch['file']).stat().st_size for ch in rec['restoration']['channels'])
        rec['temporary_bytes'] = sum(p.stat().st_size for p in work.rglob('*') if p.is_file())
        if errs:
            rec.update(status='INVALID', error='; '.join(errs))
            return _finish(a, rec, work, t0)
        out_dir_final.mkdir(parents=True)
        for ch in rec['restoration']['channels']:
            shutil.copyfile(staged / ch['file'], out_dir_final / ch['file'])
            if C.sha256_file(out_dir_final / ch['file']) != ch['sha256']:
                raise RuntimeError(f"copied {ch['file']} differs from the restored channel")
        rec['status'] = 'OK'
        return _finish(a, rec, work, t0)
    except Exception as exc:  # noqa: BLE001
        rec.update(status=rec.get('status') if rec.get('status') in ('TIMEOUT', 'OOM') else 'FAILED',
                   error=f'{type(exc).__name__}: {exc}', traceback=traceback.format_exc()[-3000:])
        _write(a.provenance, rec)
        return 1


def _finish(a, rec, work, t0):
    rec['utc_end'] = _now()
    rec.setdefault('wall_s', round(time.time() - t0, 1))
    _write(a.provenance, rec)
    return 0 if rec.get('status') == 'OK' else 1


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    sub = ap.add_subparsers(dest='cmd', required=True)
    p = sub.add_parser('verify-install')
    p.add_argument('--hf-home', required=True)
    p.add_argument('--manifest', required=True)
    p.add_argument('--provenance', required=True)
    p = sub.add_parser('cuda-gate')
    p.add_argument('--provenance', required=True)
    p = sub.add_parser('coverage')
    p.add_argument('--input', required=True)
    p.add_argument('--output', required=True, help='native-grid uint8 mask (1 = covered)')
    p.add_argument('--record', required=True)
    for name in ('run', 'run-uncertainty'):
        p = sub.add_parser(name)
        if name == 'run':
            p.add_argument('--variant', required=True, choices=C.VARIANTS)
            p.add_argument('--output', required=True, help='copy of the engine Output.mha, byte for byte')
        else:
            p.add_argument('--out-dir', required=True, help='new folder for the restored fold1..5.mha')
        p.add_argument('--input', required=True)
        p.add_argument('--work', required=True)
        p.add_argument('--hf-home', required=True)
        p.add_argument('--manifest', required=True)
        p.add_argument('--timeout', type=int, default=0, help='seconds; 0 = none')
        p.add_argument('--provenance', required=True)
    a = ap.parse_args(argv)
    return {'verify-install': cmd_verify_install, 'cuda-gate': cmd_cuda_gate, 'coverage': cmd_coverage,
            'run': cmd_run, 'run-uncertainty': cmd_run_uncertainty}[a.cmd](a)


if __name__ == '__main__':
    sys.exit(main())
