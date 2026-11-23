"""Hash-verified, restricted-loading launcher for TotalSegmentator MRI (task total_mr).

Runs inside the totalseg_mr inference image; invoked by workflows/models/totalseg_mr/Notebooks/inference.ipynb.

What it enforces (fail closed):
  * TORCH_FORCE_WEIGHTS_ONLY_LOAD=1 is set at import, so torch forces weights_only=True in every torch.load call,
    including nnU-Net's explicit weights_only=False.
  * Every weight file listed in the manifest (sha256sum format, paths relative to TOTALSEG_HOME_DIR) must exist and
    match its SHA-256 before anything is loaded.
  * Extra pickle globals are allowed only through a reviewed allowlist JSON (schema
    cloudsegmentator.torch_allowlist/2, status REVIEWED, recorded torch/numpy versions equal to the installed ones),
    applied with the scoped torch.serialization.safe_globals(...) context around the TotalSegmentator call only. The
    safe-globals registry must be restored afterwards.
  * Each allowlist entry is an explicitly reviewed pair {"pickled_name", "object"}: `object` is the canonical
    module.qualname of the object that gets allowed, `pickled_name` the name the checkpoint pickle uses. They differ
    for numpy aliases (a checkpoint written under numpy 1.x says numpy.core.multiarray.scalar; under numpy 2.x the
    object is numpy._core.multiarray.scalar). The launcher requires `object` to be the object's canonical name and
    `pickled_name` to resolve to the very same object, and passes (object, pickled_name) tuples to torch. Nothing
    discovered at run time is ever approved automatically.
  * GPU runs pass a CUDA compatibility and computation gate first (device visible, torch build covers the device
    architecture, driver CUDA >= runtime CUDA when both are known, synthetic matmul / conv3d / fp16 results within
    tolerance of a CPU reference) and must show CUDA memory use by the inference itself; otherwise they fail.
  * The provenance binds the output to the input NIfTI SHA-256, the verified weight hashes and a canonical run
    configuration hash, and records GPU / driver / CUDA evidence and software fingerprints (run manifests).
  * nnU-Net is initialised in TotalSegmentator's own order (setup_nnunet() before any nnU-Net import), and the
    resolved results folder and datasets 850/851 are checked before inference.
  * Outbound internet sockets (AF_INET/AF_INET6) are refused in this process and its forked workers; AF_UNIX (used by
    multiprocessing) is unaffected. Weights are baked; nothing is downloaded.
  * Every torch.load call is recorded in the provenance JSON.
  * A REVIEWED allowlist that lists `checkpoints` ({relative path: SHA-256}) is restricted to exactly those
    checkpoints: `run` refuses unless the verified .pth files of the weights manifest are exactly that set, and
    `check-allowlist` refuses at build time unless the image's weights manifest lists exactly that set.
  * Deterministic inference (INFERENCE_DETERMINISM, schema cloudsegmentator.ts_mr_determinism/1): CUBLAS_WORKSPACE_CONFIG
    is set at import, before torch can initialise CUDA/cuBLAS; `run` then applies cudnn.benchmark=False,
    cudnn.deterministic=True and torch.use_deterministic_algorithms(True, warn_only=False) before the CUDA gate.
    nnU-Net's nnUNetPredictor.__init__ re-enables cudnn.benchmark on CUDA; the launcher wraps it to re-apply the policy
    (anything else it changes is refused) and verifies the effective settings at entry and exit of every
    predict_sliding_window_return_logits call and after the TotalSegmentator call, failing closed on any deviation.
    An operation without a deterministic implementation fails the run (exit 9). The requested policy is part of the
    run configuration (schema /2), so its hash, and nb2's checkpoint-restore binding, change with it; the verified
    effective settings are recorded in the provenance (`determinism`).

The allowlist is not defined here (decision N9). The repository ships allowlist.PENDING.json with status
PENDING_REVIEW; reviewed allowlists live in allowlists/ and enter an image only through the hash-pinned
`check-allowlist` build step. `inspect` derives a *proposal* from restricted meta-device loads of the checkpoints (no
inference); a human review turns it into a REVIEWED allowlist.

Subcommands:
  verify-weights --weights-root R --manifest M
  inspect        --weights-root R --manifest M --allowlist A --proposal-out P
  run            --weights-root R --manifest M --allowlist A --input NII --output SEG.nii.gz --provenance J
                 [--nr-thr-resamp N] [--nr-thr-saving N] [--device gpu] [--allow-network]
  check-allowlist --allowlist A --sha256 HEX [--install-to P]    (Docker build: install a reviewed allowlist)
  cuda-gate      [--device gpu] --provenance J                     (mandatory before MRI inference on a GPU)

`run` also disables TotalSegmentator's usage telemetry in-process (MR only; CT image untouched); the MRI image
additionally sets send_usage_stats=false in its own config.json and the outbound-network block stays in force.

Exit codes: 0 ok; 2 weights; 3 allowlist; 4 nnU-Net resolution; 5 TotalSegmentator failed; 6 registry not
restored; 7 usage/other; 8 CUDA gate / GPU evidence; 9 determinism policy not in force / unsupported deterministic op.
"""
from __future__ import annotations

import os

os.environ["TORCH_FORCE_WEIGHTS_ONLY_LOAD"] = "1"
os.environ.pop("TORCH_FORCE_NO_WEIGHTS_ONLY_LOAD", None)
# cuBLAS reads CUBLAS_WORKSPACE_CONFIG when its handle is created; torch.use_deterministic_algorithms(True) requires
# ':4096:8' or ':16:8' for deterministic cuBLAS. Set before torch is imported in this process; a different value that
# was already present is recorded and refused by `run` (determinism_preflight).
CUBLAS_WORKSPACE_CONFIG = ":4096:8"
CUBLAS_WORKSPACE_CONFIG_AT_IMPORT = os.environ.get("CUBLAS_WORKSPACE_CONFIG")
os.environ["CUBLAS_WORKSPACE_CONFIG"] = CUBLAS_WORKSPACE_CONFIG

import argparse  # noqa: E402
import functools  # noqa: E402
import hashlib  # noqa: E402
import importlib  # noqa: E402
import json  # noqa: E402
import re  # noqa: E402
import socket  # noqa: E402
import sys  # noqa: E402
import time  # noqa: E402
import traceback  # noqa: E402
import uuid  # noqa: E402
from pathlib import Path  # noqa: E402

ALLOWLIST_SCHEMA = "cloudsegmentator.torch_allowlist/2"
LEGACY_ALLOWLIST_SCHEMAS = ("cloudsegmentator.torch_allowlist/1",)
ENTRY_KEYS, ENTRY_OPTIONAL = {"pickled_name", "object"}, {"note"}
# /2 adds the requested determinism policy; /1 configurations (benchmarking-on, Stage 1B-5b and earlier) never match.
RUN_CONFIGURATION_SCHEMA = "cloudsegmentator.ts_mr_run_configuration/2"
DETERMINISM_SCHEMA = "cloudsegmentator.ts_mr_determinism/1"
# Requested and verified effective settings (determinism_state() keys). Changing this is a configuration change.
INFERENCE_DETERMINISM = {"schema": DETERMINISM_SCHEMA, "cudnn_benchmark": False, "cudnn_deterministic": True,
                         "deterministic_algorithms": True, "deterministic_warn_only": False,
                         "cublas_workspace_config": CUBLAS_WORKSPACE_CONFIG}
NNUNET_PREDICTOR_MODULE = "nnunetv2.inference.predict_from_raw_data"
REVIEWED = "REVIEWED"
# CUDA gate tolerances (technical gate, not scientific thresholds): relative max error against a CPU float64 / float32
# reference. Measured on the pinned CT image (RTX 4080): matmul ~5e-7, conv3d ~1e-6 (relative).
CUDA_GATE = {"matmul_rel_tol": 1e-5, "conv3d_rel_tol": 1e-5, "fp16_rel_tol": 1e-2, "seed": 0}
# Roots an allowlist entry may come from. Extending this is a code change and needs review (N9).
ALLOWED_ROOTS = ("numpy",)
_NAME_RE = re.compile(r"^[A-Za-z_]\w*(\.[A-Za-z_]\w*)+$")
# torch 2.8 reports a refused global in two formats (both observed): "Unsupported global: GLOBAL numpy.dtype was not
# an allowed global ..." and, for classes reached through a reduce/build step, "Can only build Tensor, Parameter,
# OrderedDict or types allowlisted via `add_safe_globals`, but got <class 'numpy.dtypes.Float64DType'>".
# Builtins are reported without their module (e.g. "GLOBAL print").
_GLOBAL_RES = (re.compile(r"GLOBAL ([A-Za-z_][\w\.]*)"), re.compile(r"but got <class '([A-Za-z_][\w\.]*)'>"))
EXPECTED_DATASETS = {850: "Dataset850_TotalSegMRI_part1_organs_1088subj",
                     851: "Dataset851_TotalSegMRI_part2_muscles_1088subj"}
NNUNET_TRAINER, NNUNET_PLANS, NNUNET_CONFIG = "nnUNetTrainer_2000epochs_NoMirroring", "nnUNetPlans", "3d_fullres"

EXIT = {"ok": 0, "weights": 2, "allowlist": 3, "resolution": 4, "inference": 5, "registry": 6, "other": 7, "cuda": 8,
        "determinism": 9}


class LauncherError(RuntimeError):
    def __init__(self, kind, msg):
        super().__init__(msg)
        self.kind = kind


# ------------------------------------------------------------------------------------------------ helpers
def sha256_file(path, chunk=1 << 22):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(chunk), b""):
            h.update(block)
    return h.hexdigest()


def load_manifest(path):
    """sha256sum-format manifest -> [(sha256, relative path)]. Rejects absolute or parent-relative paths."""
    entries = []
    for n, line in enumerate(Path(path).read_text(encoding="utf-8").splitlines(), 1):
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        m = re.fullmatch(r"([0-9a-f]{64}) [ *](.+)", line)
        if not m:
            raise LauncherError("weights", f"manifest line {n} is not '<sha256>  <path>': {line!r}")
        rel = m.group(2)
        if rel.startswith(("/", "\\")) or ".." in Path(rel).parts or re.match(r"^[A-Za-z]:", rel):
            raise LauncherError("weights", f"manifest line {n}: unsafe path {rel!r}")
        entries.append((m.group(1), rel))
    if not entries:
        raise LauncherError("weights", "manifest is empty")
    return entries


def verify_weights(root, manifest):
    """Every listed file exists under root and matches its SHA-256. Returns per-file records; raises on mismatch."""
    root = Path(root)
    records, bad = [], []
    for sha, rel in load_manifest(manifest):
        p = root / rel
        actual = sha256_file(p) if p.is_file() else None
        ok = actual == sha
        records.append({"path": rel, "sha256_expected": sha, "sha256_actual": actual, "ok": ok})
        if not ok:
            bad.append(rel)
    if bad:
        raise LauncherError("weights", f"{len(bad)} weight file(s) missing or with wrong SHA-256: {bad[:5]}")
    return records


def installed_versions():
    import numpy
    import torch
    return {"torch": torch.__version__, "numpy": numpy.__version__}


def resolve_global(name):
    """'numpy.core.multiarray.scalar' -> object. Only names under ALLOWED_ROOTS."""
    if not _NAME_RE.match(name):
        raise LauncherError("allowlist", f"malformed allowlist entry {name!r}")
    if name.split(".")[0] not in ALLOWED_ROOTS:
        raise LauncherError("allowlist", f"allowlist entry {name!r} is outside the permitted roots {ALLOWED_ROOTS}")
    parts = name.split(".")
    for i in range(len(parts) - 1, 0, -1):
        try:
            obj = importlib.import_module(".".join(parts[:i]))
        except ImportError:
            continue
        try:
            for attr in parts[i:]:
                obj = getattr(obj, attr)
            return obj
        except AttributeError:
            continue
    raise LauncherError("allowlist", f"allowlist entry {name!r} does not resolve in this environment")


def canonical_name(obj):
    """module.qualname under which torch's weights-only unpickler identifies a plainly allowlisted object."""
    return f"{getattr(obj, '__module__', '?')}.{getattr(obj, '__qualname__', getattr(obj, '__name__', '?'))}"


def resolve_entry(entry):
    """Explicitly reviewed allowlist entry {"pickled_name", "object"} -> (object, pickled_name) for safe_globals.
    Fail closed unless `object` is the resolved object's canonical name and `pickled_name` resolves to the very same
    object (a genuine alias, e.g. numpy.core.multiarray.scalar -> numpy._core.multiarray.scalar under numpy 2.x)."""
    if not isinstance(entry, dict) or not ENTRY_KEYS <= set(entry) or set(entry) - ENTRY_KEYS - ENTRY_OPTIONAL:
        raise LauncherError("allowlist", f"allowlist entry must be {{'pickled_name', 'object'}}: {entry!r}")
    pickled, objname = entry["pickled_name"], entry["object"]
    if not isinstance(pickled, str) or not isinstance(objname, str):
        raise LauncherError("allowlist", f"allowlist entry names must be strings: {entry!r}")
    obj = resolve_global(objname)
    if canonical_name(obj) != objname:
        raise LauncherError("allowlist", f"allowlist object {objname!r} is not the canonical name of the object it "
                                         f"resolves to ({canonical_name(obj)!r}); review the entry")
    if resolve_global(pickled) is not obj:
        raise LauncherError("allowlist", f"pickled name {pickled!r} does not resolve to the same object as "
                                         f"{objname!r}; not an alias")
    return obj, pickled


def load_allowlist(path, require_reviewed):
    """Validate the allowlist JSON. With require_reviewed, status must be REVIEWED and the recorded stack versions
    must equal the installed ones. Returns (record, [(object, pickled_name)])."""
    try:
        rec = json.loads(Path(path).read_text(encoding="utf-8"))
    except Exception as exc:  # noqa: BLE001
        raise LauncherError("allowlist", f"allowlist unreadable: {exc}") from exc
    if rec.get("schema") in LEGACY_ALLOWLIST_SCHEMAS:
        raise LauncherError("allowlist", f"allowlist schema {rec.get('schema')!r} lists bare names; schema "
                                         f"{ALLOWLIST_SCHEMA!r} requires explicit (object, pickled_name) entries")
    if rec.get("schema") != ALLOWLIST_SCHEMA:
        raise LauncherError("allowlist", f"allowlist schema {rec.get('schema')!r} != {ALLOWLIST_SCHEMA!r}")
    entries = rec.get("entries")
    if not isinstance(entries, list):
        raise LauncherError("allowlist", "allowlist 'entries' must be a list")
    pickled = [e.get("pickled_name") if isinstance(e, dict) else e for e in entries]
    if len(set(map(str, pickled))) != len(pickled):
        raise LauncherError("allowlist", "allowlist pickled names must be distinct")
    if require_reviewed:
        if rec.get("status") != REVIEWED:
            raise LauncherError("allowlist", f"allowlist status is {rec.get('status')!r}, not {REVIEWED!r} "
                                             "(decision N9: derive with `inspect`, then review)")
        if not rec.get("reviewed_by") or not rec.get("review_date"):
            raise LauncherError("allowlist", "a REVIEWED allowlist must name reviewed_by and review_date")
        stack, inst = rec.get("stack") or {}, installed_versions()
        if stack != inst:
            raise LauncherError("allowlist", f"allowlist was reviewed for {stack}, installed stack is {inst}")
        if "checkpoints" in rec:
            ck = rec["checkpoints"]
            if not isinstance(ck, dict) or not ck or not all(
                    isinstance(k, str) and k.endswith(".pth") and isinstance(v, str) and re.fullmatch(r"[0-9a-f]{64}", v)
                    for k, v in ck.items()):
                raise LauncherError("allowlist", "allowlist 'checkpoints' must map .pth paths to SHA-256 values")
    return rec, [resolve_entry(e) for e in entries]


def check_allowlist_checkpoints(rec, checkpoints):
    """A reviewed allowlist that names its checkpoints applies to exactly those files. `checkpoints`: {relative .pth
    path: SHA-256} of the checkpoints actually present (verified weights or the image's manifest)."""
    if "checkpoints" not in rec:
        return None
    if checkpoints != rec["checkpoints"]:
        raise LauncherError("allowlist", "the allowlist was reviewed for other checkpoints: "
                                         f"reviewed {sorted(rec['checkpoints'].items())}, present {sorted(checkpoints.items())}")
    return True


def registry_names():
    import torch

    def gname(g):
        if isinstance(g, tuple):
            g = g[0]
        return f"{getattr(g, '__module__', '?')}.{getattr(g, '__qualname__', getattr(g, '__name__', repr(g)))}"
    return sorted(gname(g) for g in torch.serialization.get_safe_globals())


def block_inet(record):
    """Refuse AF_INET/AF_INET6 sockets in this process (and forked children). AF_UNIX stays available."""
    orig = socket.socket

    class _GuardedSocket(orig):
        def __init__(self, family=-1, type=-1, proto=-1, fileno=None):  # noqa: A002
            fam = socket.AF_INET if family == -1 else family
            if fileno is None and fam in (socket.AF_INET, getattr(socket, "AF_INET6", None)):
                record.setdefault("blocked_network_attempts", 0)
                record["blocked_network_attempts"] += 1
                raise OSError("network access is blocked by ts_mr_restricted_launcher")
            super().__init__(family, type, proto, fileno)

    socket.socket = _GuardedSocket
    return orig


def record_torch_loads(record):
    import torch
    orig = torch.load

    @functools.wraps(orig)
    def wrapped(f, *args, **kwargs):
        record.setdefault("torch_load_calls", []).append({
            "file": str(f) if isinstance(f, (str, os.PathLike)) else type(f).__name__,
            "weights_only_requested": kwargs.get("weights_only"),
            "forced_weights_only_env": os.environ.get("TORCH_FORCE_WEIGHTS_ONLY_LOAD")})
        return orig(f, *args, **kwargs)

    torch.load = wrapped
    return orig


def disable_totalsegmentator_telemetry(record):
    """MR launcher only: replace TotalSegmentator's usage-statistics senders with in-process no-ops (the default
    config.json written by setup_totalseg() has send_usage_stats=True). Nothing on disk changes, so the CT image's
    behaviour is untouched; the outbound-network block stays in force as a second layer."""
    import totalsegmentator.config as tcfg
    import totalsegmentator.python_api as tapi
    suppressed = []

    def _no_usage_stats(*args, **kwargs):
        params = args[1] if len(args) > 1 else kwargs.get("params", {})
        suppressed.append({"task": (params or {}).get("task")})

    patched = []
    for mod, name in ((tcfg, "send_usage_stats"), (tapi, "send_usage_stats"), (tcfg, "send_usage_stats_application")):
        if hasattr(mod, name):
            setattr(mod, name, _no_usage_stats)
            patched.append(f"{mod.__name__}.{name}")
    record["telemetry"] = {"disabled": True, "method": "in-process no-op (MR launcher only)", "patched": patched,
                           "suppressed_calls": suppressed}
    return patched


def telemetry_config_state(home):
    """send_usage_stats in TOTALSEG_HOME_DIR/config.json (the MRI image writes false; recorded, not enforced: the
    in-process no-op and the network block remain the runtime safeguards)."""
    p = Path(home) / "config.json"
    try:
        return {"config_json": str(p), "send_usage_stats": json.loads(p.read_text(encoding="utf-8")).get("send_usage_stats")}
    except Exception as exc:  # noqa: BLE001
        return {"config_json": str(p), "send_usage_stats": None, "error": f"{type(exc).__name__}: {exc}"[:200]}


def determinism_state():
    """The effective settings INFERENCE_DETERMINISM governs, read from torch and the environment (plus cudnn.enabled,
    recorded only)."""
    import torch
    return {"schema": DETERMINISM_SCHEMA, "cudnn_benchmark": bool(torch.backends.cudnn.benchmark),
            "cudnn_deterministic": bool(torch.backends.cudnn.deterministic),
            "deterministic_algorithms": bool(torch.are_deterministic_algorithms_enabled()),
            "deterministic_warn_only": bool(torch.is_deterministic_algorithms_warn_only_enabled()),
            "cublas_workspace_config": os.environ.get("CUBLAS_WORKSPACE_CONFIG"),
            "cudnn_enabled": bool(torch.backends.cudnn.enabled)}


def determinism_deviations(state, policy=INFERENCE_DETERMINISM):
    """{setting: (required, effective)} for every policy setting the effective state does not match."""
    return {k: (v, state.get(k)) for k, v in policy.items() if state.get(k) != v}


def determinism_preflight(record):
    """Before anything touches CUDA: CUBLAS_WORKSPACE_CONFIG must be the policy value, and a different value that was
    already in the environment when the launcher was imported is refused (it may have been read by another library)."""
    det = record.setdefault("determinism", {"schema": DETERMINISM_SCHEMA, "requested": dict(INFERENCE_DETERMINISM)})
    det["cublas_workspace_config_at_import"] = CUBLAS_WORKSPACE_CONFIG_AT_IMPORT
    if CUBLAS_WORKSPACE_CONFIG_AT_IMPORT not in (None, CUBLAS_WORKSPACE_CONFIG):
        raise LauncherError("determinism", f"CUBLAS_WORKSPACE_CONFIG was {CUBLAS_WORKSPACE_CONFIG_AT_IMPORT!r} before the "
                                           f"launcher; the determinism policy requires {CUBLAS_WORKSPACE_CONFIG!r}")
    if os.environ.get("CUBLAS_WORKSPACE_CONFIG") != CUBLAS_WORKSPACE_CONFIG:
        raise LauncherError("determinism", "CUBLAS_WORKSPACE_CONFIG was changed after the launcher set it")
    return det


def apply_determinism_policy(policy=INFERENCE_DETERMINISM):
    """Apply the policy to torch and verify it took effect; returns the effective state. Raises
    LauncherError('determinism') if any setting differs afterwards."""
    import torch
    torch.backends.cudnn.benchmark = policy["cudnn_benchmark"]
    torch.backends.cudnn.deterministic = policy["cudnn_deterministic"]
    torch.use_deterministic_algorithms(policy["deterministic_algorithms"], warn_only=policy["deterministic_warn_only"])
    state = determinism_state()
    dev = determinism_deviations(state, policy)
    if dev:
        raise LauncherError("determinism", f"determinism policy did not take effect: {dev}")
    return state


def enforce_determinism_in_nnunet(record, policy=INFERENCE_DETERMINISM):
    """Maintained integration with nnU-Net (nnunetv2 predict_from_raw_data.nnUNetPredictor, which sets
    torch.backends.cudnn.benchmark = True in __init__ for CUDA devices):
      * __init__ is wrapped: after nnU-Net's own __init__, any change to cudnn.benchmark is overridden by re-applying
        the policy and recorded (`nnunet_overrides`); a change to any other policy setting is refused;
      * predict_sliding_window_return_logits is wrapped: the effective settings are verified at entry and at exit of
        every call and recorded (`prediction_checks`); any deviation fails the run.
    Class attributes are patched, so every reference to the class (TotalSegmentator imports it by name) is covered.
    Must run after initialize_nnunet_like_totalsegmentator() and before the TotalSegmentator call."""
    mod = sys.modules.get(NNUNET_PREDICTOR_MODULE) or importlib.import_module(NNUNET_PREDICTOR_MODULE)
    cls = getattr(mod, "nnUNetPredictor", None)
    if cls is None or not callable(getattr(cls, "predict_sliding_window_return_logits", None)):
        raise LauncherError("determinism", f"{NNUNET_PREDICTOR_MODULE}.nnUNetPredictor or its "
                                           "predict_sliding_window_return_logits method not found; cannot enforce determinism")
    if getattr(cls.__init__, "_ts_mr_determinism", False):
        raise LauncherError("determinism", "nnUNetPredictor is already patched in this process")
    det = record.setdefault("determinism", {"schema": DETERMINISM_SCHEMA, "requested": dict(policy)})
    det["nnunet_module"] = {"module": NNUNET_PREDICTOR_MODULE, "file": getattr(mod, "__file__", None),
                            "sha256": sha256_file(mod.__file__) if getattr(mod, "__file__", None) else None}
    overrides = det.setdefault("nnunet_overrides", [])
    checks = det.setdefault("prediction_checks", [])
    orig_init, orig_sw = cls.__init__, cls.predict_sliding_window_return_logits

    def verify(where):
        state = determinism_state()
        dev = determinism_deviations(state, policy)
        checks.append({"where": where, "state": state, "ok": not dev})
        if dev:
            raise LauncherError("determinism", f"determinism setting changed at {where}: {dev}")

    @functools.wraps(orig_init)
    def __init__(self, *args, **kwargs):
        orig_init(self, *args, **kwargs)
        dev = determinism_deviations(determinism_state(), policy)
        if set(dev) - {"cudnn_benchmark"}:
            raise LauncherError("determinism", f"nnUNetPredictor.__init__ changed determinism settings other than "
                                               f"cudnn.benchmark: {dev}")
        restored = apply_determinism_policy(policy)
        overrides.append({"changed_by_nnunet": {k: v[1] for k, v in dev.items()}, "device": str(getattr(self, "device", None)),
                          "restored": restored})

    @functools.wraps(orig_sw)
    def predict_sliding_window_return_logits(self, *args, **kwargs):
        verify("predict_sliding_window_return_logits:entry")
        out = orig_sw(self, *args, **kwargs)
        verify("predict_sliding_window_return_logits:exit")
        return out

    __init__._ts_mr_determinism = True
    cls.__init__ = __init__
    cls.predict_sliding_window_return_logits = predict_sliding_window_return_logits
    return det


def is_unsupported_deterministic_op(exc):
    """torch's error for an operation without a deterministic implementation under use_deterministic_algorithms(True)
    (e.g. 'histc_cuda does not have a deterministic implementation, but you set
    'torch.use_deterministic_algorithms(True)'...')."""
    msg = str(exc)
    return "does not have a deterministic implementation" in msg or "use_deterministic_algorithms(True)" in msg


def finish_determinism_record(record, policy=INFERENCE_DETERMINISM):
    """After the TotalSegmentator call: at least one verified prediction call, every check ok, and the final effective
    state still the policy (TotalSegmentator restores the cudnn.benchmark value it found, i.e. the policy's)."""
    det = record["determinism"]
    det["final_state"] = determinism_state()
    checks = det.get("prediction_checks") or []
    problems = []
    if not any(c["where"].endswith(":entry") for c in checks):
        problems.append("no prediction call was verified (nnU-Net integration not exercised)")
    if not all(c["ok"] for c in checks):
        problems.append("a prediction check failed")
    dev = determinism_deviations(det["final_state"], policy)
    if dev:
        problems.append(f"final settings deviate: {dev}")
    det["verified"] = not problems
    det["problems"] = problems
    if problems:
        raise LauncherError("determinism", "; ".join(problems))
    return det


def canonical_sha256(obj):
    return hashlib.sha256(json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
                          .encode("utf-8")).hexdigest()


def image_build_record():
    """/opt/totalseg_mr/image_build.json written by the MRI Dockerfile (base digest, git hash, variant, allowlist and
    engine-wheel pins). The image's own digest is not visible inside the container; run manifests take it from the
    container runtime (docker inspect / Batch runnable reference)."""
    p = Path(__file__).with_name("image_build.json")
    if not p.exists():
        return None, None
    return json.loads(p.read_text(encoding="utf-8")), sha256_file(p)


def engine_identity(software, image_build):
    """Verified engine identity for run manifests (never inferred from the version string alone: c59be95b and PyPI
    both report 2.18.0). The installed package-file fingerprint must equal the one recorded at image build:
      * git-wheel (T3 variant A'): image_build.engine from verified wheel provenance -> 'git:<commit>';
      * pypi (image B): image_build.engine.package == TotalSegmentator==<installed version> -> 'pypi:<version>';
      * a pip VCS install (direct_url vcs_info) outside an image -> 'git:<commit>'.
    Anything else is unverified (identity None)."""
    eng = (software or {}).get("engine") or {}
    files = eng.get("package_files_sha256")
    b = (image_build or {}).get("engine") or {}
    out = {"identity": None, "verified": False, "package_files_sha256": files}
    if not files:
        out["reason"] = "TotalSegmentator package not found"
    elif b.get("source") == "git-wheel":
        if b.get("verified") is True and b.get("package_files_sha256") == files and re.fullmatch(r"[0-9a-f]{40}", str(b.get("commit"))):
            out.update(identity=f"git:{b['commit']}", verified=True, source="git-wheel")
        else:
            out["reason"] = "git-wheel provenance unverified or installed package differs from the built wheel"
    elif b.get("source") == "pypi":
        if b.get("package") == f"TotalSegmentator=={eng.get('version')}" and b.get("package_files_sha256") in (None, files):
            out.update(identity=f"pypi:{eng.get('version')}", verified=b.get("package_files_sha256") == files,
                       source="pypi")
            if not out["verified"]:
                out.update(identity=None, reason="image build did not record the installed package fingerprint")
        else:
            out["reason"] = "installed package differs from the image build's pypi record"
    elif ((eng.get("direct_url") or {}).get("vcs_info") or {}).get("commit_id"):
        out.update(identity=f"git:{eng['direct_url']['vcs_info']['commit_id']}", verified=True, source="vcs")
    else:
        out["reason"] = "no image build record or VCS provenance for the installed engine"
    return out


def execution_record():
    """Original-execution provenance: a fresh ID per launcher invocation. A restored or copied output keeps the ID of
    the execution that produced it, so reused outputs cannot pose as independent repeats."""
    return {"execution_id": uuid.uuid4().hex, "started_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "pid": os.getpid()}


def run_configuration(task, device, nr_thr_resamp, nr_thr_saving, launcher_sha, allowlist_sha, manifest_sha):
    """Canonical inference configuration; nb2 recomputes the same dict to bind restored outputs to it. The image
    identity (image_build_sha256) is bound separately, so the T3 variant A' and image B can share a configuration.
    Schema /2 includes the requested determinism policy (INFERENCE_DETERMINISM)."""
    return {"schema": RUN_CONFIGURATION_SCHEMA, "task": task, "ml": True, "device": device,
            "nr_thr_resamp": nr_thr_resamp, "nr_thr_saving": nr_thr_saving, "launcher_sha256": launcher_sha,
            "allowlist_sha256": allowlist_sha, "weights_manifest_sha256": manifest_sha,
            "determinism": dict(INFERENCE_DETERMINISM)}


RENDERING_MODULES = ("uharfbuzz", "fury", "vtk", "totalsegmentator.rendering", "totalsegmentator.preview")


def rendering_modules_loaded():
    """Evidence that the rendering stack (where c59be95b's unmet uharfbuzz requirement lives) was never imported."""
    return sorted(m for m in sys.modules if any(m == r or m.startswith(r + ".") for r in RENDERING_MODULES))


def software_fingerprint():
    """Installed distributions and the TotalSegmentator package: lets an evaluator verify from manifests that two runs
    differ only in the engine build (T3) or not at all (T4/T5)."""
    from importlib import metadata
    dists = sorted({f"{d.metadata['Name']}=={d.version}" for d in metadata.distributions() if d.metadata["Name"]},
                   key=str.lower)
    others = [d for d in dists if not d.lower().startswith("totalsegmentator==")]
    out = {"python": sys.version.split()[0], "distributions_sha256_excluding_engine": canonical_sha256(others),
           "n_distributions": len(dists), "engine": None}
    try:
        dist = metadata.distribution("TotalSegmentator")
        direct = dist.read_text("direct_url.json")
        root = Path(dist.locate_file("totalsegmentator"))
        files = {p.relative_to(root).as_posix(): sha256_file(p) for p in sorted(root.rglob("*"))
                 if p.is_file() and "__pycache__" not in p.parts}
        out["engine"] = {"version": dist.version, "direct_url": json.loads(direct) if direct else None,
                         "package_files_sha256": canonical_sha256(files), "n_files": len(files)}
    except metadata.PackageNotFoundError:
        pass
    out["distributions"] = dists
    return out


def _nvidia_smi():
    import shutil
    import subprocess
    exe = shutil.which("nvidia-smi")
    if not exe:
        return {"available": False}
    out = {"available": True}
    try:
        q = subprocess.run([exe, "--query-gpu=name,driver_version,compute_cap,memory.total", "--format=csv,noheader"],
                           capture_output=True, text=True, timeout=60)
        out["query"] = [l.strip() for l in q.stdout.splitlines() if l.strip()]
        h = subprocess.run([exe], capture_output=True, text=True, timeout=60)
        m = re.search(r"CUDA (?:UMD )?Version:\s*([0-9]+\.[0-9]+)", h.stdout)
        out["driver_cuda_version"] = m.group(1) if m else None
        m = re.search(r"Driver Version:\s*([0-9.]+)|KMD Version:\s*([0-9.]+)", h.stdout)
        out["driver_version_header"] = next((g for g in (m.groups() if m else ()) if g), None)
    except Exception as exc:  # noqa: BLE001
        out["error"] = f"{type(exc).__name__}: {exc}"[:200]
    return out


def gpu_evidence():
    """What the process can actually see: torch build, CUDA runtime, cuDNN, device, capability, driver."""
    import torch
    ev = {"torch": torch.__version__, "torch_cuda_runtime": torch.version.cuda,
          "cudnn": torch.backends.cudnn.version() if torch.backends.cudnn.is_available() else None,
          "torch_cuda_is_available": bool(torch.cuda.is_available()),
          "CUDA_VISIBLE_DEVICES": os.environ.get("CUDA_VISIBLE_DEVICES"),
          "NVIDIA_VISIBLE_DEVICES": os.environ.get("NVIDIA_VISIBLE_DEVICES"), "nvidia_smi": _nvidia_smi()}
    # torch.cuda.is_available() can be True with no usable device (e.g. CUDA_VISIBLE_DEVICES=''): require a device
    # whose properties can actually be read; anything else counts as "not available" (fail closed).
    ev["cuda_available"] = False
    try:
        ev["device_count"] = torch.cuda.device_count() if ev["torch_cuda_is_available"] else 0
        if ev["device_count"] > 0:
            p = torch.cuda.get_device_properties(0)
            ev.update(device_name=torch.cuda.get_device_name(0), capability=list(torch.cuda.get_device_capability(0)),
                      total_memory_bytes=int(p.total_memory), arch_list=list(torch.cuda.get_arch_list()),
                      cuda_available=True)
    except Exception as exc:  # noqa: BLE001
        ev["device_error"] = f"{type(exc).__name__}: {exc}"[:300]
    return ev


def _version_tuple(v):
    try:
        return tuple(int(x) for x in str(v).split(".")[:2])
    except (TypeError, ValueError):
        return None


def arch_compatible(capability, arch_list):
    """The torch build carries SASS for this device (same major, minor <= device minor) or PTX (compute_XY <= device)."""
    major, minor = capability
    for a in arch_list or []:
        m = re.fullmatch(r"(sm|compute)_(\d+?)(\d)a?", a)
        if not m:
            continue
        amaj, amin = int(m.group(2)), int(m.group(3))
        if m.group(1) == "sm" and amaj == major and amin <= minor:
            return True, a
        if m.group(1) == "compute" and (amaj, amin) <= (major, minor):
            return True, a
    return False, None


def cuda_gate(device="gpu"):
    """Mandatory before GPU inference. Returns the gate record; raises LauncherError('cuda') on any failure."""
    import torch
    rec = {"device": device, "tolerances": dict(CUDA_GATE), "evidence": gpu_evidence(), "checks": {}}
    if device == "cpu":
        rec.update(passed=False, skipped="cpu requested")
        return rec
    ev = rec["evidence"]
    fail = []
    if not ev["cuda_available"]:
        fail.append("CUDA not available to torch")
    else:
        ok, arch = arch_compatible(ev["capability"], ev.get("arch_list"))
        rec["checks"]["arch"] = {"ok": ok, "matched": arch, "capability": ev["capability"]}
        if not ok:
            fail.append(f"torch build {ev.get('arch_list')} has no code for capability {ev['capability']}")
        drv, rt = _version_tuple(ev["nvidia_smi"].get("driver_cuda_version")), _version_tuple(ev["torch_cuda_runtime"])
        rec["checks"]["driver_vs_runtime"] = {"driver_cuda": drv, "runtime_cuda": rt,
                                              "ok": None if drv is None or rt is None else drv >= rt}
        if drv is not None and rt is not None and drv < rt:
            fail.append(f"driver CUDA {drv} is older than the torch CUDA runtime {rt}")
    if not fail:
        try:
            g = torch.Generator().manual_seed(CUDA_GATE["seed"])
            a, b = torch.randn(512, 512, generator=g), torch.randn(512, 512, generator=g)
            ref = a.double() @ b.double()
            gpu = (a.cuda() @ b.cuda()).double().cpu()
            mm = float((gpu - ref).abs().max() / ref.abs().max())
            x = torch.randn(1, 1, 32, 32, 32, generator=g)
            w, bias = torch.randn(4, 1, 3, 3, 3, generator=g), torch.randn(4, generator=g)
            cref = torch.nn.functional.conv3d(x, w, bias, padding=1)
            with torch.no_grad():
                cg = torch.nn.functional.conv3d(x.cuda(), w.cuda(), bias.cuda(), padding=1).cpu()
                with torch.autocast("cuda", dtype=torch.float16):
                    ch = torch.nn.functional.conv3d(x.cuda(), w.cuda(), bias.cuda(), padding=1).float().cpu()
            torch.cuda.synchronize()
            cv = float((cg - cref).abs().max() / cref.abs().max())
            fh = float((ch - cref).abs().max() / cref.abs().max())
            finite = bool(torch.isfinite(gpu).all() and torch.isfinite(cg).all() and torch.isfinite(ch).all())
            rec["checks"]["compute"] = {"matmul_rel_err": mm, "conv3d_rel_err": cv, "fp16_conv3d_rel_err": fh,
                                        "finite": finite}
            if not finite:
                fail.append("non-finite GPU results")
            if not mm <= CUDA_GATE["matmul_rel_tol"]:
                fail.append(f"matmul relative error {mm:.3g} > {CUDA_GATE['matmul_rel_tol']}")
            if not cv <= CUDA_GATE["conv3d_rel_tol"]:
                fail.append(f"conv3d relative error {cv:.3g} > {CUDA_GATE['conv3d_rel_tol']}")
            if not fh <= CUDA_GATE["fp16_rel_tol"]:
                fail.append(f"fp16 conv3d relative error {fh:.3g} > {CUDA_GATE['fp16_rel_tol']}")
        except Exception as exc:  # noqa: BLE001
            fail.append(f"GPU computation failed: {type(exc).__name__}: {exc}"[:400])
    rec.update(passed=not fail, failures=fail)
    if fail:
        err = LauncherError("cuda", "CUDA gate failed: " + "; ".join(fail))
        err.record = rec
        raise err
    return rec


def gated(record, device):
    """Run the CUDA gate, keeping its record in `record` whether it passes or fails."""
    try:
        record["cuda_gate"] = cuda_gate(device)
    except LauncherError as exc:
        record["cuda_gate"] = getattr(exc, "record", None)
        raise
    return record["cuda_gate"]


def cmd_cuda_gate(args, record):
    if args.device == "cpu":
        record["gpu_evidence"] = gpu_evidence()
        raise LauncherError("cuda", "cuda-gate called with --device cpu: no GPU evidence")
    gated(record, args.device)


def cmd_check_allowlist(args, record):
    """Docker build step: install a REVIEWED allowlist into the image only if its SHA-256 equals the pinned value and
    it validates for THIS image's torch/numpy (load_allowlist(require_reviewed=True)). Never invents entries."""
    import shutil
    if not args.sha256 or not re.fullmatch(r"[0-9a-f]{64}", args.sha256):
        raise LauncherError("allowlist", "a 64-hex --sha256 pin is required")
    actual = sha256_file(args.allowlist)
    if actual != args.sha256:
        raise LauncherError("allowlist", f"allowlist SHA-256 {actual} != pinned {args.sha256}")
    rec, _ = load_allowlist(args.allowlist, require_reviewed=True)
    record["allowlist"] = {"path": str(args.allowlist), "schema": rec["schema"], "sha256": actual, "entries": rec["entries"],
                           "reviewed_by": rec["reviewed_by"], "review_date": rec["review_date"], "stack": rec["stack"]}
    if "checkpoints" in rec:   # build time: the image's own weights manifest must list exactly the reviewed checkpoints
        manifest = Path(__file__).with_name("weights_sha256.txt")
        if not manifest.is_file():
            raise LauncherError("allowlist", f"weights manifest {manifest} missing; cannot check the reviewed checkpoints")
        record["allowlist"]["checkpoints_bound"] = check_allowlist_checkpoints(
            rec, {rel: sha for sha, rel in load_manifest(manifest) if rel.endswith(".pth")})
    if args.install_to:
        if Path(args.install_to).exists():
            raise LauncherError("allowlist", f"refusing to overwrite {args.install_to}")
        shutil.copyfile(args.allowlist, args.install_to)
        record["installed_to"] = str(args.install_to)


def initialize_nnunet_like_totalsegmentator():
    """TotalSegmentator's own order: setup_nnunet() sets nnUNet_* from TOTALSEG_HOME_DIR / TOTALSEG_WEIGHTS_PATH,
    THEN totalsegmentator.nnunet (and nnunetv2) is imported (the AMOS run01 defect was the reverse)."""
    from totalsegmentator.config import setup_nnunet
    setup_nnunet()
    from totalsegmentator.nnunet import nnUNet_predict_image  # noqa: F401


def nnunet_resolution(results_dir):
    """Fail-closed: nnU-Net's cached results folder and its resolution of datasets 850/851 point at the baked
    weights. Never predicts."""
    import nnunetv2.paths as npaths
    import nnunetv2.utilities.dataset_name_id_conversion as dconv
    import nnunetv2.utilities.file_path_utilities as fpu

    def norm(x):
        return os.path.normcase(os.path.abspath(str(x))) if x is not None else None
    want = norm(results_dir)
    out = {"results_dir": str(results_dir), "nnUNet_results": npaths.nnUNet_results, "datasets": {}}
    out["cached_ok"] = norm(npaths.nnUNet_results) == want
    for did, name in EXPECTED_DATASETS.items():
        rec = {"expected": name}
        try:
            rec["resolved"] = dconv.maybe_convert_to_dataset_name(did)
            folder = fpu.get_output_folder(did, NNUNET_TRAINER, NNUNET_PLANS, NNUNET_CONFIG)
            rec["folder"] = folder
            rec["ok"] = rec["resolved"] == name and os.path.isdir(folder) and norm(folder).startswith(want)
        except Exception as exc:  # noqa: BLE001
            rec.update(ok=False, error=f"{type(exc).__name__}: {str(exc)[:300]}")
        out["datasets"][str(did)] = rec
    out["ok"] = out["cached_ok"] and all(r["ok"] for r in out["datasets"].values())
    return out


# ------------------------------------------------------------------------------------------------ commands
def cmd_verify(args, record):
    record["weights"] = verify_weights(args.weights_root, args.manifest)


def cmd_inspect(args, record):
    """Derive a candidate allowlist from restricted meta-device loads (weights_only=True). Each refused global becomes
    a proposed explicit pair {"pickled_name", "object"} (flagged as an alias when the names differ); the output status
    stays PENDING_REVIEW and nothing is approved. Stops on a refusal it cannot parse, on a global outside
    ALLOWED_ROOTS, or when an already-listed pickled name is refused again."""
    import pickle

    import torch
    record["weights"] = verify_weights(args.weights_root, args.manifest)
    base, _ = load_allowlist(args.allowlist, require_reviewed=False)
    entries = [dict(e) for e in base.get("entries", [])]
    ckpts = [rel for _, rel in load_manifest(args.manifest) if rel.endswith(".pth")]
    findings = []
    for rel in ckpts:
        path = Path(args.weights_root) / rel
        for _ in range(32):
            pairs = [resolve_entry({k: e[k] for k in ENTRY_KEYS}) for e in entries]
            try:
                with torch.serialization.safe_globals(pairs):
                    torch.load(str(path), map_location="meta", weights_only=True)
                findings.append({"checkpoint": rel, "loaded": True})
                break
            except pickle.UnpicklingError as exc:
                m = next((mm for mm in (r.search(str(exc)) for r in _GLOBAL_RES) if mm), None)
                if not m:
                    findings.append({"checkpoint": rel, "loaded": False, "unparsed_refusal": str(exc)[:2000]})
                    raise LauncherError("allowlist", f"unparsed refusal for {rel}; review manually") from exc
                name = m.group(1)
                if name.split(".")[0] not in ALLOWED_ROOTS:
                    findings.append({"checkpoint": rel, "loaded": False, "required_outside_roots": name})
                    raise LauncherError("allowlist", f"{rel} requires {name}, outside {ALLOWED_ROOTS}; review")
                if name in {e["pickled_name"] for e in entries}:
                    raise LauncherError("allowlist", f"{name} refused although allowlisted; review")
                obj = resolve_global(name)
                canon = canonical_name(obj)
                proposed = {"pickled_name": name, "object": canon}
                resolve_entry(proposed)          # the pair must be a genuine alias, else stop for manual review
                entries.append({**proposed, "alias": canon != name, "first_required_by": rel})
        else:
            raise LauncherError("allowlist", f"{rel}: too many refusals")
    proposal = {"schema": ALLOWLIST_SCHEMA, "status": "PENDING_REVIEW", "model": "total_mr",
                "entries": [{k: e[k] for k in ENTRY_KEYS} for e in entries],
                "review_notes": [e for e in entries if e.get("alias") or e.get("first_required_by")],
                "stack": installed_versions(), "reviewed_by": None, "review_date": None,
                "derived_by": "ts_mr_restricted_launcher.py inspect (meta-device, weights_only=True); "
                              "PROPOSAL ONLY - every entry needs explicit review (N9)",
                "findings": findings}
    Path(args.proposal_out).write_text(json.dumps(proposal, indent=2), encoding="utf-8")
    record["proposal"] = proposal


def cmd_run(args, record):
    record["weights"] = verify_weights(args.weights_root, args.manifest)
    allow, objs = load_allowlist(args.allowlist, require_reviewed=True)
    record["allowlist"] = {"path": str(args.allowlist), "schema": allow["schema"], "sha256": sha256_file(args.allowlist),
                           "entries": allow["entries"], "reviewed_by": allow["reviewed_by"],
                           "review_date": allow["review_date"], "stack": allow["stack"]}
    record["allowlist"]["checkpoints_bound"] = check_allowlist_checkpoints(
        allow, {w["path"]: w["sha256_actual"] for w in record["weights"] if w["path"].endswith(".pth")})
    if Path(args.output).exists():
        raise LauncherError("other", f"output already exists: {args.output}")
    # Bindings checked by nb2 when an output is restored from a checkpoint.
    if not Path(args.input).is_file():
        raise LauncherError("other", f"input NIfTI missing: {args.input}")
    record["input_sha256"] = sha256_file(args.input)
    build, build_sha = image_build_record()
    record["image_build"], record["image_build_sha256"] = build, build_sha
    record["configuration"] = run_configuration("total_mr", args.device, args.nr_thr_resamp, args.nr_thr_saving,
                                                record["launcher_sha256"], record["allowlist"]["sha256"],
                                                sha256_file(args.manifest))
    record["configuration_sha256"] = canonical_sha256(record["configuration"])
    record["software"] = software_fingerprint()
    record["engine_identity"] = engine_identity(record["software"], build)
    # Determinism policy before any CUDA work (the CUDA gate below already runs under it).
    determinism_preflight(record)
    record["determinism"]["applied_before_gate"] = apply_determinism_policy()
    if args.device != "cpu":
        gated(record, args.device)        # mandatory: no GPU inference without a passing CUDA gate
    else:
        record["gpu_evidence"] = gpu_evidence()
    if not args.allow_network:
        block_inet(record)
    record["network_blocked"] = not args.allow_network
    os.environ["TOTALSEG_HOME_DIR"] = str(args.weights_root)
    os.environ["TOTALSEG_WEIGHTS_PATH"] = str(Path(args.weights_root) / "nnunet" / "results")
    initialize_nnunet_like_totalsegmentator()
    res = nnunet_resolution(Path(args.weights_root) / "nnunet" / "results")
    record["nnunet_resolution"] = res
    if not res["ok"]:
        raise LauncherError("resolution", "nnU-Net does not resolve datasets 850/851 to the baked weights")
    import totalsegmentator.bin.TotalSegmentator as cli
    disable_totalsegmentator_telemetry(record)
    record["telemetry"]["config"] = telemetry_config_state(args.weights_root)
    enforce_determinism_in_nnunet(record)
    record_torch_loads(record)
    import torch
    if args.device != "cpu":
        torch.cuda.reset_peak_memory_stats()
    argv = ["TotalSegmentator", "-i", str(args.input), "-o", str(args.output), "--ml", "--task", "total_mr",
            "--device", args.device]
    if args.nr_thr_resamp is not None:
        argv += ["--nr_thr_resamp", str(args.nr_thr_resamp)]
    if args.nr_thr_saving is not None:
        argv += ["--nr_thr_saving", str(args.nr_thr_saving)]
    record["totalsegmentator_argv"] = argv
    baseline = registry_names()
    saved = sys.argv
    t0 = time.time()
    try:
        with torch.serialization.safe_globals(objs):
            record["registry_inside"] = registry_names()
            sys.argv = argv
            try:
                cli.main()
            except SystemExit as exc:
                if exc.code not in (0, None):
                    raise LauncherError("inference", f"TotalSegmentator exited with {exc.code}") from exc
            except LauncherError:
                raise                     # e.g. a determinism check inside the nnU-Net integration
            except Exception as exc:  # noqa: BLE001
                if is_unsupported_deterministic_op(exc):
                    raise LauncherError("determinism", f"operation without a deterministic implementation: "
                                                       f"{type(exc).__name__}: {exc}") from exc
                raise LauncherError("inference", f"TotalSegmentator failed: {type(exc).__name__}: {exc}") from exc
    finally:
        sys.argv = saved
        record["inference_s"] = round(time.time() - t0, 2)
    finish_determinism_record(record)
    peak = int(torch.cuda.max_memory_allocated()) if args.device != "cpu" and torch.cuda.is_available() else 0
    record["inference_device"] = {"requested": args.device, "cuda_peak_memory_allocated_bytes": peak,
                                  "gpu_used": peak > 0,
                                  "device_name": record.get("cuda_gate", {}).get("evidence", {}).get("device_name")
                                  if args.device != "cpu" else None}
    record["rendering_modules_loaded"] = rendering_modules_loaded()
    if args.device != "cpu" and peak == 0:
        raise LauncherError("cuda", "GPU requested but the inference allocated no CUDA memory (CPU fallback?)")
    after = registry_names()
    record["registry_restored"] = after == baseline
    if after != baseline:
        raise LauncherError("registry", "torch safe-globals registry not restored after the call")
    if not Path(args.output).exists():
        raise LauncherError("inference", "TotalSegmentator returned without writing the output")
    record["output_sha256"] = sha256_file(args.output)


def main(argv=None):
    p = argparse.ArgumentParser(prog="ts_mr_restricted_launcher")
    sub = p.add_subparsers(dest="cmd", required=True)
    ca = sub.add_parser("check-allowlist")
    ca.add_argument("--allowlist", required=True)
    ca.add_argument("--sha256", required=True)
    ca.add_argument("--install-to")
    ca.add_argument("--provenance")
    cg = sub.add_parser("cuda-gate")
    cg.add_argument("--device", default="gpu", choices=("gpu", "cpu"))
    cg.add_argument("--provenance")
    for name in ("verify-weights", "inspect", "run"):
        s = sub.add_parser(name)
        s.add_argument("--weights-root", required=True)
        s.add_argument("--manifest", required=True)
        s.add_argument("--provenance", help="write the provenance/record JSON here")
        if name in ("inspect", "run"):
            s.add_argument("--allowlist", required=True)
        if name == "inspect":
            s.add_argument("--proposal-out", required=True)
        if name == "run":
            s.add_argument("--input", required=True)
            s.add_argument("--output", required=True)
            s.add_argument("--device", default="gpu", choices=("gpu", "cpu"))
            s.add_argument("--nr-thr-resamp", type=int)
            s.add_argument("--nr-thr-saving", type=int)
            s.add_argument("--allow-network", action="store_true")
    args = p.parse_args(argv)
    record = {"launcher": "ts_mr_restricted_launcher", "launcher_sha256": sha256_file(__file__), "command": args.cmd,
              "TORCH_FORCE_WEIGHTS_ONLY_LOAD": os.environ.get("TORCH_FORCE_WEIGHTS_ONLY_LOAD"),
              "started_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}
    record["execution"] = execution_record()
    code = EXIT["ok"]
    try:
        {"verify-weights": cmd_verify, "inspect": cmd_inspect, "run": cmd_run,
         "check-allowlist": cmd_check_allowlist, "cuda-gate": cmd_cuda_gate}[args.cmd](args, record)
        record["status"] = "OK"
    except LauncherError as exc:
        record.update(status="REFUSED" if exc.kind in ("weights", "allowlist", "resolution", "cuda", "determinism")
                      else "FAILED",
                      error_kind=exc.kind, error=str(exc))
        code = EXIT.get(exc.kind, EXIT["other"])
    except Exception as exc:  # noqa: BLE001
        record.update(status="FAILED", error_kind="other", error=f"{type(exc).__name__}: {exc}",
                      traceback=traceback.format_exc()[-4000:])
        code = EXIT["other"]
    record["exit_code"] = code
    if getattr(args, "provenance", None):
        Path(args.provenance).write_text(json.dumps(record, indent=2, default=str), encoding="utf-8")
    print(json.dumps({k: record.get(k) for k in ("command", "status", "error_kind", "error", "exit_code")}))
    return code


if __name__ == "__main__":
    sys.exit(main())
