"""Synthetic inputs and a fake engine for the IMPACT-Seg tests (SimpleITK + numpy; no model, no network)."""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
MODEL_HOME = HERE.parent
REPO = MODEL_HOME.parents[2]
for p in (MODEL_HOME, MODEL_HOME / 'vendor', REPO / 'workflows' / 'common' / 'Notebooks'):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

import impact_seg_common as C  # noqa: E402

# Validated local research tree (read-only); tests that need its records are skipped when this is unset.
IMS_ROOT = os.environ.get('IMPACT_SEG_IMS_ROOT', '')
C01_RUN = 'results/C01/impactseg_21c630b7_fine3d_{}_run01'
C01_INPUT = 'results/C01/mrseg_input_conversion/run01/C01_TCGA-G3-A7M7_MR_AXT1VIBEFSPRE.nii.gz'
SNAPSHOT = ('models/impactseg/hf_21c630b7/hub/models--HCedric--IMPACTSeg/snapshots/'
            '21c630b7987c70fac1bd5dd4613f5b3bab56a3d8')


def ims(rel):
    return Path(IMS_ROOT) / rel


def synthetic_labels():
    """{str(id): name} with the 126 supported IDs (names need not be the real ones for synthetic tests)."""
    return {str(i): f'structure_{i}' for i in C.SUPPORTED_IDS}


def write_image(path, size=(40, 32, 16), spacing=(1.2, 1.2, 3.0), oblique_deg=5.0, dtype='int16', seed=0,
                constant=None, origin=(-20.0, -15.0, 10.0)):
    """A NIfTI written by ITK (so nibabel and ITK agree), optionally oblique about the second axis."""
    import numpy as np
    import SimpleITK as sitk
    rng = np.random.default_rng(seed)
    shape = size[::-1]
    arr = np.full(shape, constant, dtype=dtype) if constant is not None else \
        rng.normal(100, 20, shape).clip(0, None).astype(dtype)
    img = sitk.GetImageFromArray(arr)
    img.SetSpacing(spacing)
    img.SetOrigin(origin)
    c, s = np.cos(np.radians(oblique_deg)), np.sin(np.radians(oblique_deg))
    img.SetDirection([c, 0, s, 0, 1, 0, -s, 0, c])
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    sitk.WriteImage(img, str(path), True)
    return Path(path)


class Preempted(BaseException):
    """Stands in for the VM disappearing mid-task (not an Exception: nothing in nb2 may swallow it)."""


class FakeEngine:
    """Stands in for impact_seg_nb2.Engine: coverage from the vendored reconstruction, engine outputs as uint8 MHA
    on the input grid with launcher-style records. `inject` = {variant: 'suppressed' | 'unexpected' | 'uncovered'}
    and, for the uncertainty call, {'uncertainty': 'fail' | 'oom' | 'suppressed' | 'uncovered' | 'weights' |
    'channel_order' | 'interrupt' | 'bad_restore_sources'}."""

    def __init__(self, inject=None):
        import impact_seg_nb2 as M
        real = M.Engine(MODEL_HOME, 'python', 'hf')
        self.launcher, self.restore_module, self.manifest = real.launcher, real.restore_module, real.manifest
        self.inject = inject or {}
        self.calls = []

    def coverage(self, nii, out_mha, record):
        import numpy as np
        import SimpleITK as sitk
        import ims_geometry as G
        self.calls.append(('coverage',))
        native = sitk.ReadImage(str(nii))
        cov = G.coverage_masks(native)['native_covered']
        m = sitk.GetImageFromArray(cov.astype(np.uint8))
        m.CopyInformation(native)
        sitk.WriteImage(m, str(out_mha), True)
        rec = {'schema': C.SCHEMA_COVERAGE, 'status': 'OK', 'input_sha256': C.sha256_file(nii),
               'launcher_sha256': C.sha256_file(self.launcher), 'method': 'engine_transform',
               'voxels': int(cov.size), 'covered': int(cov.sum()), 'uncovered': int((~cov).sum()),
               'uncovered_fraction': float((~cov).mean())}
        Path(record).write_text(json.dumps(rec))
        return rec

    def labels(self, variant, nii, how=None):
        import numpy as np
        import SimpleITK as sitk
        import ims_geometry as G
        native = sitk.ReadImage(str(nii))
        cov = G.coverage_masks(native)['native_covered']
        z, y, x = np.indices(cov.shape)
        ids = np.array(C.SUPPORTED_IDS[:6], dtype=np.uint8)
        lab = ids[(x // 7 + y // 9) % len(ids)]
        lab[z < 2] = 0
        k = C.VARIANTS.index(variant)
        if k:                                        # folds disagree with each other on a few slabs
            lab[(x + k) % 11 == 0] = ids[k % len(ids)]
        lab = np.where(cov, lab, 0).astype(np.uint8)
        if how == 'suppressed':
            lab[cov & (z == 5)] = C.SUPPRESSED_IDS[0]
        elif how == 'unexpected':
            lab[cov & (z == 5)] = 200
        elif how == 'uncovered':
            lab[~cov] = ids[0]
        out = sitk.GetImageFromArray(lab)
        out.CopyInformation(native)
        return out

    def run(self, variant, nii, out_mha, work, record):
        import SimpleITK as sitk
        self.calls.append(('run', variant))
        sitk.WriteImage(self.labels(variant, nii, self.inject.get(variant)), str(out_mha), False)
        rec = {'schema': C.SCHEMA_RUN, 'status': 'OK', 'command': 'run', 'variant': variant, 'app_ref': C.APP_REF,
               'revision': C.REVISION, 'input_sha256': C.sha256_file(nii),
               'launcher_sha256': C.sha256_file(self.launcher), 'weights_json': C.expected_weights_order(variant),
               'plan': dict(C.EXPECTED_PLAN), 'effective_prediction_lf_sha256': C.EFFECTIVE_PREDICTION_LF_SHA256,
               'output_sha256': C.sha256_file(out_mha), 'checkpoints_resident': variant == 'ens5mean'}
        Path(record).write_text(json.dumps(rec))
        return rec

    def run_uncertainty(self, nii, out_dir, work, record):
        """Launcher-style run-uncertainty: restored fold1..5.mha (the same labels as the standalone fake folds) and
        a record shaped like the launcher's."""
        import SimpleITK as sitk
        self.calls.append(('run_uncertainty',))
        how = self.inject.get('uncertainty')
        if how == 'interrupt':
            raise Preempted('VM preempted during the uncertainty run')
        if how in ('fail', 'oom'):
            raise RuntimeError(f"{'OOM' if how == 'oom' else 'FAILED'}: impact_seg_launcher.py run-uncertainty rc=1")
        out_dir = Path(out_dir)
        out_dir.mkdir(parents=True)
        channels = []
        for k, f in enumerate(C.FOLDS):
            p = out_dir / f'{f}.mha'
            sitk.WriteImage(self.labels(f, nii, how if (how in ('suppressed', 'uncovered') and k == 2) else None),
                            str(p), False)
            channels.append({'channel': k, 'fold': f, 'checkpoint_sha256': C.FOLD_SHA256[f], 'file': p.name,
                             'sha256': C.sha256_file(p)})
        order = [{'channel': k, 'fold': f, 'checkpoint_sha256': C.FOLD_SHA256[f]} for k, f in enumerate(C.FOLDS)]
        weights = C.expected_weights_order('ens5mean')
        if how == 'weights':
            weights = weights[1:] + weights[:1]
        if how == 'channel_order':
            order[0]['fold'], order[1]['fold'] = order[1]['fold'], order[0]['fold']
        sources = dict(C.KONFAI_RESTORE_SOURCES_SHA256)
        if how == 'bad_restore_sources':
            sources['data/transform/shape.py'] = '0' * 64
        restore_sha = C.sha256_file(self.restore_module)
        rec = {'schema': C.SCHEMA_UNCERTAINTY_RUN, 'status': 'OK', 'command': 'run-uncertainty',
               'app_ref': C.APP_REF, 'revision': C.REVISION, 'input_sha256': C.sha256_file(nii),
               'launcher_sha256': C.sha256_file(self.launcher), 'restore_module_sha256': restore_sha,
               'weights_json': weights, 'channel_order': order, 'plan': dict(C.EXPECTED_PLAN),
               'effective_uncertainty_lf_sha256': C.EFFECTIVE_UNCERTAINTY_LF_SHA256,
               'stack_sha256': 'a' * 64, 'vote_sha256': 'b' * 64,
               'restoration': {'stack_errors': [], 'stack': {'components': 5, 'size_xyz': [8, 8, 8]},
                               'model_grid': {'size_xyz': [8, 8, 8]}, 'restore_module_sha256': restore_sha,
                               'konfai_sources_sha256': sources, 'channels': channels},
               'restored_sha256': {c['fold']: c['sha256'] for c in channels}}
        Path(record).write_text(json.dumps(rec))
        return rec
