"""Restoration of the official IMPACT-Seg uncertainty stack to the input grid (inference venv: KonfAI 1.9.0, torch,
SimpleITK). Imported by the launcher's run-uncertainty; never runs the model.

`konfai-apps infer ... -uncertainty` writes InferenceStack.mha: uint8, one component per checkpoint (Weights.json
order), on the model grid (Canonical RAS, then Resample 1.5/1.5/2.0 align extent). Each channel is brought back to the
input grid with KonfAI's own inverse transforms, the ones the engine applies to its primary output: Resample.inverse
then Canonical.inverse, with fresh forward attributes per channel (inverse() consumes them). This is the validated
research restoration (unc_restore.py): on C01 the five restored channels equal the five standalone single-fold outputs
voxel for voxel.
"""
from __future__ import annotations

import hashlib
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))
import impact_seg_common as C  # noqa: E402

GEOMETRY_TOL = 1e-4      # stack header vs the model grid of KonfAI's forward transforms (mm / direction cosine)
METHOD = ('konfai 1.9.0 Resample(1.5,1.5,2.0, align=extent, fill=0, precision=exact).inverse then '
          'Canonical(RAS).inverse, fresh forward attributes per channel; uint8 cast; input-grid header')


def _transforms():
    from konfai.data.transform.resample import Resample
    from konfai.data.transform.shape import Canonical
    return (Canonical(inverse=True),
            Resample(spacing=list(C.MODEL_SPACING), align='extent', inverse=True, fill=0.0, precision='exact'))


def _forward(nii):
    """(model-grid tensor [1,z,y,x], attributes, transforms) from KonfAI's forward Canonical + Resample on zeros."""
    import torch
    from konfai.utils.dataset.attribute import get_infos
    size, attr = get_infos(str(nii))
    can, res = _transforms()
    z = res('Volume', can('Volume', torch.zeros((1, *size[1:]), dtype=torch.float32), attr), attr)
    return z, attr, (can, res)


def _last(attr, key):
    """Value of the highest-indexed <key>_<n> attribute (the geometry after the last forward transform)."""
    import numpy as np
    idx = [int(m.group(1)) for k in attr.keys() for m in [re.fullmatch(rf'{key}_(\d+)', k)] if m]
    if not idx:
        raise RuntimeError(f'KonfAI attributes hold no {key}_<n>')
    return [float(v) for v in np.asarray(attr.get_np_array(f'{key}_{max(idx)}'), dtype=np.float64).ravel()]


def model_grid(nii):
    """Model grid of the engine for this input: size, spacing, origin, direction (ITK / LPS)."""
    z, attr, _ = _forward(nii)
    return {'size_xyz': [int(n) for n in z.shape[1:]][::-1], 'spacing_xyz': _last(attr, 'Spacing'),
            'origin_lps': _last(attr, 'Origin'), 'direction': _last(attr, 'Direction')}


def konfai_sources():
    """{relative path: sha256} of the installed KonfAI files the restoration depends on."""
    import konfai
    base = Path(konfai.__file__).resolve().parent
    return {rel: (hashlib.sha256((base / rel).read_bytes()).hexdigest() if (base / rel).is_file() else None)
            for rel in C.KONFAI_RESTORE_SOURCES_SHA256}


def konfai_source_errors(got):
    return [f'konfai/{rel}: sha256 {got.get(rel)} != pinned {sha}'
            for rel, sha in C.KONFAI_RESTORE_SOURCES_SHA256.items() if got.get(rel) != sha]


def stack_errors(stack, grid, members=len(C.FOLDS)):
    """(errors, info) for the InferenceStack image against the expected model grid: component count, voxel type,
    size, spacing, origin, direction, the member count KonfAI records, and label values (supported IDs only; the
    suppressed IDs must be absent)."""
    import numpy as np
    import SimpleITK as sitk
    errs = []
    info = {'size_xyz': list(stack.GetSize()), 'components': stack.GetNumberOfComponentsPerPixel(),
            'pixel_type': stack.GetPixelIDTypeAsString(), 'spacing_xyz': list(stack.GetSpacing()),
            'origin_lps': list(stack.GetOrigin()), 'direction': list(stack.GetDirection()),
            'konfai_members': stack.GetMetaData('konfai_members') if stack.HasMetaDataKey('konfai_members') else None}
    if info['components'] != members:
        errs.append(f"stack has {info['components']} channels, expected {members}")
    if stack.GetPixelID() not in (sitk.sitkVectorUInt8, sitk.sitkUInt8) or \
            (members > 1 and stack.GetPixelID() != sitk.sitkVectorUInt8):
        errs.append(f"stack voxel type {info['pixel_type']}, expected vector of 8-bit unsigned integer")
    if info['size_xyz'] != list(grid['size_xyz']):
        errs.append(f"stack size {info['size_xyz']} != model grid {grid['size_xyz']}")
    for what in ('spacing_xyz', 'origin_lps', 'direction'):
        if len(info[what]) != len(grid[what]) or not np.allclose(info[what], grid[what], atol=GEOMETRY_TOL, rtol=0):
            errs.append(f'stack {what} {info[what]} differs from the model grid {grid[what]}')
    if info['konfai_members'] is None or info['konfai_members'].strip() != str(members):
        errs.append(f"stack records konfai_members {info['konfai_members']!r}, expected {members}")
    if not errs:
        arr = sitk.GetArrayViewFromImage(stack)
        vals = np.unique(arr).tolist()
        errs += [f'stack: {e}' for e in C.label_value_errors(vals)]
        info['labels_present'] = [int(v) for v in vals if v]
    return errs, info


def restore(nii, stack_mha, out_dir):
    """Restore every channel of stack_mha to the input grid of nii; writes <out_dir>/foldK.mha (uncompressed MHA,
    uint8, the input header). Returns the record (grid, stack checks, per-channel results). Raises on any error."""
    import numpy as np
    import SimpleITK as sitk
    import torch
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=False)
    grid = model_grid(nii)
    stack = sitk.ReadImage(str(stack_mha))
    errs, info = stack_errors(stack, grid)
    rec = {'model_grid': grid, 'stack': info, 'stack_errors': errs, 'method': METHOD,
           'restore_module_sha256': C.sha256_file(__file__), 'konfai_sources_sha256': konfai_sources()}
    errs = errs + konfai_source_errors(rec['konfai_sources_sha256'])
    if errs:
        raise RuntimeError('; '.join(errs))
    arr = sitk.GetArrayFromImage(stack)                  # [z, y, x, channel]
    ref = sitk.ReadImage(str(nii))
    channels = []
    for k, fold in enumerate(C.FOLDS):
        z, attr, (can, res) = _forward(nii)              # fresh attributes: inverse() consumes them
        x = torch.from_numpy(np.ascontiguousarray(arr[..., k]))[None]
        if tuple(x.shape) != tuple(z.shape):
            raise RuntimeError(f'channel {k}: shape {tuple(x.shape)} != model grid {tuple(z.shape)}')
        back = can.inverse('Volume', res.inverse('Volume', x, attr), attr)[0].numpy()
        if back.shape != tuple(ref.GetSize())[::-1]:
            raise RuntimeError(f'channel {k}: restored shape {back.shape} != input {tuple(ref.GetSize())[::-1]}')
        if back.min() < 0 or back.max() > 255:
            raise RuntimeError(f'channel {k}: restored values outside uint8')
        lab = back.astype(np.uint8)
        if not np.array_equal(lab, back):
            raise RuntimeError(f'channel {k}: restored values are not integral labels')
        vals = np.unique(lab).tolist()
        e = C.label_value_errors(vals)
        if e:
            raise RuntimeError(f'channel {k}: ' + '; '.join(e))
        img = sitk.GetImageFromArray(lab)
        img.CopyInformation(ref)
        path = out_dir / f'{fold}.mha'
        sitk.WriteImage(img, str(path), False)
        channels.append({'channel': k, 'fold': fold, 'checkpoint_sha256': C.FOLD_SHA256[fold], 'file': path.name,
                         'sha256': C.sha256_file(path), 'labels_present': [int(v) for v in vals if v],
                         'labelled_voxels': int((lab > 0).sum())})
    rec['channels'] = channels
    return rec
