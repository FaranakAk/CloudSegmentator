"""nb2-side tests (system-Python stack: nibabel, numpy, SimpleITK, scipy for the derivation). No model, no network.

    python -m unittest discover -s workflows/models/impact_seg/tests -p "test_impact_seg_nb2.py"
Set IMPACT_SEG_IMS_ROOT to the validated research tree to also check the real app terminology.
"""
from __future__ import annotations

import ast
import csv
import importlib.util
import os
import json
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

from _synthetic import IMS_ROOT, MODEL_HOME, SNAPSHOT, FakeEngine, Preempted, ims, synthetic_labels, write_image

import impact_seg_common as C
import impact_seg_nb2 as M


HAS_SCIPY = importlib.util.find_spec('scipy') is not None and importlib.util.find_spec('nibabel') is not None
HAS_LZ4 = shutil.which('lz4') is not None and os.name == 'posix'
needs_scipy = unittest.skipUnless(HAS_SCIPY, 'needs scipy (derivation) and nibabel (nb2 fixtures) together')


def strict_json(path):
    """Parse a record, failing on the non-standard NaN / Infinity literals."""
    def bad(token):
        raise ValueError(f'{path}: non-standard JSON constant {token}')
    return json.loads(Path(path).read_text(encoding='utf-8'), parse_constant=bad)


def nb3_seg_files(model_dir):
    """nb3's selection of files to convert for an MRI model directory (outputConversionNotebook, cell 'per model')."""
    if not (model_dir / 'segmentations').is_dir():
        return []
    return sorted((model_dir / 'segmentations').glob('*.nii.gz'))


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix='impact_seg_test_'))
        self.uid = '1.2.3.4.5'
        self.series = self.tmp / 'nifti' / self.uid
        self.nii = write_image(self.series / f'{self.uid}.nii.gz')
        self.labels = synthetic_labels()

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def produce(self, mode='none', inject=None, uid=None, restored=False, ckpt=None):
        uid = uid or self.uid
        eng = FakeEngine(inject)
        ident = M.expected_identity(eng, None)
        aux = M.auxiliary_identity(ident, mode)
        nii, errs, intensity = M.input_errors(self.tmp / 'nifti' / uid, uid)
        self.assertEqual(errs, [])
        model_dir = self.tmp / 'seg' / uid / C.MODEL_ID
        work = self.tmp / 'work' / uid
        shutil.rmtree(work, ignore_errors=True)
        work.mkdir(parents=True)
        save = (lambda: ckpt.save_seg(uid)) if ckpt else None
        res = M.process_series(eng, uid, nii, model_dir, work, self.labels, ident, aux, intensity,
                               restored=restored, save_checkpoint=save)
        return eng, ident, model_dir, res

    def _series(self, uid):
        write_image(self.tmp / 'nifti' / uid / f'{uid}.nii.gz')
        return uid


class LabelsAndInputs(Base):
    def test_supported_ids(self):
        self.assertEqual(len(C.SUPPORTED_IDS), 126)
        self.assertEqual(sorted(set(range(1, 132)) - set(C.SUPPORTED_IDS)), [115, 116, 127, 128, 129])
        self.assertEqual(C.label_value_errors([0, 1, 131]), [])
        self.assertIn('suppressed', C.label_value_errors([0, 116])[0])
        self.assertIn('outside', C.label_value_errors([0, 132])[0])

    @unittest.skipUnless(IMS_ROOT, 'IMPACT_SEG_IMS_ROOT not set')
    def test_real_app_terminology(self):
        labels = C.label_map_from_app(ims(SNAPSHOT) / 'fine-3d' / 'app.json')
        self.assertEqual(tuple(int(k) for k in labels), C.SUPPORTED_IDS)
        self.assertEqual(labels['1'], 'spleen')
        self.assertNotIn('115', labels)

    def test_app_terminology_with_suppressed_id_refused(self):
        app = {'terminology': {str(i): {'name': f'n{i}'} for i in list(C.SUPPORTED_IDS) + [115]}}
        p = self.tmp / 'app.json'
        p.write_text(json.dumps(app))
        with self.assertRaises(RuntimeError):
            C.label_map_from_app(p)

    def test_constant_image_recorded_not_refused_by_nb2(self):
        # An oblique constant image is a finite network input (Canonical's fill zeros give it variance), so nb2 only
        # records it; the launcher's engine-exact check refuses what the engine would standardize to non-finite.
        d = self.tmp / 'nifti' / 'c'
        write_image(d / 'c.nii.gz', constant=7)
        _, errs, rec = M.input_errors(d, 'c')
        self.assertEqual(errs, [])
        self.assertTrue(rec['constant'])

    def test_on_disk_scaling_not_consumed_header(self):
        import nibabel as nib
        import numpy as np
        src = nib.load(str(self.nii))
        for name, (slope, inter, want) in {'s25': (2.5, 7.0, (2.5, 7.0)), 'snan': (np.nan, 3.0, ('NaN', 3.0)),
                                           's0': (0.0, 0.0, (0.0, 0.0))}.items():
            d = self.tmp / 'nifti' / name
            d.mkdir(parents=True)
            img = nib.Nifti1Image(np.asanyarray(src.dataobj.get_unscaled()), src.affine, src.header.copy())
            img.header['scl_slope'], img.header['scl_inter'] = slope, inter
            nib.save(img, str(d / f'{name}.nii.gz'))
            self.assertTrue(np.isnan(nib.load(str(d / f'{name}.nii.gz')).header['scl_slope']))   # consumed on load
            _, errs, rec = M.input_errors(d, name)
            self.assertEqual(errs, [], name)
            self.assertEqual((rec['on_disk_scl_slope'], rec['on_disk_scl_inter']), want, name)
            json.loads(C.dumps(rec), parse_constant=lambda t: self.fail(t))
        self.assertEqual(C.dumps({'a': float('nan'), 'b': [float('-inf')]}), '{"a": "NaN", "b": ["-Infinity"]}')

    def test_encodings_recorded_not_refused(self):
        import nibabel as nib
        import numpy as np
        cases = {'scaled': (2.5, 100.0, 'float32', 'linear'), 'zero_slope': (0.0, 5.0, 'float32', 'linear'),
                 'negative': (-1.0, 0.0, 'float32', 'linear'), 'plain': (1.0, 0.0, 'int16', 'linear')}
        for name, (slope, inter, read, interp) in cases.items():
            d = self.tmp / 'nifti' / name
            src = nib.load(str(self.nii))
            img = nib.Nifti1Image(np.asanyarray(src.dataobj.get_unscaled()), src.affine, src.header.copy())
            img.header['scl_slope'], img.header['scl_inter'] = slope, inter
            d.mkdir(parents=True)
            nib.save(img, str(d / f'{name}.nii.gz'))
            _, errs, rec = M.input_errors(d, name)
            self.assertEqual(errs, [], name)
            self.assertEqual((rec['engine_read_type'], rec['engine_interpolation']), (read, interp), name)
        d = self.tmp / 'nifti' / 'u8'
        write_image(d / 'u8.nii.gz', dtype='uint8')
        _, errs, rec = M.input_errors(d, 'u8')
        self.assertEqual((errs, rec['engine_interpolation']), ([], 'nearest'))
        d = self.tmp / 'nifti' / 'nan'
        write_image(d / 'nan.nii.gz', dtype='float32')
        img = nib.load(str(d / 'nan.nii.gz'))
        a = np.asanyarray(img.dataobj).astype(np.float32)
        a[0, 0, 0] = np.nan
        nib.save(nib.Nifti1Image(a, img.affine, img.header), str(d / 'nan.nii.gz'))
        _, errs, rec = M.input_errors(d, 'nan')
        self.assertEqual((errs, rec['stored_non_finite_voxels'], rec['engine_non_finite_voxels']), ([], 1, 0))
        json.loads(C.dumps(rec), parse_constant=lambda t: self.fail(t))


class PrimaryOutput(Base):
    def test_records_are_strict_json(self):
        _, _, mdir, _ = self.produce('stack')
        for p in mdir.rglob('*.json'):
            strict_json(p)

    def test_reference_integrity_at_archive_boundary(self):
        eng, ident, mdir, _ = self.produce()
        ref = mdir.parent / 'reference.nii.gz'
        shutil.copy(str(self.nii), str(ref))
        aux = M.auxiliary_identity(ident, 'none')
        self.assertEqual(M.prune_invalid_outputs(self.tmp / 'seg', self.tmp / 'nifti', self.labels, ident, aux),
                         ({}, {}))
        write_image(ref, seed=3)                          # a different image under the reference name
        removed, _ = M.prune_invalid_outputs(self.tmp / 'seg', self.tmp / 'nifti', self.labels, ident, aux)
        self.assertIn('reference.nii.gz', removed[self.uid][0])
        self.assertFalse(mdir.parent.exists())

    def _home(self):
        home = self.tmp / 'home'
        for rel in C.INFERENCE_CODE + C.ANALYSIS_CODE + ('vendor/ims_analysis.py', 'vendor/ims_geometry.py',
                                                           'weights/snapshot_sha256.txt', 'lock/inference.pins.txt',
                                                           'lock/analysis.pins.txt', 'Dockerfile'):
            (home / rel).parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(MODEL_HOME / rel, home / rel)
        h = lambda r: C.sha256_file(home / r)  # noqa: E731
        build = {'schema': C.SCHEMA_IMAGE_BUILD, 'base_image': 'b', 'base_digest': 'sha256:' + '1' * 64,
                 'git_hash': '2' * 40, 'source': {'state': 'uncommitted', 'tree_sha256': '3' * 64},
                 'dockerfile_sha256': h('Dockerfile'),
                 'code_sha256': {f: h(f) for f in C.INFERENCE_CODE},
                 'vendor_sha256': {'ims_geometry.py': h('vendor/ims_geometry.py')},
                 'locks_sha256': {'inference.pins.txt': h('lock/inference.pins.txt')},
                 'snapshot_manifest_sha256': h('weights/snapshot_sha256.txt'),
                 'analysis': {'code_sha256': {f: h(f) for f in C.ANALYSIS_CODE},
                              'vendor_sha256': {'ims_analysis.py': h('vendor/ims_analysis.py')},
                              'locks_sha256': {'analysis.pins.txt': h('lock/analysis.pins.txt')}}}
        return home, build

    def test_image_build_identity(self):
        home, build = self._home()
        self.assertEqual(M.image_build_errors(home, build), [])
        self.assertTrue(M.image_build_errors(home, None))
        for rel in ('impact_seg_launcher.py', 'impact_seg_restore.py', 'impact_seg_analysis.py', 'Dockerfile',
                    'vendor/ims_analysis.py'):
            h2, b2 = self._home()
            with open(h2 / rel, 'a') as f:
                f.write('# changed\n')
            self.assertTrue(any(rel in e for e in M.image_build_errors(h2, b2)), rel)
            shutil.rmtree(h2)

    def test_inference_identity_excludes_analysis_only(self):
        """An analysis-only change (downstream code, its vendored module or lock) or a source-provenance change leaves
        the inference identity unchanged; any inference-relevant change alters it."""
        _, build = self._home()
        base = C.inference_build_sha256(build)
        for change in (lambda b: b['analysis']['code_sha256'].update({'impact_seg_derive.py': '9' * 64}),
                       lambda b: b['analysis']['vendor_sha256'].update({'ims_analysis.py': '9' * 64}),
                       lambda b: b['analysis']['locks_sha256'].update({'analysis.linux.lock.txt': '9' * 64}),
                       lambda b: b['source'].update({'tree_sha256': '9' * 64}), lambda b: b.update(git_hash='9' * 40)):
            b = json.loads(json.dumps(build))
            change(b)
            self.assertEqual(C.inference_build_sha256(b), base)
        for change in (lambda b: b['code_sha256'].update({'impact_seg_launcher.py': '9' * 64}),
                       lambda b: b['code_sha256'].update({'impact_seg_restore.py': '9' * 64}),
                       lambda b: b['vendor_sha256'].update({'ims_geometry.py': '9' * 64}),
                       lambda b: b['locks_sha256'].update({'inference.pins.txt': '9' * 64}),
                       lambda b: b.update(dockerfile_sha256='9' * 64), lambda b: b.update(base_digest='x'),
                       lambda b: b.update(snapshot_manifest_sha256='9' * 64)):
            b = json.loads(json.dumps(build))
            change(b)
            self.assertNotEqual(C.inference_build_sha256(b), base)

    @unittest.skipUnless(HAS_LZ4, 'needs lz4 and bash (Linux image)')
    def test_archive_failures_propagate(self):
        _, _, mdir, _ = self.produce()
        arc = self.tmp / 'b.tar.lz4'
        n = M.pack_archive(self.tmp / 'seg', arc)
        self.assertGreater(n, 5)
        dest = self.tmp / 'unpacked'
        dest.mkdir()
        self.assertEqual(len(M.unpack_archive(arc, dest)), n)
        arc.write_bytes(arc.read_bytes()[: arc.stat().st_size // 2])      # truncated archive
        with self.assertRaises(RuntimeError):
            M.unpack_archive(arc, self.tmp / 'unpacked2')
        with self.assertRaises(RuntimeError):
            M.unpack_archive(self.tmp / 'missing.tar.lz4', dest)

    def test_layout_native_bytes_and_validation(self):
        eng, ident, mdir, res = self.produce()
        self.assertEqual(sorted(p.name for p in mdir.iterdir()), sorted(M.PRIMARY_FILES | {M.STATUS_FILE}))
        native = mdir / 'native' / f'{self.uid}.mha'
        run = json.loads((mdir / 'engine_run.json').read_text())
        self.assertEqual(C.sha256_file(native), run['output_sha256'])
        self.assertTrue(native.read_bytes().startswith(b'ObjectType = Image'))
        seg = mdir / 'segmentations' / f'{self.uid}.nii.gz'
        self.assertEqual(M.voxel_identity_errors(native, seg), [])
        self.assertEqual(M.validate_primary(mdir, self.uid, self.nii, self.labels, ident), [])
        rec = json.loads((mdir / 'output_record.json').read_text())
        self.assertGreater(rec['coverage']['uncovered'], 0)     # oblique input: corners outside the model grid
        self.assertEqual(nb3_seg_files(mdir), [seg])
        self.assertEqual([c for c in eng.calls if c[0] != 'coverage'], [('run', 'ens5mean')])
        self.assertNotIn('uncertainty_mode', rec['identity'])     # the primary identity is mode-independent

    def test_suppressed_and_unexpected_labels_rejected(self):
        for how in ('suppressed', 'unexpected'):
            with self.assertRaises(RuntimeError, msg=how):
                self.produce(inject={'ens5mean': how}, uid=self._series(how))

    def test_label_outside_model_grid_rejected(self):
        with self.assertRaisesRegex(RuntimeError, 'outside the model grid'):
            self.produce(inject={'ens5mean': 'uncovered'})

    def test_tampering_detected(self):
        _, ident, mdir, _ = self.produce()
        native = mdir / 'native' / f'{self.uid}.mha'
        data = bytearray(native.read_bytes())
        data[-1] ^= 1
        native.write_bytes(bytes(data))
        self.assertTrue(M.validate_primary(mdir, self.uid, self.nii, self.labels, ident))

    def test_extra_entries_rejected(self):
        _, ident, mdir, _ = self.produce()
        (mdir / 'stray.json').write_text('{}')
        self.assertTrue(M.validate_primary(mdir, self.uid, self.nii, self.labels, ident))
        (mdir / 'stray.json').unlink()
        (mdir / 'segmentations' / 'other.nii.gz').write_bytes(b'')
        self.assertTrue(M.validate_primary(mdir, self.uid, self.nii, self.labels, ident))

    def test_changed_input_rejected(self):
        _, ident, mdir, _ = self.produce()
        write_image(self.nii, seed=1)
        errs = M.validate_primary(mdir, self.uid, self.nii, self.labels, ident)
        self.assertTrue(any('different input' in e for e in errs), errs)

    def test_checkpoint_tar_roundtrip(self):
        """segmentator_checkpoint tars <uid>/<model>/ whole: the MHA and every subfolder survive unchanged."""
        _, ident, mdir, _ = self.produce('stack')
        tar = self.tmp / 'ckpt.tar'
        subprocess.run(['tar', '-cf', str(tar), '-C', str(self.tmp / 'seg'), f'{self.uid}/{C.MODEL_ID}'], check=True)
        dest = self.tmp / 'restored'
        dest.mkdir()
        subprocess.run(['tar', '-xf', str(tar), '-C', str(dest)], check=True)
        rdir = dest / self.uid / C.MODEL_ID
        self.assertEqual(M.validate_primary(rdir, self.uid, self.nii, self.labels, ident), [])
        self.assertEqual(M.validate_auxiliary(rdir, self.uid, self.nii, self.labels,
                                              M.auxiliary_identity(ident, 'stack')), ('complete', []))
        for p in mdir.rglob('*'):
            if p.is_file():
                self.assertEqual(C.sha256_file(p), C.sha256_file(rdir / p.relative_to(mdir)))
        # Another inference identity (image content, launcher) -> the primary is rejected.
        for k in ('inference_build_sha256', 'launcher_sha256', 'segmentator_mri_sha256'):
            self.assertTrue(M.validate_primary(rdir, self.uid, self.nii, self.labels, dict(ident, **{k: '0' * 64})), k)

    def test_prune(self):
        _, ident, mdir, _ = self.produce()
        aux = M.auxiliary_identity(ident, 'none')
        shutil.copy(str(self.nii), str(mdir.parent / 'reference.nii.gz'))
        (mdir.parent / 'impact_seg_folds').mkdir()        # a sibling model-level folder would reach nb3
        removed, _ = M.prune_invalid_outputs(self.tmp / 'seg', self.tmp / 'nifti', self.labels, ident, aux)
        self.assertIn(self.uid, removed)
        self.assertFalse((mdir.parent / 'impact_seg_folds').exists())
        self.assertTrue(mdir.is_dir())
        (mdir / 'output_record.json').write_text('{}')
        M.prune_invalid_outputs(self.tmp / 'seg', self.tmp / 'nifti', self.labels, ident, aux)
        self.assertFalse(mdir.parent.exists())


class Uncertainty(Base):
    """Auxiliary uncertainty: states, isolation from the primary, recovery without repeating the primary."""

    def aux_ok(self, mdir, ident, mode):
        return M.validate_auxiliary(mdir, self.uid, self.nii, self.labels, M.auxiliary_identity(ident, mode))

    def runs(self, eng):
        return [c for c in eng.calls if c[0] in ('run', 'run_uncertainty')]

    def test_disabled_state(self):
        eng, ident, mdir, res = self.produce()
        st = M.read_status(mdir)
        self.assertEqual((st['state'], st['mode']), ('disabled', 'none'))
        self.assertFalse((mdir / 'uncertainty').exists())
        self.assertEqual(self.aux_ok(mdir, ident, 'none'), ('disabled', []))
        self.assertEqual(self.runs(eng), [('run', 'ens5mean')])

    def test_stack_mode_complete(self):
        eng, ident, mdir, res = self.produce('stack')
        self.assertEqual(self.runs(eng), [('run', 'ens5mean'), ('run_uncertainty',)])
        st = M.read_status(mdir)
        self.assertEqual((st['state'], st['method']), ('complete', 'official_uncertainty_stack'))
        self.assertEqual(sorted(p.relative_to(mdir / 'uncertainty').as_posix() for p in (mdir / 'uncertainty').rglob('*')
                                if p.is_file()), sorted(M.UNCERTAINTY_FILES))
        self.assertEqual(st['fold_mapping'], C.fold_mapping())
        self.assertEqual([m['file'] for m in st['fold_masks']], [f'uncertainty/folds/fold_{k}.nii.gz' for k in range(5)])
        self.assertEqual(self.aux_ok(mdir, ident, 'stack'), ('complete', []))
        self.assertEqual([m['fold'] for m in st['fold_masks']], list(C.FOLDS))
        self.assertEqual([m['checkpoint_sha256'] for m in st['fold_masks']], [C.FOLD_SHA256[f] for f in C.FOLDS])
        run = json.loads((mdir / 'uncertainty' / 'uncertainty_run.json').read_text())
        for k in ('stack_sha256', 'vote_sha256', 'restore_module_sha256', 'effective_uncertainty_lf_sha256',
                  'channel_order', 'weights_json', 'input_sha256', 'restored_sha256'):
            self.assertIn(k, run['engine'], k)
        # Only the primary reaches nb3; no stack, vote, probability or derived map is kept.
        self.assertEqual(nb3_seg_files(mdir), [mdir / 'segmentations' / f'{self.uid}.nii.gz'])
        names = [p.name for p in mdir.rglob('*')]
        self.assertFalse([n for n in names if any(x in n for x in ('Stack', 'vote', 'prob', 'entropy',
                                                                     'max_vote', 'pairwise', 'per_structure'))])
        self.assertEqual(M.validate_primary(mdir, self.uid, self.nii, self.labels, ident), [])

    def test_folds_reference_mode_complete(self):
        eng, ident, mdir, res = self.produce('folds')
        self.assertEqual(self.runs(eng), [('run', v) for v in C.VARIANTS])
        self.assertEqual(self.aux_ok(mdir, ident, 'folds'), ('complete', []))
        self.assertEqual(M.read_status(mdir)['method'], 'standalone_folds')

    def test_stack_and_folds_give_the_same_fold_masks(self):
        """The fake engine serves identical labels to both paths, so the standardized masks are byte-identical:
        the two auxiliary paths share every step after the engine."""
        _, _, mdir_s, _ = self.produce('stack', uid=self._series('s'))
        _, _, mdir_f, _ = self.produce('folds', uid=self._series('f'))
        a, b = M.read_status(mdir_s), M.read_status(mdir_f)
        self.assertEqual([_vox(mdir_s / m['file']) for m in a['fold_masks']],
                         [_vox(mdir_f / m['file']) for m in b['fold_masks']])

    def test_auxiliary_failure_keeps_primary(self):
        for how in ('fail', 'oom', 'suppressed', 'uncovered', 'weights', 'channel_order', 'bad_restore_sources'):
            uid = self._series(f'x_{how}')
            eng, ident, mdir, res = self.produce('stack', inject={'uncertainty': how}, uid=uid)
            st = M.read_status(mdir)
            self.assertEqual(st['state'], 'failed', how)
            self.assertTrue(st['failure']['error'], how)
            self.assertFalse((mdir / 'uncertainty').exists(), how)
            nii = self.tmp / 'nifti' / uid / f'{uid}.nii.gz'
            self.assertEqual(M.validate_primary(mdir, uid, nii, self.labels, ident), [], how)
            self.assertEqual(M.validate_auxiliary(mdir, uid, nii, self.labels,
                                                  M.auxiliary_identity(ident, 'stack'))[0], 'failed', how)
            self.assertFalse(list((self.tmp / 'seg' / uid).glob('*/.*')), how)      # no staging left behind
            shutil.copy(str(nii), str(self.tmp / 'seg' / uid / 'reference.nii.gz'))
        # The final gate keeps every failed-auxiliary series (the primary is valid).
        removed, downgraded = M.prune_invalid_outputs(self.tmp / 'seg', self.tmp / 'nifti', self.labels, ident,
                                                      M.auxiliary_identity(ident, 'stack'))
        self.assertEqual((removed, downgraded), ({}, {}))
        self.assertEqual(len(list((self.tmp / 'seg').iterdir())), 7)

    def test_never_falls_back_to_folds(self):
        eng, ident, mdir, res = self.produce('stack', inject={'uncertainty': 'fail'})
        self.assertEqual(self.runs(eng), [('run', 'ens5mean'), ('run_uncertainty',)])

    def test_primary_failure_never_accepted(self):
        with self.assertRaises(RuntimeError):
            self.produce('stack', inject={'ens5mean': 'suppressed'})
        self.assertFalse((self.tmp / 'seg' / self.uid / C.MODEL_ID / 'segmentations').exists() and
                         not M.validate_primary(self.tmp / 'seg' / self.uid / C.MODEL_ID, self.uid, self.nii,
                                                self.labels, M.expected_identity(FakeEngine(), None)))

    def test_interruption_after_primary_checkpoint_then_uncertainty_only_recovery(self):
        ckpt = FakeCheckpoint(self.tmp / 'gcs', self.tmp / 'seg')
        with self.assertRaises(Preempted):
            self.produce('stack', inject={'uncertainty': 'interrupt'}, ckpt=ckpt)
        self.assertEqual(ckpt.saves, 1)                        # validated primary saved before the auxiliary work
        st = ckpt.peek_status(self.uid)
        self.assertEqual(st['state'], 'pending')
        # New attempt (fresh VM): restore the checkpoint, the primary is reused, only the uncertainty call runs.
        shutil.rmtree(self.tmp / 'seg')
        ckpt.restore()
        eng, ident, mdir, res = self.produce('stack', restored=True, ckpt=ckpt)
        self.assertTrue(res['primary_reused'])
        self.assertEqual(self.runs(eng), [('run_uncertainty',)])
        self.assertEqual(M.read_status(mdir)['state'], 'complete')
        self.assertEqual(ckpt.saves, 2)                        # updated after successful completion
        self.assertEqual(ckpt.peek_status(self.uid)['state'], 'complete')

    def test_restored_complete_reused_without_any_engine_call(self):
        ckpt = FakeCheckpoint(self.tmp / 'gcs', self.tmp / 'seg')
        self.produce('stack', ckpt=ckpt)
        self.assertEqual(ckpt.saves, 2)
        shutil.rmtree(self.tmp / 'seg')
        ckpt.restore()
        eng, ident, mdir, res = self.produce('stack', restored=True, ckpt=ckpt)
        self.assertEqual((res['primary_reused'], res['auxiliary_reused'], self.runs(eng)), (True, True, []))
        self.assertEqual(ckpt.saves, 2)

    def test_restored_failed_or_tampered_auxiliary_recovered_without_primary(self):
        for tamper in ('failed', 'fold_voxel', 'missing_fold', 'status_identity', 'run_record', 'pending_with_dir',
                       'stale_binding'):
            uid = self._series(f't_{tamper}')
            inject = {'uncertainty': 'fail'} if tamper == 'failed' else None
            _, ident, mdir, _ = self.produce('stack', inject=inject, uid=uid)
            nii = self.tmp / 'nifti' / uid / f'{uid}.nii.gz'
            seg_sha = C.sha256_file(mdir / 'segmentations' / f'{uid}.nii.gz')
            u = mdir / 'uncertainty'
            if tamper == 'fold_voxel':
                _flip_voxel(u / C.FOLD_OUTPUT['fold3'])
            elif tamper == 'missing_fold':
                (u / C.FOLD_OUTPUT['fold5']).unlink()
            elif tamper == 'status_identity':
                st = M.read_status(mdir)
                st['identity']['restore_sha256'] = '0' * 64
                (mdir / M.STATUS_FILE).write_text(json.dumps(st))
            elif tamper == 'run_record':
                r = json.loads((u / 'uncertainty_run.json').read_text())
                r['engine']['effective_uncertainty_lf_sha256'] = '0' * 64
                (u / 'uncertainty_run.json').write_text(json.dumps(r))
            elif tamper == 'pending_with_dir':
                st = M.read_status(mdir)
                st['state'] = 'pending'
                (mdir / M.STATUS_FILE).write_text(json.dumps(st))
            elif tamper == 'stale_binding':
                st = M.read_status(mdir)
                st['primary']['output_sha256'] = '0' * 64
                (mdir / M.STATUS_FILE).write_text(json.dumps(st))
            state, errs = M.validate_auxiliary(mdir, uid, nii, self.labels, M.auxiliary_identity(ident, 'stack'))
            if tamper != 'failed':
                self.assertTrue(errs, tamper)                  # never accepted as complete
            eng, ident, mdir, res = self.produce('stack', restored=True, uid=uid)
            self.assertTrue(res['primary_reused'], tamper)
            self.assertEqual(self.runs(eng), [('run_uncertainty',)], tamper)
            self.assertEqual(M.read_status(mdir)['state'], 'complete', tamper)
            self.assertEqual(C.sha256_file(mdir / 'segmentations' / f'{uid}.nii.gz'), seg_sha, tamper)

    def test_primary_tampering_rejected_and_rerun(self):
        _, ident, mdir, _ = self.produce('stack')
        _flip_voxel(mdir / 'segmentations' / f'{self.uid}.nii.gz')
        eng, ident, mdir, res = self.produce('stack', restored=True)
        self.assertFalse(res['primary_reused'])
        self.assertTrue(res['primary_rejected'])
        self.assertEqual(self.runs(eng), [('run', 'ens5mean'), ('run_uncertainty',)])  # auxiliary follows the primary

    def test_mode_changes(self):
        # none -> stack: the primary is reused, only the uncertainty call runs.
        self.produce('none')
        eng, ident, mdir, res = self.produce('stack', restored=True)
        self.assertEqual((res['primary_reused'], self.runs(eng)), (True, [('run_uncertainty',)]))
        # stack -> none: the auxiliary output is removed, state disabled, nothing runs.
        eng, ident, mdir, res = self.produce('none', restored=True)
        self.assertEqual((res['primary_reused'], self.runs(eng)), (True, []))
        self.assertEqual(M.read_status(mdir)['state'], 'disabled')
        self.assertFalse((mdir / 'uncertainty').exists())
        # stack -> folds: different auxiliary identity, the reference path runs, the primary is reused.
        self.produce('stack', restored=True)
        eng, ident, mdir, res = self.produce('folds', restored=True)
        self.assertEqual(self.runs(eng), [('run', f) for f in C.FOLDS])

    def test_switch_to_none_from_complete_without_method_lookup(self):
        """Regression (KeyError: 'none'): a valid complete stack/folds output validated under mode none is reported
        by the mode/state mismatch only, then removed; the primary is reused unchanged."""
        for prior in ('stack', 'folds'):
            uid = self._series(f'n_{prior}')
            _, ident, mdir, _ = self.produce(prior, uid=uid)
            nii = self.tmp / 'nifti' / uid / f'{uid}.nii.gz'
            seg_sha = C.sha256_file(mdir / 'segmentations' / f'{uid}.nii.gz')
            state, errs = M.validate_auxiliary(mdir, uid, nii, self.labels, M.auxiliary_identity(ident, 'none'))
            self.assertEqual(state, 'complete', prior)
            self.assertIn(f"uncertainty mode {prior!r} != requested 'none'", errs, prior)
            self.assertIn("state 'complete' with mode 'none'", errs, prior)
            self.assertFalse([e for e in errs if 'KeyError' in e or 'unreadable' in e], (prior, errs))
            eng, ident, mdir, res = self.produce('none', restored=True, uid=uid)
            self.assertEqual((res['primary_reused'], self.runs(eng)), (True, []), prior)
            self.assertEqual(M.read_status(mdir)['state'], 'disabled', prior)
            self.assertFalse((mdir / 'uncertainty').exists(), prior)
            self.assertEqual(C.sha256_file(mdir / 'segmentations' / f'{uid}.nii.gz'), seg_sha, prior)
            self.assertEqual(M.validate_auxiliary(mdir, uid, nii, self.labels, M.auxiliary_identity(ident, 'none')),
                             ('disabled', []), prior)

    def test_mode_switches_both_directions(self):
        """none -> stack|folds and stack <-> folds: the primary is always reused, only the requested auxiliary
        work runs, and the result is complete under the new mode only."""
        expect = {'stack': [('run_uncertainty',)], 'folds': [('run', f) for f in C.FOLDS]}
        for a, b in (('none', 'stack'), ('none', 'folds'), ('stack', 'folds'), ('folds', 'stack')):
            uid = self._series(f'sw_{a}_{b}')
            self.produce(a, uid=uid)
            eng, ident, mdir, res = self.produce(b, restored=True, uid=uid)
            nii = self.tmp / 'nifti' / uid / f'{uid}.nii.gz'
            self.assertEqual((res['primary_reused'], self.runs(eng)), (True, expect[b]), (a, b))
            self.assertEqual(M.validate_auxiliary(mdir, uid, nii, self.labels, M.auxiliary_identity(ident, b)),
                             ('complete', []), (a, b))
            other = 'folds' if b == 'stack' else 'stack'
            self.assertTrue(M.validate_auxiliary(mdir, uid, nii, self.labels, M.auxiliary_identity(ident, other))[1])

    def test_malformed_auxiliary_records(self):
        """Malformed status / run records are never accepted (any requested mode), never raise, and are recovered
        (stack) or removed (none) without repeating the primary."""
        def status(mdir, **kv):
            st = M.read_status(mdir)
            st.update(kv)
            (mdir / M.STATUS_FILE).write_text(json.dumps(st))
        cases = {
            'unknown_status_mode': lambda m: status(m, mode='bogus'),
            'unknown_state': lambda m: status(m, state='done'),
            'wrong_schema': lambda m: status(m, schema='x/0'),
            'no_fold_masks': lambda m: status(m, fold_masks=None),
            'status_not_json': lambda m: (m / M.STATUS_FILE).write_text('{not json'),
            'status_not_object': lambda m: (m / M.STATUS_FILE).write_text('[1, 2]'),
            'run_not_json': lambda m: (m / 'uncertainty' / 'uncertainty_run.json').write_text('{'),
            'run_wrong_method': lambda m: (m / 'uncertainty' / 'uncertainty_run.json').write_text(
                json.dumps({'schema': C.SCHEMA_UNCERTAINTY_RUN, 'method': 'standalone_folds'})),
        }
        for name, damage in cases.items():
            for then in ('stack', 'none'):
                uid = self._series(f'mf_{name}_{then}')
                _, ident, mdir, _ = self.produce('stack', uid=uid)
                nii = self.tmp / 'nifti' / uid / f'{uid}.nii.gz'
                seg_sha = C.sha256_file(mdir / 'segmentations' / f'{uid}.nii.gz')
                damage(mdir)
                for mode in ('stack', 'folds', 'none'):
                    state, errs = M.validate_auxiliary(mdir, uid, nii, self.labels, M.auxiliary_identity(ident, mode))
                    self.assertTrue(errs, (name, mode))
                    self.assertFalse(state == 'complete' and not errs, (name, mode))
                eng, ident, mdir, res = self.produce(then, restored=True, uid=uid)
                self.assertTrue(res['primary_reused'], (name, then))
                self.assertEqual(self.runs(eng), [('run_uncertainty',)] if then == 'stack' else [], (name, then))
                self.assertEqual(M.read_status(mdir)['state'], 'complete' if then == 'stack' else 'disabled', (name, then))
                self.assertEqual(C.sha256_file(mdir / 'segmentations' / f'{uid}.nii.gz'), seg_sha, (name, then))

    def test_final_gate_downgrades_invalid_auxiliary_only(self):
        _, ident, mdir, _ = self.produce('stack')
        shutil.copy(str(self.nii), str(mdir.parent / 'reference.nii.gz'))
        _flip_voxel(mdir / 'uncertainty' / C.FOLD_OUTPUT['fold1'])
        aux = M.auxiliary_identity(ident, 'stack')
        removed, downgraded = M.prune_invalid_outputs(self.tmp / 'seg', self.tmp / 'nifti', self.labels, ident, aux)
        self.assertEqual(removed, {})
        self.assertIn(self.uid, downgraded)
        st = M.read_status(mdir)
        self.assertEqual((st['state'], st['failure']['stage']), ('failed', 'final_gate'))
        self.assertFalse((mdir / 'uncertainty').exists())
        self.assertEqual(M.validate_primary(mdir, self.uid, self.nii, self.labels, ident), [])

    def test_cohort_summary(self):
        uids = [self._series(u) for u in ('c1', 'c2', 'c3')]
        _, ident, _, _ = self.produce('stack', uid='c1')
        self.produce('stack', inject={'uncertainty': 'fail'}, uid='c2')
        aux = M.auxiliary_identity(ident, 'stack')
        s = M.uncertainty_summary(self.tmp / 'seg', uids, aux)
        self.assertEqual((s['states']['complete'], s['states']['failed'], s['series_without_primary']),
                         (['c1'], ['c2'], ['c3']))
        self.assertFalse(s['complete_for_all_delivered'] or s['complete_for_all_requested'])
        self.assertIn('error', s['failed']['c2'])
        self.assertTrue(M.uncertainty_summary(self.tmp / 'seg', uids, M.auxiliary_identity(ident, 'none'))
                        ['complete_for_all_requested'])

    def test_counts_and_vote_semantics(self):
        import numpy as np
        import ims_analysis as A
        stack = np.array([[1, 2, 0], [1, 2, 0], [1, 3, 0], [4, 3, 0], [1, 5, 0]], dtype=np.uint8)
        maxc, vote = A.counts_and_vote(stack)
        self.assertEqual(maxc.tolist(), [4, 2, 5])
        self.assertEqual(vote.tolist(), [1, 2, 0])


@needs_scipy
class Downstream(Base):
    """impact_seg_analysis.py: inputs from Boundary B only, verified, results outside it, validated derivation."""

    def setUp(self):
        super().setUp()
        import impact_seg_analysis as AN
        self.AN = AN
        self._lm = C.LABEL_MAP_SHA256
        C.LABEL_MAP_SHA256 = C.canonical_sha256(self.labels)      # synthetic names

    def tearDown(self):
        C.LABEL_MAP_SHA256 = self._lm
        super().tearDown()

    def complete(self, mode='stack', uids=None, failed=(), inject=None):
        """A Boundary-B tree as nb2 delivers it: every uid in uids (and the primary failures in failed) requested;
        engine_provenance.json series and uncertainty sections as the notebook writes them."""
        uids = list(uids or [self.uid])
        for u in uids:
            if u != self.uid:
                self._series(u)
            _, ident, mdir, _ = self.produce(mode, uid=u, inject=(inject or {}).get(u))
            shutil.copy(str(self.tmp / 'nifti' / u / f'{u}.nii.gz'), str(mdir.parent / 'reference.nii.gz'))
        self.ident = ident
        requested = uids + list(failed)
        (self.tmp / 'seg' / 'engine_provenance.json').write_text(json.dumps(
            {'model_id': C.MODEL_ID, 'uncertainty_mode': mode,
             'series': {'requested': requested, 'delivered': sorted(uids), 'failed': sorted(failed)},
             'uncertainty': M.uncertainty_summary(self.tmp / 'seg', requested, M.auxiliary_identity(ident, mode))}))
        return self.tmp / 'seg' / uids[0] / C.MODEL_ID

    def prov(self, edit):
        p = self.tmp / 'seg' / 'engine_provenance.json'
        d = json.loads(p.read_text())
        edit(d)
        p.write_text(json.dumps(d))

    def cohort(self, expected=None):
        return self.AN.cohort_status(self.tmp / 'seg', expected)

    def cohort_rc(self, expected=None, name='x'):
        args = ['cohort', '--boundary-b', str(self.tmp / 'seg'), '--out-dir', str(self.tmp / f'cohort_{name}'), '--derive']
        if expected is not None:
            f = self.tmp / f'expected_{name}.txt'
            f.write_text('# batch manifest\n' + '\n'.join(expected) + '\n')
            args += ['--expected-uids', str(f)]
        return self.AN.main(args)

    def test_derive_matches_direct_vendored_computation(self):
        import numpy as np
        import SimpleITK as sitk
        import ims_analysis as A
        mdir = self.complete()
        out = self.tmp / 'downstream' / self.uid
        self.assertEqual(self.AN.main(['derive', '--model-dir', str(mdir), '--out-dir', str(out)]), 0)
        rec = json.loads((out / 'analysis_record.json').read_text())
        for k in ('code_sha256', 'vendor_sha256', 'dependencies'):
            self.assertIn(k, rec['analysis'])
        self.assertEqual(rec['bindings']['status_sha256'], C.sha256_file(mdir / M.STATUS_FILE))
        ar = lambda p: sitk.GetArrayFromImage(sitk.ReadImage(str(p)))  # noqa: E731
        folds = np.stack([ar(mdir / 'uncertainty' / C.FOLD_OUTPUT[f]) for f in C.FOLDS])
        cover = ar(mdir / 'coverage' / f'{self.uid}.nii.gz') > 0
        maxc, _ = A.counts_and_vote(folds)
        want = np.where(cover, maxc, 0).astype(np.uint8)
        self.assertTrue(np.array_equal(ar(out / 'max_vote_count.mha'), want))
        self.assertEqual(int((ar(out / 'max_vote_count.mha')[~cover] != 0).sum()), 0)   # uncovered -> 0
        rows = list(csv.DictReader((out / 'per_structure.csv').read_text(encoding='utf-8').splitlines()))
        self.assertEqual(len(rows), 126)                                                # absent labels kept
        self.assertFalse(list(mdir.rglob('max_vote_count*')))                         # nothing inside Boundary B

    def test_refusals(self):
        mdir = self.complete()
        inside = mdir.parent / 'analysis'
        with self.assertRaises(RuntimeError):
            self.AN.main(['derive', '--model-dir', str(mdir), '--out-dir', str(inside)])
        _flip_voxel(mdir / 'uncertainty' / C.FOLD_OUTPUT['fold2'])
        self.assertEqual(self.AN.main(['derive', '--model-dir', str(mdir), '--out-dir', str(self.tmp / 'o2')]), 2)
        # A failed auxiliary output is not analysed.
        uid = self._series('f')
        _, _, fdir, _ = self.produce('stack', inject={'uncertainty': 'fail'}, uid=uid)
        self.assertEqual(self.AN.main(['derive', '--model-dir', str(fdir), '--out-dir', str(self.tmp / 'o3')]), 2)

    def test_derive_files_requires_matching_hashes(self):
        mdir = self.complete()
        args = ['derive-files', '--folds', *[str(mdir / 'uncertainty' / C.FOLD_OUTPUT[f]) for f in C.FOLDS],
                '--ensemble', str(mdir / 'segmentations' / f'{self.uid}.nii.gz'),
                '--coverage', str(mdir / 'coverage' / f'{self.uid}.nii.gz'), '--labels', str(mdir / 'label_map.json')]
        exp = {'ens5mean': mdir / 'segmentations' / f'{self.uid}.nii.gz', 'coverage': mdir / 'coverage' / f'{self.uid}.nii.gz',
               **{f: mdir / 'uncertainty' / C.FOLD_OUTPUT[f] for f in C.FOLDS}}
        good = [f'{k}={C.sha256_file(p)}' for k, p in exp.items()]
        self.assertEqual(self.AN.main(args + ['--expect', *good, '--out-dir', str(self.tmp / 'a')]), 0)
        bad = good[:-1] + [good[-1].split('=')[0] + '=' + '0' * 64]
        with self.assertRaises(RuntimeError):
            self.AN.main(args + ['--expect', *bad, '--out-dir', str(self.tmp / 'b')])

    def test_cohort_completeness(self):
        self.complete()
        st = self.cohort()
        self.assertTrue(st['primary_complete'] and st['uncertainty_complete'] and st['provenance_states_match'], st)
        self.assertEqual((st['counts']['complete'], st['errors']), (1, []))
        self.assertEqual(self.cohort_rc(), 0)
        self.assertEqual(self.cohort_rc([self.uid], 'exp'), 0)
        self.prov(lambda d: d['series']['requested'].append('9.9.9'))   # requested, not delivered, not 'failed'
        st = self.cohort()
        self.assertEqual((st['uncertainty_complete'], st['requested_without_primary']), (False, ['9.9.9']))
        self.assertTrue(st['errors'])
        self.assertEqual(self.cohort_rc(name='r'), 1)

    def test_cohort_primary_failure_before_or_in_nb2_is_missing(self):
        """A requested series that failed (recorded by nb2) and one that never reached nb2 (only in the external
        list) are both missing; the delivered ones stay valid."""
        self.complete(uids=[self.uid, 'b'], failed=['c'])
        st = self.cohort()
        self.assertEqual((st['missing'], st['primary_failures_recorded'], st['errors']), (['c'], ['c'], []))
        self.assertFalse(st['primary_complete'])
        st = self.cohort([self.uid, 'b', 'c', 'd'])                    # d failed before nb2 (e.g. in nb1)
        self.assertEqual((st['missing'], st['expected_not_requested']), (['c', 'd'], ['d']))
        self.assertEqual(self.cohort_rc([self.uid, 'b', 'c', 'd'], 'm'), 1)

    def test_cohort_series_omitted_from_archive_requested_list(self):
        """The archive is self-consistent without the omitted series; only the independent list detects it."""
        self.complete(uids=[self.uid, 'b'])
        self.assertTrue(self.cohort()['uncertainty_complete'])
        st = self.cohort([self.uid, 'b', 'omitted'])
        self.assertEqual((st['missing'], st['expected_not_requested']), (['omitted'], ['omitted']))
        self.assertFalse(st['primary_complete'] or st['uncertainty_complete'])
        self.assertEqual(self.cohort_rc([self.uid, 'b', 'omitted'], 'o'), 1)

    def test_cohort_unexpected_and_duplicate_uids(self):
        self.complete(uids=[self.uid, 'b'])
        st = self.cohort([self.uid])                                   # b delivered but not expected
        self.assertEqual((st['unexpected'], st['requested_not_expected']), (['b'], ['b']))
        self.assertFalse(st['primary_complete'])
        st = self.cohort([self.uid, 'b', 'b'])
        self.assertTrue([e for e in st['errors'] if 'duplicate UIDs in the expected list' in e])
        self.assertFalse(st['primary_complete'])
        self.prov(lambda d: d['series']['requested'].append('b'))
        self.assertTrue([e for e in self.cohort()['errors'] if 'duplicate UIDs in the requested list' in e])
        # A series directory present but absent from every list.
        shutil.copytree(self.tmp / 'seg' / 'b', self.tmp / 'seg' / 'stray')
        self.assertIn('stray', self.cohort([self.uid, 'b'])['unexpected'])

    def test_cohort_inconsistent_provenance(self):
        self.complete(uids=[self.uid, 'b'])
        edits = {'delivered': lambda d: d['series'].update(delivered=[self.uid]),
                 'states': lambda d: d['uncertainty']['states'].update(complete=[self.uid], failed=['b']),
                 'mode': lambda d: d.update(uncertainty_mode='folds'),
                 'model': lambda d: d.update(model_id='other')}
        for name, edit in edits.items():
            self.complete(uids=[self.uid, 'b'])
            self.prov(edit)
            st = self.cohort()
            self.assertFalse(st['uncertainty_complete'], name)
            self.assertTrue(st['errors'] or not st['provenance_states_match'], name)
        (self.tmp / 'seg' / 'engine_provenance.json').unlink()
        st = self.cohort([self.uid, 'b'])
        self.assertFalse(st['primary_complete'])
        self.assertIn('engine_provenance.json missing', st['errors'])

    def test_cohort_tampered_coverage_and_label_map(self):
        cases = {
            'coverage_record_count': lambda m: _edit_json(m / 'coverage' / 'coverage.json', uncovered=7),
            'coverage_record_status': lambda m: _edit_json(m / 'coverage' / 'coverage.json', status='FAILED'),
            'coverage_record_missing': lambda m: (m / 'coverage' / 'coverage.json').unlink(),
            'coverage_mask_voxel': lambda m: _flip_voxel(m / 'coverage' / f'{self.uid}.nii.gz'),
            'coverage_in_output_record': lambda m: _edit_json(m / 'output_record.json',
                                                              coverage={'mask_sha256': '0' * 64}),
            'label_map': lambda m: _edit_json(m / 'label_map.json', labels={'1': 'x'}),
        }
        for name, damage in cases.items():
            shutil.rmtree(self.tmp / 'seg', ignore_errors=True)
            mdir = self.complete()
            damage(mdir)
            st = self.cohort([self.uid])
            self.assertEqual(st['invalid_primary'], [self.uid], name)
            self.assertTrue(st['series'][self.uid]['primary_errors'], name)
            self.assertFalse(st['primary_complete'] or st['uncertainty_complete'], name)

    def test_cohort_auxiliary_classes(self):
        """disabled (valid when not requested), pending, failed, corrupted and complete are distinguished; only the
        auxiliary verdict is affected, the primary stays complete."""
        self.complete(mode='none', uids=[self.uid, 'b'])
        st = self.cohort([self.uid, 'b'])
        self.assertEqual((st['counts']['disabled'], st['primary_complete'], st['uncertainty_complete']), (2, True, True))
        self.assertEqual(self.cohort_rc([self.uid, 'b'], 'none'), 0)
        shutil.rmtree(self.tmp / 'seg')
        self.complete(uids=[self.uid, 'b', 'c', 'd', 'e'], inject={'b': {'uncertainty': 'fail'}})
        mc, md, me = (self.tmp / 'seg' / u / C.MODEL_ID for u in ('c', 'd', 'e'))
        (mc / 'uncertainty' / C.FOLD_OUTPUT['fold5']).unlink()                       # incomplete auxiliary output
        st_d = json.loads((md / M.STATUS_FILE).read_text())
        shutil.rmtree(md / 'uncertainty')
        st_d['state'] = 'pending'
        (md / M.STATUS_FILE).write_text(json.dumps(st_d))                           # interrupted, no folds
        (me / M.STATUS_FILE).write_text('{broken')                                   # unreadable status
        st = self.cohort([self.uid, 'b', 'c', 'd', 'e'])
        got = {u: s['uncertainty'] for u, s in st['series'].items()}
        self.assertEqual(got, {self.uid: 'complete', 'b': 'failed', 'c': 'corrupted', 'd': 'pending', 'e': 'corrupted'})
        self.assertTrue(st['primary_complete'])
        self.assertFalse(st['uncertainty_complete'] or st['provenance_states_match'])
        self.assertIn('c', st['unverified_complete'])
        self.assertTrue(st['series']['b']['failure']['error'])
        self.assertEqual(self.cohort_rc([self.uid, 'b', 'c', 'd', 'e'], 'aux'), 1)
        derived = json.loads((self.tmp / 'cohort_aux' / 'cohort_status.json').read_text())['series']
        self.assertEqual([u for u, s in derived.items() if s.get('derived')], [self.uid])  # only verified complete

    def test_analysis_code_not_in_inference_identity(self):
        ident = M.expected_identity(FakeEngine(), None)
        blob = json.dumps(ident)
        for f in ('impact_seg_analysis', 'impact_seg_derive', 'ims_analysis'):
            self.assertNotIn(f, blob)
        self.assertNotIn(C.sha256_file(MODEL_HOME / 'impact_seg_derive.py'), blob)


def _edit_json(p, **kv):
    d = json.loads(Path(p).read_text())
    d.update(kv)
    Path(p).write_text(json.dumps(d))


def _vox(p):
    import nibabel as nib
    import numpy as np
    return np.asanyarray(nib.load(str(p)).dataobj).tobytes()


def _flip_voxel(p):
    import nibabel as nib
    import numpy as np
    img = nib.load(str(p))
    a = np.asanyarray(img.dataobj).copy()
    idx = tuple(np.argwhere(a > 0)[0])
    a[idx] = 0
    nib.save(nib.Nifti1Image(a, img.affine, img.header), str(p))


class FakeCheckpoint:
    """segmentator_checkpoint stand-in: save_seg tars <uid>/<model>/ into a folder, restore untars every saved one."""

    def __init__(self, store, seg_dir):
        self.store, self.seg_dir, self.saves = Path(store), Path(seg_dir), 0
        self.store.mkdir(parents=True, exist_ok=True)

    def save_seg(self, uid):
        subprocess.run(['tar', '-cf', str(self.store / f'{uid}.tar'), '-C', str(self.seg_dir), f'{uid}/{C.MODEL_ID}'],
                       check=True)
        self.saves += 1

    def restore(self):
        self.seg_dir.mkdir(parents=True, exist_ok=True)
        for t in self.store.glob('*.tar'):
            subprocess.run(['tar', '-xf', str(t), '-C', str(self.seg_dir)], check=True)

    def peek_status(self, uid):
        d = self.store / '_peek'
        shutil.rmtree(d, ignore_errors=True)
        d.mkdir()
        subprocess.run(['tar', '-xf', str(self.store / f'{uid}.tar'), '-C', str(d)], check=True)
        return M.read_status(d / uid / C.MODEL_ID)


class ArchiveRoot(Base):
    def test_engine_provenance_and_nb3_names(self):
        ident = M.expected_identity(FakeEngine(), None)
        prov = M.engine_provenance(ident, M.auxiliary_identity(ident, 'stack'), {'distributions': {'konfai': '1.9.0'}},
                                   None, {'snomed_table': None}, None, [])
        self.assertEqual((prov['engine'], prov['version'], prov['model_id']), ('IMPACT-Seg', '1.9.0', 'impact_seg'))
        self.assertEqual(prov['uncertainty_mode'], 'stack')
        algo = f"{prov['engine']} v{prov['version']} {prov['model_id']}"
        self.assertLessEqual(len(algo), 64)
        self.assertEqual(prov['snomed_mapping_governance'], 'cloudsegmentator.snomed_mapping_approval/1')

    def test_bundle_snomed(self):
        sdir, out = self.tmp / 'snomed', self.tmp / 'out'
        sdir.mkdir()
        out.mkdir()
        self.assertEqual(M.bundle_snomed(sdir, out), {'snomed_table': None})
        (sdir / 'snomed_mapping_impact_seg_test.csv').write_text('label_name,MappingStatus\nspleen,PROVISIONAL\n')
        with self.assertRaises(RuntimeError):
            M.bundle_snomed(sdir, out)                      # no status file
        (sdir / 'snomed_mapping_status.json').write_text(json.dumps(
            {'sha256': C.sha256_file(sdir / 'snomed_mapping_impact_seg_test.csv'), 'status': 'PROVISIONAL'}))
        prov = M.bundle_snomed(sdir, out)
        self.assertEqual(prov['snomed_mapping_status'], 'PROVISIONAL')
        self.assertTrue((out / 'snomed_mapping.csv').exists())
        self.assertFalse((out / 'snomed_mapping_approval.json').exists())


class Static(unittest.TestCase):
    def test_vendor_sources(self):
        for line in (MODEL_HOME / 'vendor' / 'SOURCES.sha256').read_text().splitlines():
            if line and not line.startswith('#'):
                sha, name = line.split()
                self.assertEqual(C.sha256_file(MODEL_HOME / 'vendor' / name), sha, name)

    def test_snapshot_manifest(self):
        m = C.read_manifest(MODEL_HOME / 'weights' / 'snapshot_sha256.txt')
        self.assertEqual(len(m), 17)
        for f, sha in C.FOLD_SHA256.items():
            self.assertEqual(m[f'fine-3d/{f}.safetensors'], sha)

    def test_notebook(self):
        nb = json.loads((MODEL_HOME / 'Notebooks' / 'inference.ipynb').read_text(encoding='utf-8'))
        code = [c for c in nb['cells'] if c['cell_type'] == 'code']
        self.assertTrue(all(not c['outputs'] and c['execution_count'] is None for c in code))
        params = [c for c in code if 'parameters' in c['metadata'].get('tags', [])]
        self.assertEqual(len(params), 1)
        src = ''.join(params[0]['source'])
        self.assertIn('uncertainty_mode = "none"', src)
        for c in code:
            ast.parse(''.join(c['source']))
        allsrc = ''.join(''.join(c['source']) for c in code)
        self.assertIn('segmentator_mri', allsrc)
        self.assertNotIn('derive', allsrc)                                # no inference-time derivation
        self.assertIn('M.process_series(', allsrc)

    def test_fold_mapping_convention(self):
        self.assertEqual([m['output'] for m in C.fold_mapping()], [f'folds/fold_{k}.nii.gz' for k in range(5)])
        self.assertEqual([m['checkpoint'] for m in C.fold_mapping()], [f'fold{k + 1}.safetensors' for k in range(5)])
        self.assertEqual([m['channel'] for m in C.fold_mapping()], list(range(5)))

    def test_preset(self):
        p = json.loads((MODEL_HOME / 'inputs.impact_seg.internal_validation.json').read_text())
        self.assertEqual(p['Segmentator.modelName'], 'impact_seg')
        self.assertEqual(p['Segmentator.inferenceRAM'], 26)
        self.assertEqual(p['Segmentator.segmentationType'], 'binary')
        self.assertFalse(p['Segmentator.runRadiomics'] or p['Segmentator.runStructuredReport'])
        self.assertIn('cloudsegmentator-output-conversion-mr', p['Segmentator.outputConversionDocker'])
        self.assertEqual(p['Segmentator.inferenceParamsYaml'], '')       # uncertainty OFF by default
        self.assertEqual(C.UNCERTAINTY_MODES[0], 'none')

    def test_pilot_preset(self):
        """The uncertainty pilot differs from the default only by the params YAML and the GPU/CPU shape, all of them
        declared inputs of the harmonized WDL; the YAML sets exactly uncertainty_mode: stack."""
        import re
        base = json.loads((MODEL_HOME / 'inputs.impact_seg.internal_validation.json').read_text())
        p = json.loads((MODEL_HOME / 'inputs.impact_seg.uncertainty_pilot.json').read_text())
        diff = {k for k in set(base) | set(p) if base.get(k) != p.get(k)}
        self.assertEqual(diff, {'Segmentator.inferenceParamsYaml', 'Segmentator.inferenceGpuType',
                                'Segmentator.inferenceGpuCount', 'Segmentator.inferenceCpus'})
        self.assertEqual(p['Segmentator.inferenceParamsYaml'], 'uncertainty_mode: stack')
        self.assertEqual((p['Segmentator.inferenceRAM'], p['Segmentator.inferenceGpuCount'], p['Segmentator.inferenceCpus']),
                         (26, 1, 4))
        self.assertFalse(p['Segmentator.dicomSegBucketUri'] or p['Segmentator.dicomStoreImportUri'])
        wdl = (MODEL_HOME.parents[1] / 'harmonized' / 'Terra' / 'twoVM.wdl').read_text()
        declared = set(re.findall(r'^\s+(?:String|Int|Boolean|File|Float)\??\s+(\w+)', wdl, re.M))
        self.assertFalse({k.split('.', 1)[1] for k in p} - declared)     # no undeclared workflow input

    def test_pins_match_validated_versions(self):
        pins = {}
        for line in (MODEL_HOME / 'lock' / 'inference.pins.txt').read_text().splitlines():
            if line and not line.startswith('#'):
                n, v = line.split()[0].split('==')
                pins[n.lower()] = v
        for n, v in C.INFERENCE_DISTRIBUTIONS.items():
            self.assertEqual(pins.get(n), v, n)
        self.assertNotIn('colorama', pins)


if __name__ == '__main__':
    unittest.main()
