"""Checkpoint units, producer evidence and GPU memory sampling of the IMPACT-Seg nb2 notebook (notebook-only change).

Two levels:
- Sampler / recorder: the notebook's definitions cell executed alone; runs anywhere (no model, no GPU, no network).
- Notebook attempts: every attempt is the whole notebook in a fresh process (tests/nb_harness.py) inside the built
  image, against a local GCS stand-in (tests/fake_gcs.py) that keeps objects, generations and the attempt ledger
  across attempts. The engine is tests/_synthetic.FakeEngine; nothing else is replaced. Needs /opt/impact_seg.

    docker run --rm --network none -v <repo>:/src:ro <image> \
        python3 -m unittest discover -s /src/workflows/models/impact_seg/tests -p "test_impact_seg_nb2_checkpoint_units.py"
"""
from __future__ import annotations

import io
import json
import os
import shutil
import subprocess
import sys
import tarfile
import tempfile
import time
import unittest
from pathlib import Path

from _synthetic import HERE, MODEL_HOME, REPO, write_image

import impact_seg_common as C

NOTEBOOK = MODEL_HOME / 'Notebooks' / 'inference.ipynb'
HARNESS = HERE / 'nb_harness.py'
HELPERS = REPO / 'workflows' / 'common' / 'Notebooks'
IMAGE_HOME = Path('/opt/impact_seg')
IN_IMAGE = (IMAGE_HOME / 'image_build.json').is_file() and shutil.which('lz4') is not None and os.name == 'posix'
needs_image = unittest.skipUnless(IN_IMAGE, 'needs the built IMPACT-Seg image (/opt/impact_seg, lz4)')
ROOT = 'fake-bucket/ck/S1_W1'
UID = '1.2.3.4.5'


def notebook_cells():
    nb = json.loads(NOTEBOOK.read_text(encoding='utf-8'))
    return [''.join(c['source']) for c in nb['cells'] if c['cell_type'] == 'code']


def definitions_namespace():
    """The imports cell and the checkpoint-unit definitions cell of the notebook, executed alone."""
    cells = notebook_cells()
    defs = [c for c in cells if 'class GpuMemorySampler' in c]
    assert len(defs) == 1
    ns = {'__name__': 'nb_defs'}
    exec(compile(cells[0], '<imports>', 'exec'), ns)
    exec(compile(defs[0], '<units_defs>', 'exec'), ns)
    return ns


FAKE_SMI = r'''
import sys, time
from pathlib import Path
mode, counter = sys.argv[1], Path(sys.argv[2])
n = int(counter.read_text()) if counter.exists() else 0
counter.write_text(str(n + 1))
if mode == 'garbage':
    print('[N/A]'); sys.exit(0)
if mode == 'hang':
    time.sleep(30)
if mode.startswith('fail_after:') and n >= int(mode.split(':')[1]):
    sys.stderr.write('NVML failure\n'); sys.exit(9)
print(f"0, GPU-0000, Tesla T4, 15360, {1000 + 100 * n}")
'''


class Sampler(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix='impact_seg_gpu_'))
        self.ns = definitions_namespace()
        (self.tmp / 'smi.py').write_text(FAKE_SMI)

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def sampler(self, mode, **kw):
        cmd = [sys.executable, str(self.tmp / 'smi.py'), mode, str(self.tmp / f'count_{mode.replace(":", "_")}')]
        return self.ns['GpuMemorySampler'](command=cmd, **kw)

    def test_samples_identity_peak_and_phases(self):
        g = self.sampler('ok', interval_s=0.1).start()
        self.assertEqual(g.status, 'running')
        self.assertTrue(g.alive)
        time.sleep(0.4)
        g.set_phase('u1/primary')
        time.sleep(0.5)
        g.set_phase('idle')
        g.stop()
        self.assertFalse(g.alive)
        s = g.summary(samples=True)
        self.assertEqual(s['status'], 'stopped')
        self.assertEqual(s['gpus'], [{'index': 0, 'uuid': 'GPU-0000', 'name': 'Tesla T4', 'memory_total_mib': 15360}])
        self.assertGreaterEqual(s['sample_count'], 4)
        self.assertEqual(s['sample_count'], len(s['samples']))
        self.assertEqual(s['sampled_peak_used_mib']['0'], max(x[2] for x in s['samples']))
        ph = [p for p in s['phases'] if p['label'] == 'u1/primary']
        self.assertEqual(len(ph), 1)
        self.assertGreaterEqual(ph[0]['samples'], 1)
        self.assertEqual(g.phase_peak('u1/primary'), ph[0]['sampled_peak_used_mib'])
        self.assertEqual(s['peak_kind'], 'sampled')
        self.assertIn('not the PyTorch allocator peak', s['note'])
        self.assertTrue(all(len(x) == 4 for x in s['samples']))

    def test_startup_failure_is_recorded_not_raised(self):
        g = self.ns['GpuMemorySampler'](command=[str(self.tmp / 'no-such-nvidia-smi')], interval_s=0.05).start()
        self.assertEqual(g.status, 'unavailable')
        self.assertFalse(g.alive)
        self.assertIn('FileNotFoundError', g.summary()['last_error'])
        g.stop()                                                   # idempotent, no thread to join
        self.assertEqual(g.status, 'unavailable')

    def test_garbage_output_counts_as_failure(self):
        g = self.sampler('garbage', interval_s=0.05, startup_tries=2).start()
        self.assertEqual((g.status, g.sample_count, g.failures), ('unavailable', 0, 2))
        self.assertIn('unexpected nvidia-smi line', g.last_error)

    def test_failures_mid_run_and_cleanup(self):
        g = self.sampler('fail_after:2', interval_s=0.05).start()
        time.sleep(0.5)
        g.stop()
        s = g.summary()
        self.assertEqual(s['status'], 'stopped')
        self.assertEqual(s['sample_count'], 2)
        self.assertGreater(s['failures'], 0)
        self.assertIn('rc=9', s['last_error'])
        self.assertFalse(g.alive)

    def test_hanging_nvidia_smi_is_timed_out(self):
        g = self.sampler('hang', interval_s=0.05, timeout_s=0.3, startup_tries=1).start()
        self.assertEqual(g.status, 'unavailable')
        self.assertIn('TimeoutExpired', g.last_error)

    def test_stop_before_start_and_sample_cap(self):
        g = self.sampler('ok')
        g.stop()
        self.assertEqual(g.status, 'never_started')
        g = self.sampler('ok', interval_s=0.02, max_samples=3).start()
        time.sleep(0.5)
        g.stop()
        s = g.summary(samples=True)
        self.assertEqual(len(s['samples']), 3)
        self.assertEqual(s['samples_dropped'], s['sample_count'] - 3)
        self.assertEqual(s['sampled_peak_used_mib']['0'], 1000 + 100 * (s['sample_count'] - 1))  # peak kept

    def test_engine_recorder_records_and_delegates(self):
        class E:
            launcher = 'L'

            def run(self, variant, nii, out, work, rec):
                if variant == 'fold3':
                    raise RuntimeError('boom')
                return {'output_sha256': 'x' * 64}

            def run_uncertainty(self, *a):
                return {'restored_sha256': {'fold1': 'a'}}

            def coverage(self, *a):
                return {'status': 'OK'}

        g = self.sampler('ok', interval_s=0.05).start()
        r = self.ns['EngineRecorder'](E(), g)
        self.assertEqual(r.launcher, 'L')
        r.uid = 'u'
        r.coverage(1, 2, 3)
        r.run('ens5mean', 1, 2, 3, 4)
        r.run_uncertainty(1, 2, 3, 4)
        with self.assertRaises(RuntimeError):
            r.run('fold3', 1, 2, 3, 4)
        g.stop()
        self.assertEqual([(c['kind'], c['ok']) for c in r.calls],
                         [('coverage', True), ('primary', True), ('uncertainty', True), ('fold3', False)])
        self.assertEqual(r.calls[1]['output_sha256'], 'x' * 64)
        self.assertEqual(r.calls[2]['restored_sha256'], {'fold1': 'a'})
        self.assertIn('boom', r.calls[3]['error'])
        self.assertEqual(len(r.executed('u', {'primary'})), 1)
        self.assertEqual(len(r.executed('u', {'fold3'})), 0)
        self.assertEqual(len(r.executed('u', {'fold3'}, ok=False)), 1)
        self.assertEqual([p['label'] for p in g.phases][1:], ['u/coverage', 'idle', 'u/primary', 'idle',
                                                             'u/uncertainty', 'idle', 'u/fold3', 'idle'])


class Binding(unittest.TestCase):
    """Primary/auxiliary binding and the finalization order, from the definitions cell alone (runs anywhere)."""

    PRIM = {'record_sha256': 'a' * 64, 'payload_sha256': 'b' * 64, 'generation': 1700000000123456,
            'producer_attempt_id': '1700000000123'}
    OTHER = {'record_sha256': 'c' * 64, 'payload_sha256': 'd' * 64, 'generation': 1700000000123457,
             'producer_attempt_id': 'wrong_attempt'}

    def setUp(self):
        self.ns = definitions_namespace()
        self.be = self.ns['binding_errors']

    def test_exact_binding_accepted(self):
        self.assertEqual(self.be(dict(self.PRIM), dict(self.PRIM, files_sha256={}, record={})), [])

    def test_each_field_contradiction_rejected(self):
        for k in self.ns['BINDING_FIELDS']:
            with self.subTest(field=k):
                e = self.be(dict(self.PRIM, **{k: self.OTHER[k]}), self.PRIM)
                self.assertEqual(len(e), 1, e)
                self.assertTrue(e[0].startswith(f'stale binding: bound to another primary unit (primary_unit.{k} '), e)

    def test_missing_malformed_and_extra_fields_rejected(self):
        cases = {'orphaned': (dict(self.PRIM), None, 'orphaned: no accepted primary unit'),
                 'none': (None, self.PRIM, 'binding missing or malformed: primary_unit is NoneType'),
                 'list': ([], self.PRIM, 'binding missing or malformed: primary_unit is list'),
                 'extra': (dict(self.PRIM, note='x'), self.PRIM, "unexpected primary_unit field(s) ['note']"),
                 'gen_str': (dict(self.PRIM, generation=str(self.PRIM['generation'])), self.PRIM,
                             'binding malformed: primary_unit.generation'),
                 'gen_bool': (dict(self.PRIM, generation=True), dict(self.PRIM, generation=True),
                              'binding malformed: primary_unit.generation'),
                 'gen_zero': (dict(self.PRIM, generation=0), self.PRIM, 'binding malformed: primary_unit.generation'),
                 'sha_upper': (dict(self.PRIM, record_sha256='A' * 64), self.PRIM,
                               'binding malformed: primary_unit.record_sha256'),
                 'sha_short': (dict(self.PRIM, payload_sha256='b' * 63), self.PRIM,
                               'binding malformed: primary_unit.payload_sha256'),
                 'producer_int': (dict(self.PRIM, producer_attempt_id=1700000000123), self.PRIM,
                                  'binding malformed: primary_unit.producer_attempt_id'),
                 'producer_empty': (dict(self.PRIM, producer_attempt_id=''), dict(self.PRIM, producer_attempt_id=''),
                                    'binding malformed: primary_unit.producer_attempt_id')}
        for k in self.ns['BINDING_FIELDS']:
            b = dict(self.PRIM)
            del b[k]
            cases[f'missing_{k}'] = (b, self.PRIM, f'binding missing: primary_unit.{k}')
        for name, (b, prim, want) in cases.items():
            with self.subTest(case=name):
                e = self.be(b, prim)
                self.assertTrue(any(want in x for x in e), e)

    def test_restore_check_rejects_a_wrong_primary_producer_only(self):
        """The coordinator's exercise: a K2-like auxiliary record, consistent in every respect but
        primary_unit.producer_attempt_id, must be rejected by _check()."""
        import types
        ns, uid, t0 = self.ns, '1.2.3.4.5', 1700000000.0
        status_file = 'uncertainty_status.json'
        unc = [f'fold_{i}.nii.gz' for i in range(5)] + ['uncertainty_run.json']
        masks = {f: f'{i}' * 64 for i, f in enumerate(C.FOLDS)}
        ns['C'], ns['MODEL'] = C, 'impact_seg'
        ns['M'] = types.SimpleNamespace(STATUS_FILE=status_file, UNCERTAINTY_FILES=tuple(unc))
        d = Path(tempfile.mkdtemp(prefix='impact_seg_bind_'))
        self.addCleanup(shutil.rmtree, d, True)
        (d / status_file).write_text(json.dumps({'state': 'complete', 'identity_sha256': 'e' * 64,
                                                 'fold_masks': [{'fold': f, 'native_sha256': h} for f, h in masks.items()]}))
        files = {r: '9' * 64 for r in ns['unit_inventory']('auxiliary', uid)}
        U = ns['CheckpointUnits'].__new__(ns['CheckpointUnits'])
        U.run_id, U.identity_sha256, U.aux_identity_sha256, U.mode = 'S1_W1', 'f' * 64, 'e' * 64, 'stack'
        U.attempt = {'kind': 'inference', 'id': '1700000900000', 'start_epoch': t0 + 900}
        U.prior = {self.PRIM['producer_attempt_id']: {'id': self.PRIM['producer_attempt_id'], 'start_epoch': t0}}
        U.units = {uid: {'primary': {'restored': dict(self.PRIM)}, 'auxiliary': {}}}
        name = f'seg/{uid}/impact_seg_uncertainty.tar.lz4'
        rec = {'schema': ns['UNIT_SCHEMA'], 'unit': 'auxiliary', 'model': 'impact_seg', 'uid': uid, 'run_id': 'S1_W1',
               'object': name, 'files_sha256': files, 'payload_sha256': C.canonical_sha256(files), 'mode': 'stack',
               'aux_identity_sha256': 'e' * 64, 'state': 'complete', 'status_sha256': files[status_file],
               'execution': {'uncertainty': {'ok': True, 'restored_sha256': masks}},
               'producer': {'kind': 'inference', 'attempt_id': self.PRIM['producer_attempt_id'],
                            'attempt_start_epoch': t0},
               'saved_epoch': t0 + 10, 'primary_unit': dict(self.PRIM)}
        meta = {'time_created_epoch': t0 + 11}
        self.assertEqual(U._check('auxiliary', uid, name, meta, rec, files, d), [])
        for k in self.ns['BINDING_FIELDS']:
            with self.subTest(field=k):
                bad = dict(rec, primary_unit=dict(self.PRIM, **{k: self.OTHER[k]}))
                e = U._check('auxiliary', uid, name, meta, bad, files, d)
                self.assertEqual([x for x in e if f'primary_unit.{k}' in x], e)
                self.assertEqual(len(e), 1)
        e = U._check('auxiliary', uid, name, meta, dict(rec, producer=dict(rec['producer'], attempt_id=1700000000123)),
                     files, d)
        self.assertTrue(any('is not a non-empty string' in x for x in e), e)

    def test_restore_and_final_attribution_share_the_complete_comparison(self):
        src = [c for c in notebook_cells() if 'class GpuMemorySampler' in c][0]

        def body(name):
            i = src.index(f'    def {name}(')
            j = src.find('\n    def ', i + 1)
            return src[i:j if j > 0 else None]
        self.assertIn('binding_errors(', body('_check'))
        self.assertIn('binding_errors(', body('_final_evidence'))
        self.assertNotIn("b.get('record_sha256')", src)               # no partial comparison left anywhere

    def test_finalization_order(self):
        src = [c for c in notebook_cells() if 'class GpuMemorySampler' in c][0]
        i = src.index('    def _final_evidence(')
        f = src[i:]
        seal, listing = f.index('self._seal_and_upload_journal()'), f.index("self._list_objects('')")
        self.assertLess(seal, listing)                                 # the final journal precedes the final listing
        self.assertNotIn('flush_journal', f)                           # nothing is written after the seal
        self.assertNotIn('_read_back(', f[seal:])                      # read-back retries happen before the seal


@needs_image
class NotebookAttempts(unittest.TestCase):
    """Each test runs one or more notebook attempts of one run (same run_id, same checkpoint prefix)."""

    def setUp(self):
        import fake_gcs
        self.tmp = Path(tempfile.mkdtemp(prefix='impact_seg_units_'))
        self.store_dir = self.tmp / 'gcs'
        self.store = fake_gcs.Store(self.store_dir)
        self.n = 0
        self.ba = {}

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    # ------------------------------------------------------------------------------------------------ helpers
    def boundary_a(self, series):
        key = tuple(series)
        if key not in self.ba:
            src = self.tmp / f'ba{len(self.ba)}' / 'converted_nifti'
            for k, uid in enumerate(series):
                write_image(src / uid / f'{uid}.nii.gz', seed=k)
            out = src.parent / 'converted_nifti.tar.lz4'
            subprocess.run(['bash', '-o', 'pipefail', '-c',
                            f'tar -cf - -C {src.parent} converted_nifti | lz4 -q -f - {out}'], check=True)
            self.ba[key] = out
        return self.ba[key]

    def attempt(self, mode='stack', series=(UID,), ckpt=True, faults=None, **kw):
        self.n += 1
        wd = self.tmp / f'a{self.n}'
        if faults is not None:
            (self.store_dir / 'faults.json').write_text(json.dumps(faults))
        params = {'uncertainty_mode': mode, 'run_id': 'S1_W1'}
        if ckpt:
            params['checkpoint_gcs'] = 'gs://fake-bucket/ck'
        cfg = {'notebook': str(NOTEBOOK), 'workdir': str(wd), 'store': str(self.store_dir) if ckpt else None,
               'params': params, 'boundary_a': str(self.boundary_a(list(series))), 'helpers_dir': str(HELPERS),
               'result': str(wd) + '_result.json', **kw}
        (self.tmp / f'cfg{self.n}.json').write_text(json.dumps(cfg))
        p = subprocess.run([sys.executable, str(HARNESS), str(self.tmp / f'cfg{self.n}.json')],
                           stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, timeout=900)
        res = json.loads(Path(cfg['result']).read_text())
        res['rc'], res['stderr'] = p.returncode, p.stderr[-4000:]
        res['log'] = (wd / 'nb2.log').read_text()
        res['prov'] = None
        if (wd / 'segmentations.tar.lz4').exists():
            raw = subprocess.run(['bash', '-o', 'pipefail', '-c', f'lz4 -d -c {wd}/segmentations.tar.lz4 | '
                                  'tar -xOf - segmentations/engine_provenance.json'],
                                 stdout=subprocess.PIPE, check=True).stdout
            res['prov'] = json.loads(raw)
        return res

    def ok(self, res):
        self.assertEqual(res['status'], 'completed', res.get('error', '') + res['stderr'])
        return res

    def obj(self, uid=UID, unit='primary'):
        name = 'impact_seg' if unit == 'primary' else 'impact_seg_uncertainty'
        return f'{ROOT}/seg/{uid}/{name}.tar.lz4'

    def head(self, uid=UID, unit='primary'):
        return self.store.head(self.obj(uid, unit))

    def ledger(self):
        return [json.loads(self.store.get(n)) for n in self.store.names(f'{ROOT}/attempts/inference/')]

    def journals(self):
        return {n: json.loads(self.store.get(n)) for n in self.store.names(f'{ROOT}/evidence/impact_seg/')}

    def rewrite_unit(self, mutate, uid=UID, unit='primary'):
        """Download a unit, let mutate(<uid>/<unit name>/ dir) change it, store it again (a new generation, as
        another writer would)."""
        key = self.obj(uid, unit)
        d = self.tmp / f'rw{self.n}_{unit}'
        shutil.rmtree(d, ignore_errors=True)
        d.mkdir()
        (d / 'u.tar.lz4').write_bytes(self.store.get(key))
        subprocess.run(['bash', '-o', 'pipefail', '-c', f'lz4 -d -c {d}/u.tar.lz4 | tar -xf - -C {d}'], check=True)
        udir = d / uid / ('impact_seg' if unit == 'primary' else 'impact_seg_uncertainty')
        mutate(udir)
        subprocess.run(['bash', '-o', 'pipefail', '-c', f'tar -cf - -C {d} {uid} | lz4 -q -f - {d}/n.tar.lz4'],
                       check=True)
        self.store.put(key, (d / 'n.tar.lz4').read_bytes())

    @staticmethod
    def rehash(udir):
        rec = json.loads((udir / 'checkpoint_unit.json').read_text())
        rec['files_sha256'] = {k: C.sha256_file(udir / k) for k in rec['files_sha256'] if (udir / k).is_file()}
        rec['payload_sha256'] = C.canonical_sha256(rec['files_sha256'])
        (udir / 'checkpoint_unit.json').write_text(json.dumps(rec))

    @staticmethod
    def flip(p):
        import nibabel as nib
        import numpy as np
        img = nib.load(str(p))
        a = np.asanyarray(img.dataobj).copy()
        idx = tuple(np.argwhere(a > 0)[0])
        a[idx] = 0
        nib.save(nib.Nifti1Image(a, img.affine, img.header), str(p))

    def kinds(self, res, uid=UID):
        return [c['kind'] for c in res['engine_calls'] if c['uid'] == uid and c['ok']]

    def unit_ev(self, res, uid=UID, unit='primary'):
        return res['prov']['checkpoint_evidence']['units'][uid][unit]

    def complete_run(self, mode='stack'):
        r = self.ok(self.attempt(mode))
        self.assertEqual(self.kinds(r), ['coverage', 'primary'] + (['uncertainty'] if mode == 'stack' else []))
        return r

    # ------------------------------------------------------------------------------------------------ K1-K7
    def test_K1_K2_K3_interruption_uncertainty_only_recovery_and_full_reuse(self):
        r1 = self.attempt(inject={'uncertainty': 'interrupt'})
        self.assertEqual(r1['status'], 'preempted')
        self.assertFalse(r1['gpu_alive_after'])                       # sampler stopped on the interruption path
        self.assertEqual(r1['gpu_status'], 'stopped')
        p1 = self.head()
        self.assertIsNotNone(p1)                                      # K1: the primary unit is stored ...
        self.assertIsNone(self.head(unit='auxiliary'))                # ... and no auxiliary (pending never saved)
        a1 = self.ledger()[0]['id']
        j1 = self.journals()[f'{ROOT}/evidence/impact_seg/{a1}.json']
        saves = [e for e in j1['events'] if e['event'] == 'save']
        self.assertEqual([(e['unit'], e['ok'], e['readback']['ok']) for e in saves], [('primary', True, True)])

        r2 = self.ok(self.attempt())                                  # K2
        self.assertEqual(self.kinds(r2), ['uncertainty'])             # the primary is not recomputed
        self.assertEqual(self.head()['generation'], p1['generation'])  # ... nor uploaded again
        self.assertIn(f'[unit] {UID} impact_seg primary restored_validated | kept (restored unit)', r2['log'])
        self.assertIn(f'[unit] {UID} impact_seg uncertainty computed', r2['log'])
        self.assertIn('partially restored: primary restored_validated, uncertainty computed', r2['log'])
        self.assertNotIn('restored from checkpoint (validated)', r2['log'])
        self.assertNotRegex(r2['log'], r'(?m)^\s*impact_seg: [\d.]+s')  # not the computed-primary line
        a2 = [a['id'] for a in self.ledger() if a['id'] != a1][0]
        pe, ae = self.unit_ev(r2), self.unit_ev(r2, unit='auxiliary')
        self.assertEqual((pe['state'], pe['stored_by'], pe['attribution']['producer_attempt_id']),
                         ('restored_validated', 'earlier_attempt', a1))
        self.assertEqual((ae['state'], ae['stored_by'], ae['attribution']['producer_attempt_id']),
                         ('computed', 'this_attempt', a2))
        self.assertEqual(ae['record']['primary_unit'], {'record_sha256': pe['record_sha256'],
                                                       'payload_sha256': pe['record']['payload_sha256'],
                                                       'generation': p1['generation'], 'producer_attempt_id': a1})
        self.assertEqual(ae['record']['execution']['uncertainty']['ok'], True)
        self.assertEqual(r2['prov']['checkpoint_restored_series'], [])   # metrics: not a fully restored series

        r3 = self.ok(self.attempt())                                  # K3
        self.assertEqual(self.kinds(r3), [])
        self.assertIn('  restored from checkpoint (validated); uncertainty complete', r3['log'])
        self.assertEqual(r3['units_stats']['units_uploaded'], 0)
        self.assertEqual(r3['prov']['checkpoint_restored_series'], [UID])
        ev = r3['prov']['checkpoint_evidence']
        self.assertEqual(len(ev['attempt_journals']), 2)               # A1 and A2 journals survive in Boundary B
        self.assertEqual(len(ev['prior_attempts']), 2)
        self.assertTrue(all(u['attribution']['attributed'] for u in ev['units'][UID].values()))
        self.assertEqual(self.unit_ev(r3, unit='auxiliary')['attribution']['producer_attempt_id'], a2)
        self.assertTrue(any(n.endswith(f'seg/{UID}/impact_seg.tar.lz4') and o['generation'] == p1['generation']
                            for o in ev['listing_final'] for n in [o['name']]))

    def test_K4_fold_tampered_auxiliary_rejected_and_recomputed(self):
        self.complete_run()
        self.rewrite_unit(lambda d: self.flip(d / 'uncertainty' / C.FOLD_OUTPUT['fold3']), unit='auxiliary')
        r = self.ok(self.attempt())
        self.assertEqual(self.kinds(r), ['uncertainty'])
        self.assertIn('uncertainty checkpoint REJECTED (not restored)', r['log'])
        self.assertIn('payload file hashes differ from the unit record', r['log'])
        ae = self.unit_ev(r, unit='auxiliary')
        self.assertEqual(ae['state'], 'recomputed')
        self.assertIn('payload file hashes differ from the unit record', ae['record']['supersedes']['rejected_reasons'])
        self.assertEqual(self.unit_ev(r)['state'], 'restored_validated')

    def test_K5_primary_tampered_rejected_at_unit_level(self):
        self.complete_run()
        self.rewrite_unit(lambda d: self.flip(d / 'segmentations' / f'{UID}.nii.gz'))
        r = self.ok(self.attempt())
        self.assertEqual(self.kinds(r), ['coverage', 'primary', 'uncertainty'])
        pe, ae = self.unit_ev(r), self.unit_ev(r, unit='auxiliary')
        self.assertEqual((pe['state'], ae['state']), ('rejected_recomputed', 'recomputed'))
        self.assertIn('orphaned: no accepted primary unit for this series', r['log'])
        self.assertTrue(pe['attribution']['attributed'])

    def test_K5b_consistently_rehashed_primary_rejected_by_validation(self):
        self.complete_run()
        self.rewrite_unit(lambda d: (self.flip(d / 'segmentations' / f'{UID}.nii.gz'), self.rehash(d)))
        r = self.ok(self.attempt())
        self.assertIn('restored primary REJECTED, re-run:', r['log'])     # the unit checks pass; validation does not
        self.assertIn('segmentation SHA-256 differs from output_record.json', r['log'])
        self.assertEqual(self.unit_ev(r)['state'], 'rejected_recomputed')
        self.assertEqual(self.kinds(r), ['coverage', 'primary', 'uncertainty'])

    def test_K6_coverage_tampered(self):
        self.complete_run()
        self.rewrite_unit(lambda d: self.flip(d / 'coverage' / f'{UID}.nii.gz'))
        r = self.ok(self.attempt())
        self.assertEqual(self.unit_ev(r)['state'], 'rejected_recomputed')
        self.assertIn('payload file hashes differ from the unit record', r['log'])
        self.assertEqual(self.kinds(r), ['coverage', 'primary', 'uncertainty'])

    def test_K7_mode_none_after_stack(self):
        self.complete_run()
        r = self.ok(self.attempt('none'))
        self.assertEqual(self.kinds(r), [])
        self.assertIn('  restored from checkpoint (validated); uncertainty disabled', r['log'])
        iso = r['prov']['checkpoint_evidence']['isolated']
        self.assertEqual([(i['unit'], i['reasons']) for i in iso],
                         [('auxiliary', ['auxiliary unit not used: uncertainty_mode none'])])
        self.assertEqual(r['prov']['uncertainty']['states']['disabled'], [UID])

    # ------------------------------------------------------------------------------------------------ new cases
    def test_interruption_between_primary_and_auxiliary_save(self):
        r1 = self.attempt(faults=[{'op': 'upload', 'match': 'impact_seg_uncertainty', 'action': 'preempt'}])
        self.assertEqual(r1['status'], 'preempted')                   # the VM died while saving the auxiliary
        self.assertIsNone(self.head(unit='auxiliary'))
        r2 = self.ok(self.attempt())
        self.assertEqual(self.kinds(r2), ['uncertainty'])
        self.assertEqual(self.unit_ev(r2)['state'], 'restored_validated')

    def test_interruption_right_after_auxiliary_upload(self):
        r1 = self.attempt(faults=[{'op': 'upload', 'match': 'impact_seg_uncertainty', 'action': 'preempt_after'}])
        self.assertEqual(r1['status'], 'preempted')
        self.assertIsNotNone(self.head(unit='auxiliary'))             # stored, but the attempt never read it back
        r2 = self.ok(self.attempt())
        self.assertEqual(self.kinds(r2), [])                          # the complete record is enough to restore it
        a1 = self.ledger()[0]['id']
        self.assertEqual(self.unit_ev(r2, unit='auxiliary')['attribution']['producer_attempt_id'], a1)

    def test_orphaned_auxiliary_isolated(self):
        self.complete_run()
        self.store.delete(self.obj())
        r = self.ok(self.attempt())
        self.assertEqual(self.kinds(r), ['coverage', 'primary', 'uncertainty'])
        self.assertIn('orphaned: no accepted primary unit for this series', r['log'])
        self.assertEqual(self.unit_ev(r)['state'], 'computed')
        self.assertEqual(self.unit_ev(r, unit='auxiliary')['state'], 'recomputed')

    # ---------------------------------------------------------------------------- binding (I3.1: all four fields)
    def rebind(self, change):
        """Rewrite the auxiliary unit consistently (a new archive and record, valid in every other respect) with
        change(primary_unit) applied to its binding."""
        def mutate(d):
            rec = json.loads((d / 'checkpoint_unit.json').read_text())
            rec['primary_unit'] = change(rec['primary_unit'])
            (d / 'checkpoint_unit.json').write_text(json.dumps(rec))
        self.rewrite_unit(mutate, unit='auxiliary')

    def assert_aux_rejected_primary_kept(self, r, reason, p_gen):
        self.assertIn('uncertainty checkpoint REJECTED (not restored)', r['log'])
        self.assertIn(reason, r['log'])
        self.assertEqual(self.kinds(r), ['uncertainty'])              # only the auxiliary work is redone
        pe, ae = self.unit_ev(r), self.unit_ev(r, unit='auxiliary')
        a_prev = sorted(self.ledger(), key=lambda x: x['start_epoch'])[0]['id']
        me = r['prov']['checkpoint_evidence']['attempt']['id']
        # The accepted primary unit is unaffected: kept, not uploaded again, still attributed to its producer.
        self.assertEqual((pe['state'], pe['stored_by'], pe['attribution']['producer_attempt_id']),
                         ('restored_validated', 'earlier_attempt', a_prev))
        self.assertEqual(self.head()['generation'], p_gen)
        self.assertEqual(r['units_stats']['units_uploaded'], 1)
        self.assertEqual((ae['state'], ae['attribution']['producer_attempt_id']), ('recomputed', me))
        self.assertEqual(ae['record']['primary_unit'], {'record_sha256': pe['record_sha256'],
                                                       'payload_sha256': pe['record']['payload_sha256'],
                                                       'generation': p_gen, 'producer_attempt_id': a_prev})
        self.assertTrue(any(reason in x for x in ae['record']['supersedes']['rejected_reasons']))

    def binding_field_case(self, field, value):
        self.complete_run()
        p_gen = self.head()['generation']
        self.rebind(lambda b: dict(b, **{field: value(b[field])}))
        r = self.ok(self.attempt())
        self.assert_aux_rejected_primary_kept(
            r, f'stale binding: bound to another primary unit (primary_unit.{field} ', p_gen)

    def test_binding_record_sha256_contradiction_rejected(self):
        self.binding_field_case('record_sha256', lambda v: '0' * 64)

    def test_binding_payload_sha256_contradiction_rejected(self):
        self.binding_field_case('payload_sha256', lambda v: 'f' * 64)

    def test_binding_generation_contradiction_rejected(self):
        self.binding_field_case('generation', lambda v: v + 1)

    def test_binding_producer_attempt_id_contradiction_rejected(self):
        # Archive and record consistently rewritten; only the primary producer id contradicts the accepted primary.
        self.binding_field_case('producer_attempt_id', lambda v: 'wrong_attempt')

    def test_binding_missing_and_malformed_rejected(self):
        self.complete_run()
        p_gen = self.head()['generation']
        cases = [('missing field', lambda b: {k: v for k, v in b.items() if k != 'generation'},
                  'binding missing: primary_unit.generation'),
                 ('not an object', lambda b: None, 'binding missing or malformed: primary_unit is NoneType'),
                 ('generation as text', lambda b: dict(b, generation=str(b['generation'])),
                  'binding malformed: primary_unit.generation'),
                 ('malformed hash', lambda b: dict(b, record_sha256='XYZ'), 'binding malformed: primary_unit.record_sha256'),
                 ('extra field', lambda b: dict(b, note='x'), "unexpected primary_unit field(s) ['note']")]
        for what, change, reason in cases:          # each attempt recomputes and stores a valid auxiliary unit again
            with self.subTest(case=what):
                self.rebind(change)
                self.assert_aux_rejected_primary_kept(self.ok(self.attempt()), reason, p_gen)

    # ------------------------------------------------------------------------- finalization (I3.1: one snapshot)
    def journal_name(self, r):
        return f"{ROOT}/evidence/impact_seg/{r['prov']['checkpoint_evidence']['attempt']['id']}.json"

    def assert_consistent_snapshot(self, r):
        """A successful finalization: the final journal is the live object at the generation the listing shows, its
        bytes are the embedded text, and the final listing is the live state after the notebook ended."""
        import hashlib
        ev = r['prov']['checkpoint_evidence']
        fin, fj = ev['finalization'], ev['finalization']['final_journal']
        self.assertEqual((fin['status'], fin['problems']), ('complete', []))
        live = self.store.head(self.journal_name(r))
        self.assertEqual((fj['uploaded'], fj['generation'], fj['listed_generation']),
                         (True, live['generation'], live['generation']))
        self.assertTrue(fj['readback']['ok'])
        self.assertEqual(fj['readback']['generation'], fj['generation'])
        data = self.store.get(self.journal_name(r))
        self.assertEqual(hashlib.sha256(ev['final_journal_text'].encode('utf-8')).hexdigest(), fj['sha256'])
        self.assertEqual(hashlib.sha256(data).hexdigest(), fj['sha256'])
        self.assertEqual(json.loads(data), ev['journal'])
        self.assertTrue(ev['journal']['final'])
        self.assertEqual(ev['journal']['previous_journal_generation'], fj['expected_generation'])
        self.assertNotEqual(fj['expected_generation'], fj['generation'])
        listed = {o['name']: o['generation'] for o in ev['listing_final']}
        stored = {n[len(ROOT) + 1:]: self.store.head(n)['generation'] for n in self.store.names(f'{ROOT}/')}
        self.assertEqual(listed, stored)                     # nothing was written after the final listing
        for u in ev['units'].values():
            for unit in u.values():
                if 'generation' in unit:
                    self.assertEqual(unit['generation_listed'], unit['generation'])
        me = ev['attempt']['id']
        self.assertTrue(fin['ledger'][me]['equals_record_at_seal'])
        self.assertEqual(fin['ledger'][me]['record'], ev['journal']['attempt_ledger_at_seal'])
        self.assertEqual(ev['diagnostics_after_snapshot'], [])
        self.assertIn('[unit] evidence finalization complete: final journal generation', r['log'])
        return ev

    def test_finalization_snapshot_consistent_single_attempt(self):
        ev = self.assert_consistent_snapshot(self.complete_run())
        self.assertEqual(ev['attempt_journals'], {})
        self.assertTrue(all(u['attribution']['attributed'] for u in ev['units'][UID].values()))

    def test_finalization_snapshot_consistent_across_attempts(self):
        self.assertEqual(self.attempt(inject={'uncertainty': 'interrupt'})['status'], 'preempted')
        a1 = self.ledger()[0]['id']
        r = self.ok(self.attempt())
        ev = self.assert_consistent_snapshot(r)
        j1 = ev['attempt_journals'][f'evidence/impact_seg/{a1}.json']
        self.assertEqual(j1['generation'], self.store.head(f'{ROOT}/evidence/impact_seg/{a1}.json')['generation'])
        self.assertFalse(j1['journal']['final'])             # A1 was preempted before any finalization
        self.assertTrue(ev['finalization']['ledger'][a1]['equals_record_read_at_restore'])

    def final_fault_case(self, faults, code):
        r = self.ok(self.attempt(faults=faults))
        ev = r['prov']['checkpoint_evidence']
        fin = ev['finalization']
        self.assertEqual(fin['status'], 'incomplete')
        self.assertIn(code, [p['code'] for p in fin['problems']])
        self.assertIn(f'[unit] WARNING checkpoint evidence finalization: {code}', r['log'])
        self.assertEqual(r['prov']['uncertainty']['states']['complete'], [UID])   # delivery unaffected
        return r, ev

    def test_final_journal_upload_failure(self):
        r, ev = self.final_fault_case([{'op': 'upload', 'match': 'evidence/impact_seg/', 'content': '"final": true',
                                        'action': 'error'}], 'journal_upload_failed')
        fj = ev['finalization']['final_journal']
        self.assertEqual((fj['uploaded'], fj['generation']), (False, None))
        self.assertFalse(json.loads(self.store.get(self.journal_name(r)))['final'])   # the stored one is intermediate
        self.assertTrue(ev['journal']['final'])                                     # the evidence holds the sealed one
        self.assertTrue(all(u['attribution']['attributed'] for u in ev['units'][UID].values()))

    def test_final_journal_readback_failure(self):
        r, ev = self.final_fault_case([{'op': 'download', 'match': 'evidence/impact_seg/', 'action': 'corrupt'}],
                                      'journal_readback_failed')
        self.assertFalse(ev['finalization']['final_journal']['readback']['ok'])

    def test_final_listing_failure(self):
        r, ev = self.final_fault_case([{'op': 'list', 'match': f'{ROOT}/', 'exact': True, 'action': 'error'}],
                                      'final_listing_failed')
        self.assertIsNone(ev['listing_final'])
        for u in ev['units'][UID].values():
            self.assertFalse(u['attribution']['attributed'])
            self.assertIn('no final listing: the live generation is unverified', u['attribution']['errors'])

    def test_final_journal_generation_changed_after_upload(self):
        r, ev = self.final_fault_case([{'op': 'upload', 'match': 'evidence/impact_seg/', 'content': '"final": true',
                                        'action': 'overwrite_after'}], 'journal_generation_changed')
        fj = ev['finalization']['final_journal']
        self.assertNotEqual(fj['listed_generation'], fj['generation'])

    def test_ledger_changed_or_unknown_after_restore(self):
        self.assertEqual(self.attempt(inject={'uncertainty': 'interrupt'})['status'], 'preempted')
        a1 = self.ledger()[0]
        writes = [{'name': f'{ROOT}/attempts/inference/{a1["id"]}.json', 'data': json.dumps(dict(a1, phase='x'))},
                  {'name': f'{ROOT}/attempts/inference/1.json', 'data': json.dumps({'id': '1', 'kind': 'inference'})}]
        r, ev = self.final_fault_case([{'op': 'upload', 'match': 'impact_seg_uncertainty', 'action': 'also_write',
                                        'writes': writes}], 'ledger_record_changed')
        codes = [p['code'] for p in ev['finalization']['problems']]
        self.assertIn('ledger_record_unknown', codes)
        self.assertFalse(ev['finalization']['ledger'][a1['id']]['equals_record_read_at_restore'])

    def test_incomplete_unit_rejected_even_when_consistently_rehashed(self):
        self.complete_run()

        def drop(d):
            (d / 'uncertainty' / C.FOLD_OUTPUT['fold5']).unlink()
            self.rehash(d)
        self.rewrite_unit(drop, unit='auxiliary')
        r = self.ok(self.attempt())
        self.assertIn('inventory', r['log'])
        self.assertEqual(self.unit_ev(r, unit='auxiliary')['state'], 'recomputed')

    def test_unit_of_another_inference_identity_rejected(self):
        self.complete_run()

        def other(d):
            rec = json.loads((d / 'checkpoint_unit.json').read_text())
            rec['identity_sha256'] = 'f' * 64
            (d / 'checkpoint_unit.json').write_text(json.dumps(rec))
        self.rewrite_unit(other)
        r = self.ok(self.attempt())
        self.assertIn('inference identity differs from this run', r['log'])
        self.assertEqual(self.unit_ev(r)['state'], 'rejected_recomputed')

    def test_producer_times_inconsistent_with_ledger_rejected(self):
        self.complete_run()

        def early(d):
            rec = json.loads((d / 'checkpoint_unit.json').read_text())
            rec['saved_epoch'] = rec['producer']['attempt_start_epoch'] - 3600
            (d / 'checkpoint_unit.json').write_text(json.dumps(rec))
        self.rewrite_unit(early)
        r = self.ok(self.attempt())
        self.assertIn('saved time inconsistent with the producer start', r['log'])
        self.assertEqual(self.unit_ev(r)['state'], 'rejected_recomputed')

    def test_tampered_producer_record_and_identical_recomputed_output(self):
        self.complete_run()

        def producer(d):
            rec = json.loads((d / 'checkpoint_unit.json').read_text())
            rec['producer']['attempt_id'] = '1234567890123'
            (d / 'checkpoint_unit.json').write_text(json.dumps(rec))
        self.rewrite_unit(producer)
        r = self.ok(self.attempt())
        self.assertIn('producer attempt 1234567890123 has no ledger record in this run', r['log'])
        self.assertEqual(self.kinds(r), ['coverage', 'primary', 'uncertainty'])
        pe = self.unit_ev(r)
        a2 = r['prov']['checkpoint_evidence']['attempt']['id']
        # The recomputed prediction is identical to the rejected unit's, yet it is attributed to the attempt that ran
        # the engine (execution evidence), never treated as restored.
        self.assertEqual((pe['state'], pe['attribution']['producer_attempt_id']), ('rejected_recomputed', a2))
        same = pe['record']['supersedes']['identical_files']
        self.assertIn(f'segmentations/{UID}.nii.gz', same)
        self.assertIn(f'native/{UID}.mha', same)
        self.assertEqual(pe['record']['execution']['primary']['ok'], True)

    def test_payload_corruption_in_transfer(self):
        self.complete_run()
        r = self.ok(self.attempt(faults=[{'op': 'download', 'match': 'seg/1.2.3.4.5/impact_seg.tar', 'action': 'corrupt'}]))
        self.assertIn('primary checkpoint REJECTED', r['log'])
        self.assertRegex(r['log'], r'(md5|crc32c|size) .* != expected')
        self.assertEqual(self.unit_ev(r)['state'], 'rejected_recomputed')

    def test_failed_upload_retried_at_the_next_save_point(self):
        r = self.ok(self.attempt(faults=[{'op': 'upload', 'match': 'seg/1.2.3.4.5/impact_seg.tar', 'action': 'error'}]))
        self.assertIn('primary checkpoint save FAILED: RuntimeError: injected upload failure', r['log'])
        pe = self.unit_ev(r)                       # saved after the uncertainty run, still by its producer
        self.assertTrue(pe['attribution']['attributed'])
        saves = [(e['unit'], e['ok']) for e in r['prov']['checkpoint_evidence']['journal']['events'] if e['event'] == 'save']
        self.assertEqual(saves, [('primary', False), ('primary', True), ('auxiliary', True)])

    def test_failed_upload_recorded_and_not_attributed(self):
        r = self.ok(self.attempt(faults=[{'op': 'upload', 'match': 'seg/1.2.3.4.5/impact_seg.tar', 'action': 'error',
                                          'times': 5}]))
        self.assertIn('primary checkpoint save FAILED: RuntimeError: injected upload failure', r['log'])
        self.assertIn('no stored primary unit for this primary: auxiliary unit not saved', r['log'])
        self.assertIsNone(self.head())
        self.assertIsNone(self.head(unit='auxiliary'))
        pe = self.unit_ev(r)
        self.assertFalse(pe['attribution']['attributed'])
        ev = r['prov']['checkpoint_evidence']
        fails = [e for e in ev['journal']['events'] if e['event'] == 'save' and not e['ok']]
        self.assertEqual(len(fails), 2)                         # both save points (pending, complete)
        self.assertEqual(ev['helper_stats']['errors'], 2)
        self.assertEqual(r['prov']['uncertainty']['states']['complete'], [UID])   # delivery unaffected

    def test_failed_readback_recorded_then_retried(self):
        r = self.ok(self.attempt(faults=[{'op': 'download', 'match': 'seg/1.2.3.4.5/impact_seg.tar', 'action': 'error'}]))
        self.assertIn('read-back FAILED', r['log'])
        pe = self.unit_ev(r)
        self.assertFalse(pe['read_back']['first']['ok'])
        self.assertTrue(pe['read_back']['ok'])
        self.assertTrue(pe['attribution']['attributed'])
        self.assertEqual(r['prov']['checkpoint_evidence']['stats']['readback_failures'], 1)

    def test_generation_mismatch_not_attributed(self):
        r = self.ok(self.attempt(faults=[{'op': 'upload', 'match': 'seg/1.2.3.4.5/impact_seg.tar',
                                          'action': 'overwrite_after'}]))
        pe = self.unit_ev(r)
        self.assertFalse(pe['attribution']['attributed'])
        self.assertTrue(any('live generation' in e for e in pe['attribution']['errors']))
        self.assertIsNone(pe['attribution']['producer_attempt_id'])
        self.assertNotEqual(pe['generation_listed'], pe['generation'])

    def test_generation_replaced_between_listing_and_download(self):
        self.complete_run()
        r = self.ok(self.attempt(faults=[{'op': 'download', 'match': 'seg/1.2.3.4.5/impact_seg.tar',
                                          'action': 'drop_generation'}]))
        self.assertIn('NotFound', r['log'])
        self.assertEqual(self.unit_ev(r)['state'], 'rejected_recomputed')

    def test_listing_failure_recomputes_everything(self):
        self.complete_run()
        r = self.ok(self.attempt(faults=[{'op': 'list', 'match': 'seg/', 'action': 'error'}]))
        self.assertIn('checkpoint listing failed, nothing restored', r['log'])
        self.assertEqual(self.kinds(r), ['coverage', 'primary', 'uncertainty'])

    def test_foreign_objects_and_unsafe_members_isolated(self):
        self.complete_run()
        self.store.put(f'{ROOT}/seg/9.9.9/impact_seg.tar.lz4', b'x')
        self.store.put(f'{ROOT}/seg/{UID}/other_model.tar.lz4', b'x')

        def evil(d):
            (d.parent / 'evil.txt').write_text('outside the unit folder')
        self.rewrite_unit(evil, unit='auxiliary')
        r = self.ok(self.attempt())
        iso = {i['object']: i['reasons'] for i in r['prov']['checkpoint_evidence']['isolated']}
        self.assertIn('not a checkpoint unit of this batch', iso['seg/9.9.9/impact_seg.tar.lz4'][0])
        self.assertIn('not a checkpoint unit of this batch', iso[f'seg/{UID}/other_model.tar.lz4'][0])
        self.assertIn('unsafe or foreign archive member', iso[f'seg/{UID}/impact_seg_uncertainty.tar.lz4'][0])
        self.assertEqual(self.kinds(r), ['uncertainty'])

    def test_multi_series_three_attempts(self):
        """B3-like: A1 finishes s1 and s2's primary, then is preempted in s2's uncertainty; A2 recovers s2's
        uncertainty and is preempted in s3's; A3 finishes. Every unit names the attempt that ran its engine call."""
        s = ('1.2.3.1', '1.2.3.2', '1.2.3.3')
        self.assertEqual(self.attempt(series=s, inject_uid={s[1]: {'uncertainty': 'interrupt'}})['status'], 'preempted')
        self.assertEqual(self.attempt(series=s, inject_uid={s[2]: {'uncertainty': 'interrupt'}})['status'], 'preempted')
        r = self.ok(self.attempt(series=s))
        a1, a2, a3 = [a['id'] for a in sorted(self.ledger(), key=lambda x: x['start_epoch'])]
        want = {s[0]: ((a1, 'restored_validated'), (a1, 'restored_validated')),
                s[1]: ((a1, 'restored_validated'), (a2, 'restored_validated')),
                s[2]: ((a2, 'restored_validated'), (a3, 'computed'))}
        for uid, ((pp, ps), (ap, as_)) in want.items():
            pe, ae = self.unit_ev(r, uid), self.unit_ev(r, uid, 'auxiliary')
            self.assertEqual((pe['attribution']['producer_attempt_id'], pe['state']), (pp, ps), uid)
            self.assertEqual((ae['attribution']['producer_attempt_id'], ae['state']), (ap, as_), uid)
        self.assertEqual([c['kind'] for c in r['engine_calls']], ['uncertainty'])
        self.assertEqual(len(r['prov']['checkpoint_evidence']['attempt_journals']), 2)
        self.assertEqual(r['prov']['checkpoint_restored_series'], [s[0], s[1]])

    # ------------------------------------------------------------------------------------------------ GPU, off
    def test_gpu_memory_in_provenance_with_phases(self):
        r = self.complete_run()
        g = r['prov']['gpu_memory']
        self.assertEqual((g['status'], g['peak_kind'], g['gpus'][0]['name']), ('stopped', 'sampled', 'Tesla T4'))
        self.assertGreaterEqual(g['sample_count'], 1)
        self.assertEqual(len(g['samples']), g['sample_count'])
        labels = g['phases_all']
        for k in ('coverage', 'primary', 'uncertainty'):
            self.assertIn(f'{UID}/{k}', labels)

    def test_gpu_sampler_absent_or_failing_never_affects_the_run(self):
        r = self.ok(self.attempt(nvidia_smi='absent'))
        self.assertEqual(r['prov']['gpu_memory']['status'], 'unavailable')
        self.assertEqual(r['prov']['uncertainty']['states']['complete'], [UID])
        r = self.ok(self.attempt(nvidia_smi='fail_after:1'))
        self.assertEqual(r['prov']['gpu_memory']['status'], 'stopped')
        self.assertFalse(r['gpu_alive_after'])

    def test_checkpointing_off(self):
        r = self.ok(self.attempt(ckpt=False))
        ev = r['prov']['checkpoint_evidence']
        self.assertFalse(ev['enabled'])
        self.assertEqual(ev['units'][UID]['primary']['state'], 'computed')
        self.assertIn('[unit] checkpointing off', r['log'])
        self.assertTrue(r['prov']['checkpoint_reuse_disabled'])


if __name__ == '__main__':
    unittest.main()
