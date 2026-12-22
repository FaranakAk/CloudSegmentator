"""IMPACT-Seg constants and helpers shared by the launcher, the derivation step and nb2 (standard library only).

Everything here is pinned to the validated research configuration (IMPACT-Seg on KonfAI 1.9.0, HF snapshot
HCedric/IMPACTSeg@21c630b7, app fine-3d, official ensemble = probability mean of the five folds). Changing any value
changes what the image computes and must be re-validated.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

MODEL_ID = 'impact_seg'                      # Boundary-B directory, label_map model/model_id, SeriesNumber slot 18
ENGINE_NAME = 'IMPACT-Seg'                   # nb3: SegmentAlgorithmName / SeriesDescription
ENGINE_VERSION = '1.9.0'                     # impact-seg-konfai == konfai == konfai-apps == 1.9.0

HF_REPO = 'HCedric/IMPACTSeg'
REVISION = '21c630b7987c70fac1bd5dd4613f5b3bab56a3d8'
APP_NAME = 'fine-3d'
APP_REF = f'{HF_REPO}@{REVISION}:{APP_NAME}'
TRAIN_NAME = 'ImpactSeg-fine-3d'             # KonfAI output folder name (Predictor.train_name)
HF_CACHE_DIR = 'models--HCedric--IMPACTSeg'  # under $HF_HOME/hub

FOLDS = ('fold1', 'fold2', 'fold3', 'fold4', 'fold5')
FOLD_SHA256 = {
    'fold1': '737150d804b38dd59258214d7a19de42f77b2c51c01dd6c5fcfae596aac264e5',
    'fold2': 'f9db007049bddb64fd74f7885f52ebcc58a258578b80390bf040352ed0e02b08',
    'fold3': 'ec6b8ef7dc79f6fc714391b55570c22a6acbfe8f0c004594a1a98b951e2fee78',
    'fold4': '691f6cf3207cb13b66ab849b7c5484bbfe0401e6bdca6993040f83e39492c847',
    'fold5': 'f1d6527ab88ce4ffa1062ecfe9b0588ef30579e9c4a4eaa87e8303dbe7cd9118',
}
VARIANTS = ('ens5mean',) + FOLDS             # ens5mean = the official app call (no --ensemble_models)


def expected_weights_order(variant):
    """Weights.json the engine must record for a variant (ordered checkpoint SHA-256 list)."""
    if variant == 'ens5mean':
        return [FOLD_SHA256[f] for f in FOLDS]
    if variant in FOLD_SHA256:
        return [FOLD_SHA256[variant]]
    raise ValueError(f'unknown variant {variant!r}')


def variant_args(variant):
    """Extra konfai-apps arguments (identical to the research runner, ims_common.variant_args)."""
    if variant == 'ens5mean':
        return []
    if variant in FOLD_SHA256:
        return ['--ensemble_models', f'{variant}.safetensors']
    raise ValueError(f'unknown variant {variant!r}')


# Labels: app.json terminology holds 126 IDs in 1..131; the model has 132 output channels and the official
# configuration suppresses 115, 116, 127, 128, 129 (ignore_classes), which are absent from the terminology.
SUPPRESSED_IDS = (115, 116, 127, 128, 129)
SUPPORTED_IDS = tuple(i for i in range(1, 132) if i not in SUPPRESSED_IDS)
LABEL_MAP_SHA256 = 'b6971ab9acb0dff137c824cf838f84448fe773a35a6599f7bed509d9341eb09b'   # canonical {str(id): name}

# Effective configuration written by KonfAI (output/<TRAIN_NAME>/Prediction.yml) for every non-uncertainty run of
# this app, ens5mean and single folds alike (identical in all 115 validated research runs). Compared after
# CRLF -> LF normalization (records written on Windows carry CRLF).
EFFECTIVE_PREDICTION_LF_SHA256 = 'c47d0f09060f5ab839cd2a1fd575fcbf2cb6f165c031fca2e06a68240d1dca2e'
# Plan.json of an unaltered run: tile mode, no OOM re-plan, no coarsened resample, no shrunk patch, batch 1.
EXPECTED_PLAN = {'rank': 0, 'mode': 'tile', 'resample_voxels': None, 'patch_size': None, 'batch': 1,
                 'out_of_memory_restarts': 0}
MODEL_SPACING = (1.5, 1.5, 2.0)              # Resample (align extent) in the effective configuration
PATCH_SIZE = (128, 128, 128)
PATCH_OVERLAP = 0.5
RESIDENCY_LINE = '[KonfAI] VRAM: the 5 checkpoints stay on the device.'

# Exact distributions of the validated inference environment (impactseg-k190-cu126; Linux adds torch's own
# nvidia-* / triton requirements, recorded by the lock, and drops colorama, a Windows-only requirement).
INFERENCE_DISTRIBUTIONS = {'impact-seg-konfai': '1.9.0', 'konfai': '1.9.0', 'konfai-apps': '1.9.0',
                           'torch': '2.14.0+cu126', 'numpy': '2.5.5', 'simpleitk': '2.5.8',
                           'safetensors': '0.8.0', 'huggingface-hub': '2.5.0'}

# Optional within-model uncertainty (auxiliary; never the primary segmentation, never converted by nb3):
#   none   default: no auxiliary work
#   stack  one separate official `konfai-apps infer ... -uncertainty` run; its five-channel InferenceStack (one channel
#          per checkpoint, model grid) restored to the input grid with KonfAI's own inverse transforms
#   folds  validation reference: five standalone single-fold runs (--ensemble_models foldK.safetensors). Chosen only
#          explicitly; never a fallback after a 'stack' failure.
UNCERTAINTY_MODES = ('none', 'stack', 'folds')
UNCERTAINTY_METHODS = {'stack': 'official_uncertainty_stack', 'folds': 'standalone_folds'}
UNCERTAINTY_STATES = ('disabled', 'pending', 'complete', 'failed')

# Effective configuration KonfAI writes for the official `-uncertainty` call of this app (Linux, local-r2, C01):
# combine/reduction Concat, InferenceStack (mode Seg) then uint8, the same patching, resampling and ignore_classes.
EFFECTIVE_UNCERTAINTY_LF_SHA256 = '4eb4be282dfafc8dd94f3654517e1c4ffc2422d52a93ea80bcb667eed80f17b4'
# KonfAI 1.9.0 sources the restoration runs (Canonical / Resample inverse and the attribute reader), as installed from
# the hashed lock. A different file means a different restoration and is refused.
KONFAI_RESTORE_SOURCES_SHA256 = {
    'data/transform/resample.py': '1bfa65360abda4b7c5f8c12cdfd0f13cdf782f78b216ceae579669b5355ef1ac',
    'data/transform/shape.py': '2c78487ca7ada71cc4d170c33d9a875d1ed4d7399a87ad1d218a93855454c5bf',
    'utils/dataset/attribute.py': '71fb94a694772f937cf89fef9ce30d7c3d9e9bea51fa95be13790aca45836d07',
}
# Common retained fold-mask convention (relative to <uid>/impact_seg/uncertainty/): fold_<k> = stack channel k =
# checkpoint fold<k+1>.safetensors (Weights.json position k). Downstream analysis keeps the validated scientific
# member names fold1..fold5 in this same order.
FOLD_OUTPUT = {f: f'folds/fold_{k}.nii.gz' for k, f in enumerate(FOLDS)}
FOLD_CHECKPOINT_NAME = {f: f'{f}.safetensors' for f in FOLDS}


def fold_mapping():
    """The explicit fold mapping recorded with every auxiliary output."""
    return [{'output': FOLD_OUTPUT[f], 'channel': k, 'checkpoint': FOLD_CHECKPOINT_NAME[f],
             'checkpoint_sha256': FOLD_SHA256[f], 'member': f} for k, f in enumerate(FOLDS)]


STACK_FILE = 'InferenceStack.mha'            # uint8, one component per checkpoint, model grid (temporary)
VOTE_FILE = 'Output.mha'                     # official vote of the stack, input grid (temporary)

SCHEMA_RUN = 'cloudsegmentator.impact_seg_run/1'
SCHEMA_UNCERTAINTY_RUN = 'cloudsegmentator.impact_seg_uncertainty_run/1'
SCHEMA_COVERAGE = 'cloudsegmentator.impact_seg_coverage/1'
SCHEMA_UNCERTAINTY = 'cloudsegmentator.impact_seg_uncertainty/1'          # fold-agreement summary (impact_seg_derive)
SCHEMA_UNCERTAINTY_STATUS = 'cloudsegmentator.impact_seg_uncertainty_status/1'
SCHEMA_ANALYSIS = 'cloudsegmentator.impact_seg_fold_analysis/1'
SCHEMA_OUTPUT_RECORD = 'cloudsegmentator.impact_seg_output_record/2'
SCHEMA_GATE = 'cloudsegmentator.impact_seg_cuda_gate/1'
SCHEMA_IMAGE_BUILD = 'cloudsegmentator.impact_seg_image_build/2'

# Image build record: what the inference identity binds. Everything that can change a primary or auxiliary inference
# result (base image, Dockerfile, locks and installed packages of the inference and system environments, snapshot
# manifest, inference code, vendored geometry). Not bound: the 'analysis' section (downstream fold-agreement code and
# its environment) and the source provenance fields, so a change to downstream analysis alone does not invalidate an
# otherwise compatible inference result.
INFERENCE_BUILD_KEYS = ('schema', 'base_image', 'base_digest', 'dockerfile_sha256', 'locks_sha256',
                        'inference_distributions_sha256', 'snapshot_manifest_sha256', 'code_sha256', 'vendor_sha256')
INFERENCE_CODE = ('impact_seg_common.py', 'impact_seg_launcher.py', 'impact_seg_restore.py', 'impact_seg_nb2.py')
ANALYSIS_CODE = ('impact_seg_analysis.py', 'impact_seg_derive.py')


def inference_build_sha256(build):
    """SHA-256 of the inference-relevant part of image_build.json (None outside a built image)."""
    if not build:
        return None
    return canonical_sha256({k: build.get(k) for k in INFERENCE_BUILD_KEYS})

# Interpolation KonfAI applies to the input, chosen by the stored voxel type (konfai.data.sampling.LABEL_DTYPES).
NEAREST_STORAGE = ('uint8', 'int64', 'bool')


def sha256_file(path, chunk=1 << 22):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for b in iter(lambda: f.read(chunk), b''):
            h.update(b)
    return h.hexdigest()


def sha256_lf(path):
    """SHA-256 of a text record after CRLF -> LF normalization."""
    return hashlib.sha256(Path(path).read_bytes().replace(b'\r\n', b'\n')).hexdigest()


def canonical_sha256(obj):
    return hashlib.sha256(json.dumps(obj, sort_keys=True, separators=(',', ':'), ensure_ascii=False)
                          .encode('utf-8')).hexdigest()


def json_number(x):
    """A float as valid JSON: the number itself, or the string 'NaN' / 'Infinity' / '-Infinity' when undefined."""
    import math
    x = float(x)
    if math.isfinite(x):
        return x
    return 'NaN' if math.isnan(x) else ('Infinity' if x > 0 else '-Infinity')


def json_safe(obj):
    """obj with every non-finite float replaced by its json_number string (records never hold NaN literals)."""
    import math
    if isinstance(obj, float) and not math.isfinite(obj):
        return json_number(obj)
    if isinstance(obj, dict):
        return {k: json_safe(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [json_safe(v) for v in obj]
    return obj


def dumps(obj, **kw):
    """Strict JSON (allow_nan=False) of json_safe(obj)."""
    return json.dumps(json_safe(obj), allow_nan=False, **kw)


def read_manifest(path):
    """{relative path: sha256} from a sha256sum-format manifest (comments skipped)."""
    out = {}
    for line in Path(path).read_text(encoding='utf-8').splitlines():
        line = line.strip()
        if line and not line.startswith('#'):
            sha, rel = line.split(None, 1)
            out[rel.lstrip('*')] = sha
    return out


def snapshot_dir(hf_home):
    return Path(hf_home) / 'hub' / HF_CACHE_DIR / 'snapshots' / REVISION


def label_map_from_app(app_json_path):
    """{str(id): name} from the app terminology; raises unless it is exactly the 126 supported IDs, unique names."""
    app = json.loads(Path(app_json_path).read_text(encoding='utf-8'))
    term = app.get('terminology') or {}
    labels = {str(k): term[str(k)]['name'] for k in sorted(int(x) for x in term)}
    if tuple(int(k) for k in labels) != SUPPORTED_IDS:
        raise RuntimeError(f'app terminology IDs differ from the 126 supported IDs (got {len(labels)})')
    if len(set(labels.values())) != len(labels):
        raise RuntimeError('app terminology names are not unique')
    if canonical_sha256(labels) != LABEL_MAP_SHA256:
        raise RuntimeError('app terminology differs from the validated label map')
    return labels


def label_value_errors(values):
    """Errors for a set of label values found in an output (0 = background)."""
    vals = {int(v) for v in values} - {0}
    errs = []
    sup = sorted(vals & set(SUPPRESSED_IDS))
    if sup:
        errs.append(f'suppressed label IDs present: {sup}')
    unk = sorted(vals - set(SUPPORTED_IDS) - set(SUPPRESSED_IDS))
    if unk:
        errs.append(f'label IDs outside the supported set: {unk[:10]}')
    return errs
