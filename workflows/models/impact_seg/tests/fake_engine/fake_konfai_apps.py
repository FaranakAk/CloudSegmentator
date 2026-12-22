"""Stand-in for `python -m konfai_apps infer ...` in the launcher tests: writes the records KonfAI 1.9.0 writes
(Output.mha on the input grid, Weights.json, Plan.json, the effective Prediction.yml, konfai-run.json, workspace app
files) without a model. FAKE_ENGINE_MODE selects a failure: ok | oom | replan | suppressed | cpu | sleep | config.
FAKE_ENGINE_RECORDS = the validated research tree (C01 effective Prediction.yml and the snapshot app files).
With -uncertainty: InferenceStack.mha (5 channels, uint8, on KonfAI's real model grid of the input) and the vote
Output.mha; FAKE_ENGINE_UNC_YML = the official uncertainty Prediction.yml (Linux, local-r2). Extra failure modes:
stack_channels4 | stack_uint16 | stack_shape | stack_origin | stack_suppressed | weights_order | unc_config |
missing_stack."""
import json
import os
import shutil
import sys
import time
from pathlib import Path

import numpy as np
import SimpleITK as sitk

FOLD = {'fold1': '737150d804b38dd59258214d7a19de42f77b2c51c01dd6c5fcfae596aac264e5',
        'fold2': 'f9db007049bddb64fd74f7885f52ebcc58a258578b80390bf040352ed0e02b08',
        'fold3': 'ec6b8ef7dc79f6fc714391b55570c22a6acbfe8f0c004594a1a98b951e2fee78',
        'fold4': '691f6cf3207cb13b66ab849b7c5484bbfe0401e6bdca6993040f83e39492c847',
        'fold5': 'f1d6527ab88ce4ffa1062ecfe9b0588ef30579e9c4a4eaa87e8303dbe7cd9118'}


def main(argv):
    mode = os.environ.get('FAKE_ENGINE_MODE', 'ok')
    root = Path(os.environ['FAKE_ENGINE_RECORDS'])
    a = dict(zip(argv, argv[1:]))
    app, inp, out, tmp = argv[1], Path(a['-i']), Path(a['-o']), Path(a['--tmp_dir'])
    fold = a.get('--ensemble_models', '').replace('.safetensors', '')
    unc = '-uncertainty' in argv
    if mode == 'sleep':
        time.sleep(600)
    if mode == 'oom':
        sys.stderr.write('torch.OutOfMemoryError: CUDA out of memory. Tried to allocate 2.00 GiB\n')
        return 1
    print('[KonfAI] Running on cpu' if mode == 'cpu' else '[KonfAI] Running on cuda:0')
    if not fold:
        print('[KonfAI] VRAM: the 5 checkpoints stay on the device.')
    snap = root / 'models/impactseg/hf_21c630b7/hub/models--HCedric--IMPACTSeg/snapshots/' \
                  '21c630b7987c70fac1bd5dd4613f5b3bab56a3d8/fine-3d'
    eff = root / 'results/C01/impactseg_21c630b7_fine3d_ens5mean_run01/output/ImpactSeg-fine-3d/Prediction.yml'
    if unc:
        eff = Path(os.environ['FAKE_ENGINE_UNC_YML'])
    tmp.mkdir(parents=True)
    for f in ('app.json', 'model.py', 'fusion.py', 'Evaluation.yml', 'Uncertainty.yml'):
        shutil.copyfile(snap / f, tmp / f)
    t = out / 'ImpactSeg-fine-3d'
    (t / 'Output' / 'P000').mkdir(parents=True)
    text = eff.read_bytes()
    if mode == 'config':
        text = text.replace(b'reduction: Mean', b'reduction: Median')
    if mode == 'unc_config':
        text = text.replace(b'mode: Seg', b'mode: Prob')
    (t / 'Prediction.yml').write_bytes(text)
    shutil.copyfile(t / 'Prediction.yml', tmp / 'Prediction.yml')
    plan = {'rank': 0, 'mode': 'tile', 'resample_voxels': None, 'patch_size': None, 'batch': 1,
            'out_of_memory_restarts': 1 if mode == 'replan' else 0}
    (t / 'Plan.json').write_text(json.dumps(plan))
    w = [FOLD[fold]] if fold else list(FOLD.values())
    if mode == 'weights_order':
        w = w[1:] + w[:1]
    (t / 'Weights.json').write_text(json.dumps(w))
    (out / 'konfai-run.json').write_text(json.dumps({'app': app, 'revision': app.split('@')[1].split(':')[0],
                                                     'preset': None, 'set': []}))
    (t / 'log_0.txt').write_text('fake engine\n')
    img = sitk.ReadImage(str(inp))
    lab = np.zeros(img.GetSize()[::-1], np.uint8)
    lab[1:-1, 2:-2, 2:-2] = 5
    if mode == 'suppressed':
        lab[2, 3, 3] = 115
    o = sitk.GetImageFromArray(lab)
    o.CopyInformation(img)
    sitk.WriteImage(o, str(t / 'Output' / 'P000' / 'Output.mha'), False)
    if unc and mode == 'replay':
        # Recorded official -uncertainty run (C01, local-r2): its own stack, vote and records, unchanged.
        rep = Path(os.environ['FAKE_ENGINE_REPLAY'])
        for f in ('InferenceStack.mha', 'Output.mha'):
            shutil.copyfile(rep / f, t / 'Output' / 'P000' / f)
        for f in ('Prediction.yml', 'Plan.json', 'Weights.json'):
            shutil.copyfile(rep / f, t / f)
        shutil.copyfile(t / 'Prediction.yml', tmp / 'Prediction.yml')
        shutil.copyfile(rep / 'konfai-run.json', out / 'konfai-run.json')
    elif unc and mode != 'missing_stack':
        write_stack(inp, t / 'Output' / 'P000' / 'InferenceStack.mha', mode)
    return 0


def write_stack(inp, path, mode):
    import impact_seg_restore as R
    g = R.model_grid(inp)
    n = 4 if mode == 'stack_channels4' else 5
    size = list(g['size_xyz'])
    if mode == 'stack_shape':
        size[0] += 1
    z, y, x = np.indices(size[::-1])
    chans = []
    for k in range(n):
        lab = np.zeros(size[::-1], np.uint8)
        lab[2:-2, 2:-2, 2:-2] = 5
        lab[((x + k) % 11 == 0) & (lab > 0)] = 6
        if mode == 'stack_suppressed' and k == 3:
            lab[3, 3, 3] = 116
        chans.append(lab)
    arr = np.stack(chans, -1).astype(np.uint16 if mode == 'stack_uint16' else np.uint8)
    img = sitk.GetImageFromArray(arr, isVector=True)
    img.SetSpacing(g['spacing_xyz'])
    origin = list(g['origin_lps'])
    if mode == 'stack_origin':
        origin[2] += 3.0
    img.SetOrigin(origin)
    img.SetDirection(g['direction'])
    img.SetMetaData('konfai_members', str(n))
    sitk.WriteImage(img, str(path), False)


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
