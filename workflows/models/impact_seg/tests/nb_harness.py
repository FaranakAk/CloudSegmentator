"""Runs one attempt of the IMPACT-Seg nb2 notebook in this process, cell by cell, the way papermill does (parameters
injected after the 'parameters' cell, one shared namespace), inside the built image (/opt/impact_seg). Only these are
replaced: the engine (tests/_synthetic.FakeEngine: no model, no GPU), its CUDA gate and install check, GCS
(tests/fake_gcs.py) and, through PATH, nvidia-smi. Everything else is the notebook, the shared helpers fetched next
to it and the image's own modules, build record, label map and SNOMED bundle.

    python3 nb_harness.py <config.json>
config: notebook, workdir, home (/opt/impact_seg), store (fake GCS folder or null), params {}, series [uids] or
        boundary_a (a converted_nifti.tar.lz4 to copy),
        inject {variant: how} (every series) or inject_uid {uid: {variant: how}}, nvidia_smi ok|absent|fail_after:N,
        helpers_dir (where segmentator_checkpoint.py / segmentator_mri.py are copied from), result (JSON path).
Exit 0 = notebook completed, 1 = it raised, 3 = interrupted (Preempted).
"""
from __future__ import annotations

import contextlib
import io
import json
import os
import shutil
import subprocess
import sys
import threading
import traceback
from pathlib import Path

cfg = json.loads(Path(sys.argv[1]).read_text())
HOME = Path(cfg.get('home', '/opt/impact_seg'))
TESTS = Path(__file__).resolve().parent
work = Path(cfg['workdir'])
work.mkdir(parents=True, exist_ok=True)
result = {'status': None}

# The image's modules first (the notebook imports them from HOME), then the test helpers.
for p in (str(HOME / 'vendor'), str(HOME)):
    sys.path.insert(0, p)
import impact_seg_common as C  # noqa: E402
import impact_seg_nb2 as M  # noqa: E402

sys.path.append(str(TESTS))
import fake_gcs  # noqa: E402
from _synthetic import FakeEngine, Preempted, write_image  # noqa: E402

if cfg.get('store'):
    fake_gcs.install(cfg['store'])

RealEngine = M.Engine


class HarnessEngine(FakeEngine):
    def __init__(self):
        M.Engine = RealEngine                    # FakeEngine borrows the real paths (launcher, restore, manifest)
        try:
            super().__init__({})
        finally:
            M.Engine = engine_factory
        self.launcher = HOME / 'impact_seg_launcher.py'
        self.restore_module = HOME / 'impact_seg_restore.py'
        self.manifest = HOME / 'weights' / 'snapshot_sha256.txt'

    def _select(self, nii):
        uid = Path(nii).name[:-len('.nii.gz')]
        self.inject = dict(cfg.get('inject') or {}, **((cfg.get('inject_uid') or {}).get(uid) or {}))

    def coverage(self, nii, *a, **k):
        self._select(nii)
        return super().coverage(nii, *a, **k)

    def run(self, variant, nii, *a, **k):
        self._select(nii)
        return super().run(variant, nii, *a, **k)

    def run_uncertainty(self, nii, *a, **k):
        self._select(nii)
        return super().run_uncertainty(nii, *a, **k)

    def verify_install(self, record):
        rec = {'distributions': dict(C.INFERENCE_DISTRIBUTIONS), 'note': 'test harness (FakeEngine)'}
        Path(record).write_text(json.dumps(rec))
        return rec

    def cuda_gate(self, record):
        rec = {'cuda_gate': {'status': 'OK', 'evidence': {'device_name': 'FAKE (no GPU: test harness)',
                                                          'capability': 'n/a', 'torch': 'n/a',
                                                          'torch_cuda_runtime': 'n/a', 'nvidia_smi': {}}}}
        Path(record).write_text(json.dumps(rec))
        return rec


def engine_factory(*a, **k):
    return HarnessEngine()


M.Engine = engine_factory

# nvidia-smi on PATH (the image has none without a GPU)
mode = cfg.get('nvidia_smi', 'ok')
bindir = work / 'bin'
shutil.rmtree(bindir, ignore_errors=True)
if mode != 'absent':
    bindir.mkdir()
    (bindir / 'nvidia-smi').write_text(f'''#!/usr/bin/env python3
import sys
from pathlib import Path
c = Path({str(work / 'nvsmi_count')!r})
n = int(c.read_text()) if c.exists() else 0
c.write_text(str(n + 1))
mode = {mode!r}
if mode.startswith('fail_after:') and n >= int(mode.split(':')[1]):
    sys.stderr.write('NVML: injected failure\\n'); sys.exit(9)
print(f"0, GPU-00000000-0000-0000-0000-000000000000, Tesla T4, 15360, {{300 + (n * 37) % 9000}}")
''')
    (bindir / 'nvidia-smi').chmod(0o755)
    os.environ['PATH'] = f'{bindir}:{os.environ["PATH"]}'
else:
    os.environ['PATH'] = ':'.join(p for p in os.environ['PATH'].split(':') if not (Path(p) / 'nvidia-smi').exists())

# Boundary-A archive (as nb1 leaves it) and the files the WDL fetches next to the notebook
os.chdir(work)
if cfg.get('boundary_a'):                     # the same bytes in every attempt (nb1 restores its bundle on a retry)
    shutil.copy(cfg['boundary_a'], 'converted_nifti.tar.lz4')
if not Path('converted_nifti.tar.lz4').exists():
    src = work / '_ba' / 'converted_nifti'
    for k, uid in enumerate(cfg['series']):
        write_image(src / uid / f'{uid}.nii.gz', seed=k)
    subprocess.run(['bash', '-o', 'pipefail', '-c', f'tar -cf - -C {src.parent} converted_nifti | '
                    'lz4 -q -f - converted_nifti.tar.lz4'], check=True)
for f in ('segmentator_checkpoint.py', 'segmentator_mri.py'):
    shutil.copy(Path(cfg['helpers_dir']) / f, work / f)

nb = json.loads(Path(cfg['notebook']).read_text(encoding='utf-8'))
cells = [c for c in nb['cells'] if c['cell_type'] == 'code']
params = dict(cfg.get('params') or {})
params.setdefault('impact_seg_home', str(HOME))
ns = {'__name__': '__main__'}
log = io.StringIO()


class Tee(io.TextIOBase):
    def write(self, s):
        log.write(s)
        return sys.__stdout__.write(s)


rc = 0
try:
    with contextlib.redirect_stdout(Tee()):
        for i, c in enumerate(cells):
            exec(compile(''.join(c['source']), f'<cell {i}>', 'exec'), ns)
            if 'parameters' in c['metadata'].get('tags', []):
                exec(compile('\n'.join(f'{k} = {v!r}' for k, v in params.items()), '<injected-parameters>', 'exec'), ns)
    result['status'] = 'completed'
except Preempted as exc:
    rc, result['status'], result['error'] = 3, 'preempted', str(exc)
except BaseException as exc:  # noqa: BLE001
    rc, result['status'], result['error'] = 1, 'raised', traceback.format_exc()[-3000:]

gpu = ns.get('GPU')
result.update(nb2_module=M.__file__, common_module=C.__file__,
              gpu_alive_after=bool(gpu is not None and gpu.alive), gpu_status=getattr(gpu, 'status', None),
              threads=[t.name for t in threading.enumerate() if t is not threading.main_thread()],
              units_stats=getattr(ns.get('UNITS'), 'stats', None),
              engine_calls=[{k: c.get(k) for k in ('uid', 'kind', 'ok')} for c in getattr(ns.get('ENGINE_REC'), 'calls', [])])
(work / 'nb2.log').write_text(log.getvalue())
Path(cfg['result']).write_text(json.dumps(result, indent=1, default=str))
sys.exit(rc)
