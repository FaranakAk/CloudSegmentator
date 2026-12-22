"""Launcher tests in the inference venv (KonfAI 1.9.0, torch, SimpleITK, PyYAML). No model is run: `run` is driven
by tests/fake_engine/fake_konfai_apps.py; coverage uses KonfAI's real transforms on CPU.

    IMPACT_SEG_IMS_ROOT=<validated research tree> <inference venv python> -m unittest discover \
        -s workflows/models/impact_seg/tests -p "test_impact_seg_launcher.py"
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import tempfile
import unittest
from pathlib import Path

from _synthetic import C01_INPUT, C01_RUN, HERE, IMS_ROOT, SNAPSHOT, ims, write_image

import impact_seg_common as C

try:
    import konfai  # noqa: F401
    import impact_seg_launcher as L
except ImportError:  # pragma: no cover
    L = None

NEEDS = unittest.skipUnless(L is not None and IMS_ROOT, 'needs the inference venv and IMPACT_SEG_IMS_ROOT')
# Recorded official -uncertainty run on C01 (local-r2: InferenceStack.mha, Output.mha, records) and the real standalone
# Linux fold outputs of the same input (Boundary-B model folder of the five-fold run).
UNC_REPLAY = os.environ.get('IMPACT_SEG_UNC_REPLAY', '')
FOLDS_REF = os.environ.get('IMPACT_SEG_FOLDS_REF', '')
NEEDS_UNC = unittest.skipUnless(L is not None and IMS_ROOT and UNC_REPLAY, 'needs IMPACT_SEG_UNC_REPLAY')


@NEEDS
class Records(unittest.TestCase):
    def test_c01_effective_configuration(self):
        pred = ims(C01_RUN.format('ens5mean')) / 'output' / C.TRAIN_NAME / 'Prediction.yml'
        self.assertEqual(C.sha256_lf(pred), C.EFFECTIVE_PREDICTION_LF_SHA256)
        self.assertEqual(L.effective_config_errors(pred), [])
        fold = ims(C01_RUN.format('fold3')) / 'output' / C.TRAIN_NAME / 'Prediction.yml'
        self.assertEqual(C.sha256_lf(fold), C.EFFECTIVE_PREDICTION_LF_SHA256)

    def test_uncertainty_configuration_refused(self):
        unc = ims('environment/impactseg-k190-cu126/stage_i2/generated_Prediction_uncertainty_all5_attempt2.yml')
        self.assertNotEqual(C.sha256_lf(unc), C.EFFECTIVE_PREDICTION_LF_SHA256)
        self.assertTrue(L.effective_config_errors(unc))

    @unittest.skipUnless(UNC_REPLAY, 'needs IMPACT_SEG_UNC_REPLAY')
    def test_official_uncertainty_configuration(self):
        pred = Path(UNC_REPLAY) / 'Prediction.yml'
        self.assertEqual(C.sha256_lf(pred), C.EFFECTIVE_UNCERTAINTY_LF_SHA256)
        self.assertEqual(L.effective_config_errors(pred, uncertainty=True), [])
        self.assertTrue(L.effective_config_errors(pred, uncertainty=False))          # never a primary
        prim = ims(C01_RUN.format('ens5mean')) / 'output' / C.TRAIN_NAME / 'Prediction.yml'
        self.assertTrue(L.effective_config_errors(prim, uncertainty=True))

    def test_restoration_sources_pinned(self):
        import impact_seg_restore as R
        self.assertEqual(R.konfai_source_errors(R.konfai_sources()), [])

    def test_c01_plan_weights_and_output(self):
        for v in C.VARIANTS:
            t = ims(C01_RUN.format(v)) / 'output' / C.TRAIN_NAME
            self.assertEqual(json.loads((t / 'Plan.json').read_text()), C.EXPECTED_PLAN, v)
            self.assertEqual(json.loads((t / 'Weights.json').read_text()), C.expected_weights_order(v), v)
        out = ims(C01_RUN.format('ens5mean')) / 'output' / C.TRAIN_NAME / 'Output' / 'P000' / 'Output.mha'
        errs, info = L.output_errors(out, ims(C01_INPUT))
        self.assertEqual(errs, [])
        self.assertTrue(set(info['labels_present']) <= set(C.SUPPORTED_IDS))

    def test_verify_install_real_snapshot(self):
        with tempfile.TemporaryDirectory() as tmp:
            rec_path = Path(tmp) / 'install.json'
            hf = ims(SNAPSHOT).parents[3]          # .../hf_21c630b7 (HF_HOME)
            rc = L.main(['verify-install', '--hf-home', str(hf), '--manifest',
                         str(HERE.parent / 'weights' / 'snapshot_sha256.txt'), '--provenance', str(rec_path)])
            rec = json.loads(rec_path.read_text())
            self.assertEqual((rc, rec['status'], rec['label_count']), (0, 'OK', 126), rec.get('errors'))


@NEEDS
class Coverage(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix='impact_seg_cov_'))

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def cov(self, nii):
        rc = L.main(['coverage', '--input', str(nii), '--output', str(self.tmp / 'c.mha'),
                     '--record', str(self.tmp / 'c.json')])
        return rc, json.loads((self.tmp / 'c.json').read_text())

    def test_c01(self):
        rc, r = self.cov(ims(C01_INPUT))
        self.assertEqual((rc, r['status'], r['uncovered']), (0, 'OK', 0), r.get('error'))
        self.assertEqual(r['model_grid']['size_xyz'], [253, 205, 96])
        self.assertEqual(r['reconstruction']['disagreement_voxels'], 0)

    def test_network_input_engine_exact(self):
        """Refused only where the engine's own reader, Canonical and Standardize give non-finite values."""
        import numpy as np
        import SimpleITK as sitk
        cases = {'const_orth': (write_image(self.tmp / 'co.nii.gz', constant=7, oblique_deg=0.0), False),
                 'const_oblique': (write_image(self.tmp / 'cb.nii.gz', constant=7, oblique_deg=6.0), True)}
        img = sitk.ReadImage(str(write_image(self.tmp / 'f.nii.gz', dtype='float32')))
        a = sitk.GetArrayFromImage(img)
        a[0, 0, 0], a[1, 1, 1] = np.nan, np.inf
        nan = sitk.GetImageFromArray(a)
        nan.CopyInformation(img)
        sitk.WriteImage(nan, str(self.tmp / 'nan.nii.gz'))
        cases['stored_nan_inf'] = (self.tmp / 'nan.nii.gz', True)
        # int16 (values ~100) with scl_slope 3e37 (patched into the uncompressed header, offset 112): ITK's scaled float32
        # values overflow to infinity after the reader.
        import struct
        i16 = write_image(self.tmp / 'i16.nii', dtype='int16', oblique_deg=0.0)
        raw = bytearray(i16.read_bytes())
        raw[112:120] = struct.pack('<ff', 3.0e37, 0.0)
        (self.tmp / 'big.nii').write_bytes(bytes(raw))
        cases['float32_overflow'] = (self.tmp / 'big.nii', False)
        for name, (nii, ok) in cases.items():
            rc, r = self.cov(nii)
            self.assertEqual((rc == 0, r['status'] == 'OK'), (ok, ok), (name, r.get('error')))
            self.assertEqual(r['network_input']['valid'], ok, name)
        self.assertEqual(L.network_input_check(self.tmp / 'nan.nii.gz')['non_finite_after_reader'], 0)
        self.assertGreater(L.network_input_check(self.tmp / 'big.nii')['non_finite_after_reader'], 0)

    def test_oblique_synthetic(self):
        import numpy as np
        import SimpleITK as sitk
        nii = write_image(self.tmp / 'o.nii.gz', size=(60, 50, 24), oblique_deg=8.0)
        rc, r = self.cov(nii)
        self.assertEqual((rc, r['status']), (0, 'OK'), r.get('error'))
        self.assertFalse(r['canonical_is_signed_permutation'])
        self.assertGreater(r['uncovered'], 0)
        self.assertLessEqual(r['reconstruction']['disagreement_voxels'], max(5, r['voxels'] // 10000))
        m = sitk.ReadImage(str(self.tmp / 'c.mha'))
        self.assertEqual(int((sitk.GetArrayFromImage(m) == 0).sum()), r['uncovered'])
        self.assertTrue(np.allclose(m.GetDirection(), sitk.ReadImage(str(nii)).GetDirection()))


@NEEDS
class Run(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix='impact_seg_run_'))
        self.nii = write_image(self.tmp / 'in.nii.gz')
        self._env, self._mod = L.child_env, L.ENGINE_MODULE
        L.ENGINE_MODULE = 'fake_konfai_apps'

    def tearDown(self):
        L.child_env, L.ENGINE_MODULE = self._env, self._mod
        shutil.rmtree(self.tmp, ignore_errors=True)

    def run_engine(self, variant='ens5mean', mode='ok', timeout=0):
        self.fake_env(mode)
        prov = self.tmp / f'{variant}_{mode}.json'
        rc = L.main(['run', '--variant', variant, '--input', str(self.nii), '--output', str(self.tmp / 'out.mha'),
                     '--work', str(self.tmp / 'work'), '--hf-home', str(self.tmp / 'hf'),
                     '--manifest', str(HERE.parent / 'weights' / 'snapshot_sha256.txt'),
                     '--timeout', str(timeout), '--provenance', str(prov)])
        return rc, json.loads(prov.read_text())

    def fake_env(self, mode):
        real = self._env

        def env(hf, tmp):
            e = real(hf, tmp)
            e.update(PYTHONPATH=os.pathsep.join([str(HERE / 'fake_engine'), str(HERE.parent)]), FAKE_ENGINE_MODE=mode,
                     FAKE_ENGINE_RECORDS=IMS_ROOT, FAKE_ENGINE_UNC_YML=str(Path(UNC_REPLAY) / 'Prediction.yml'),
                     FAKE_ENGINE_REPLAY=UNC_REPLAY)
            return e
        L.child_env = env

    def run_unc(self, mode='ok', nii=None, timeout=0):
        self.fake_env(mode)
        out = self.tmp / f'restored_{mode}'
        shutil.rmtree(out, ignore_errors=True)
        prov = self.tmp / f'unc_{mode}.json'
        rc = L.main(['run-uncertainty', '--input', str(nii or self.nii), '--out-dir', str(out),
                     '--work', str(self.tmp / 'work'), '--hf-home', str(self.tmp / 'hf'),
                     '--manifest', str(HERE.parent / 'weights' / 'snapshot_sha256.txt'),
                     '--timeout', str(timeout), '--provenance', str(prov)])
        return rc, json.loads(prov.read_text()), out

    def test_ok_ens5mean_and_fold(self):
        rc, r = self.run_engine()
        self.assertEqual((rc, r['status']), (0, 'OK'), r.get('error'))
        self.assertTrue(r['checkpoints_resident'])
        self.assertEqual(r['output_sha256'], C.sha256_file(self.tmp / 'out.mha'))
        self.assertEqual(r['engine_command'][2:4], ['fake_konfai_apps', 'infer'])
        self.assertNotIn('--ensemble_models', r['engine_command'])
        self.assertIn('Predictor:', r['records']['prediction_yml'])
        rc, r = self.run_engine('fold2')
        self.assertEqual((rc, r['status'], r['checkpoints_resident']), (0, 'OK', False), r.get('error'))
        self.assertIn('fold2.safetensors', r['engine_command'])

    def test_failures_are_explicit(self):
        for mode, status, text in (('oom', 'OOM', 'exited'), ('replan', 'INVALID', 'Plan.json'),
                                   ('suppressed', 'INVALID', 'suppressed'), ('cpu', 'INVALID', 'cuda:0'),
                                   ('config', 'INVALID', 'reduction')):
            shutil.rmtree(self.tmp / 'work', ignore_errors=True)
            (self.tmp / 'out.mha').unlink(missing_ok=True)
            rc, r = self.run_engine(mode=mode)
            self.assertEqual((rc, r['status']), (1, status), mode)
            self.assertIn(text, r['error'], mode)
            self.assertFalse((self.tmp / 'out.mha').exists(), mode)     # nothing is handed on

    def test_timeout(self):
        rc, r = self.run_engine(mode='sleep', timeout=3)
        self.assertEqual((rc, r['status']), (1, 'TIMEOUT'))


@NEEDS_UNC
class RunUncertainty(Run):
    test_ok_ens5mean_and_fold = test_failures_are_explicit = None      # Run's own tests run once, in Run
    def test_ok_synthetic(self):
        import numpy as np
        import SimpleITK as sitk
        rc, r, out = self.run_unc()
        self.assertEqual((rc, r['status']), (0, 'OK'), f"{r.get('error')} {r.get('stderr_tail')}")
        self.assertIn('-uncertainty', r['engine_command'])
        self.assertNotIn('--ensemble_models', r['engine_command'])
        self.assertEqual(r['effective_uncertainty_lf_sha256'], C.EFFECTIVE_UNCERTAINTY_LF_SHA256)
        self.assertEqual(r['weights_json'], C.expected_weights_order('ens5mean'))
        self.assertEqual([c['fold'] for c in r['channel_order']], list(C.FOLDS))
        self.assertEqual(r['restoration']['stack']['size_xyz'], r['restoration']['model_grid']['size_xyz'])
        self.assertEqual(sorted(p.name for p in out.iterdir()), [f'{f}.mha' for f in C.FOLDS])
        ref = sitk.ReadImage(str(self.nii))
        for f in C.FOLDS:
            img = sitk.ReadImage(str(out / f'{f}.mha'))
            self.assertEqual((img.GetSize(), img.GetPixelIDTypeAsString()), (ref.GetSize(), '8-bit unsigned integer'))
            self.assertEqual(C.sha256_file(out / f'{f}.mha'), r['restored_sha256'][f])
        # Oblique input: restored channels are background outside the model grid (KonfAI coverage).
        cov, _ = L.engine_coverage(self.nii)
        for f in C.FOLDS:
            a = sitk.GetArrayFromImage(sitk.ReadImage(str(out / f'{f}.mha')))
            self.assertEqual(int((a[~cov] != 0).sum()), 0, f)

    def test_invalid_stack_and_records_refused(self):
        for mode, text in (('stack_channels4', 'channels'), ('stack_uint16', 'voxel type'),
                           ('stack_shape', 'stack size'), ('stack_origin', 'origin'),
                           ('stack_suppressed', 'suppressed'), ('weights_order', 'Weights.json'),
                           ('unc_config', 'InferenceStack'), ('missing_stack', 'holds'),
                           ('suppressed', 'suppressed'), ('cpu', 'cuda:0'), ('replan', 'Plan.json'),
                           ('oom', 'exited')):
            rc, r, out = self.run_unc(mode)
            self.assertEqual(rc, 1, mode)
            self.assertNotEqual(r['status'], 'OK', mode)
            self.assertIn(text, r.get('error') or '', mode)
            self.assertFalse(out.exists(), mode)                       # nothing handed on

    def test_timeout(self):
        rc, r, out = self.run_unc('sleep', timeout=3)
        self.assertEqual((rc, r['status'], out.exists()), (1, 'TIMEOUT', False))

    @unittest.skipUnless(FOLDS_REF, 'needs IMPACT_SEG_FOLDS_REF')
    def test_replay_c01_equals_real_standalone_folds(self):
        """The recorded official C01 stack through the launcher: the five restored channels equal the five real
        standalone Linux fold outputs voxel for voxel (channel k = fold k+1)."""
        import numpy as np
        import SimpleITK as sitk
        nii = ims(C01_INPUT)
        rc, r, out = self.run_unc('replay', nii=nii)
        self.assertEqual((rc, r['status']), (0, 'OK'), r.get('error'))
        ar = lambda p: sitk.GetArrayFromImage(sitk.ReadImage(str(p)))  # noqa: E731
        ref = Path(FOLDS_REF)
        for k, f in enumerate(C.FOLDS):
            cand = [ref / 'uncertainty' / f'{f}.nii.gz', ref / 'uncertainty' / 'folds' / f'fold_{k}.nii.gz']
            std = next(p for p in cand if p.is_file())
            self.assertTrue(np.array_equal(ar(out / f'{f}.mha'), ar(std)), f)
        self.assertEqual(r['restoration']['model_grid']['size_xyz'], [253, 205, 96])


if __name__ == '__main__':
    unittest.main()
