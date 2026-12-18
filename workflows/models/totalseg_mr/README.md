# TotalSegmentator MRI (`total_mr`): internal validation only

An independent integration of TotalSegmentator's MRI task into the harmonized workflow. It does not
change the CT TotalSegmentator notebook, presets, SNOMED table or image.

**Status:** Stage 1A code, the Stage 1A follow-up, the Stage 1B-0 corrections and Stage 1B-3 (N9 reviewed allowlist, build fixes). Not validated on Terra and not published. The image must be built privately, with the reviewed allowlist (`allowlists/`) for inference to be possible.

| File | Purpose |
|---|---|
| `Notebooks/inference.ipynb` | nb2: mandatory CUDA gate, input check, restricted TotalSegmentator, output and checkpoint-restore validation (bound to input, weights, configuration, image build and GPU evidence), Boundary-B archive |
| `ts_mr_restricted_launcher.py` | hash-verified weights, forced `weights_only`, reviewed `(object, pickled_name)` allowlist, no network, telemetry off (MR only), deterministic inference policy (verified at every prediction call), CUDA gate, GPU/driver/CUDA evidence and software fingerprints for run manifests; `inspect` proposes an allowlist (never approves); `check-allowlist` installs a reviewed one at build time; `cuda-gate` runs the gate on its own |
| `weights_sha256.txt` | SHA-256 of the 12 files of v2.5.0-weights Datasets 850/851 (relative to `TOTALSEG_HOME_DIR`) |
| `allowlist.PENDING.json` | placeholder (schema /2); `run` refuses until a REVIEWED allowlist for the image's torch/numpy is installed |
| `allowlists/` | reviewed allowlists (see its README): `total_mr_torch2.14.0+cu130_numpy2.5.3.REVIEWED.json` (N9, bound to the two MRI checkpoints) |
| `Dockerfile` | FROM the digest-pinned CT TotalSegmentator image + MRI weights + launcher + optional reviewed allowlist + SNOMED mapping; `send_usage_stats=false` in the MRI layer; `image_build.json` (variant B) |
| `Dockerfile.t3_c59be95b` | CS-RC T3 variant A′: the final image B (local tag or registry reference, plus its image ID) and a hash-pinned TotalSegmentator c59be95b wheel with verified build provenance (`--no-deps --no-index`); never published |
| `t3_wheels/` | where that wheel and its provenance record are placed for a local build (both git-ignored) |
| `shared_wheels/` | where the hash-pinned `uharfbuzz==0.56.0` wheel for the shared MRI layer is placed (decision D-T3-U = U2; git-ignored) |
| `inputs.totalseg_mr.internal_validation.json` | preset: registry, image digest and commit are placeholders; the pinned output-conversion image is the one tested for uncompressed SEG (B7); delivery disabled; binary, uncompressed SEG |

## Rules

- **Which series.** Scientific suitability (sequence, contrast, body region, regular slice spacing) is decided during cohort preparation, as for CT. The workflow itself checks only what it needs:
  - *nb2, input:* exactly one 3-D scalar NIfTI per series, with geometry ITK can represent and no intensity scale factor below 1 (TotalSegmentator rounds the scaled image to whole numbers).
  - *nb2, output:* the native mask must lie on the input grid (≤ 0.1 voxel) before it is saved, as integers, with the input geometry.
  - *Native and standardized prediction:* `total_mr/segmentations/<uid>.nii.gz` is the standardized mask (input image header, integer labels, no NIfTI extensions) that nb3 converts. `total_mr/native/<uid>.nii.gz` is TotalSegmentator's own file, byte for byte (including its label-table extension); it is not converted, and its SHA-256 must match `output_record.json` and the launcher record, also after a checkpoint restore.
  - *nb3, all MRI models:* every source file belongs to the series, no SOP Instance UID repeats, the number of files equals the IDC index, and the image and the mask lie on the source DICOM grid (0.1 voxel). A failure is recorded and that SEG is not written. Offsets are in `run_summary.json` under `mri_checks`.
  - The shared checks are in [`common/Notebooks/segmentator_mri.py`](../../common/Notebooks/segmentator_mri.py), which defines the criterion; nb2 adds only the TotalSegmentator intensity rules.
- **Model registration.** `total_mr` is listed in nb3's `MRI_MODEL_IDS` (SNOMED approval fails closed); `workflows/common/tests/test_segmentator_mri.py` fails if an MRI preset's model is not listed.
- **IDC release.** This image and `cloudsegmentator-output-conversion-mr` carry idc-index-data 25.1.1 (IDC v25). CT images are unchanged.
- **GPU.**
  - Before any series, nb2 runs the launcher's CUDA compatibility and computation gate: a visible device, a torch build covering its architecture, driver CUDA ≥ runtime CUDA, and synthetic matmul/conv3d/fp16 results checked against CPU. A failed gate stops the notebook.
  - Every GPU run repeats the gate and must show CUDA memory use by the inference.
  - CPU inference needs `allow_cpu_inference = True` (local debugging only).
- **Deterministic inference** (Stage 1B-5d; policy `cloudsegmentator.ts_mr_determinism/1`, `INFERENCE_DETERMINISM` in the launcher, mirrored in nb2).
  - The launcher sets `CUBLAS_WORKSPACE_CONFIG=:4096:8` when it is imported, before torch can initialise CUDA. A different value already present is refused.
  - `run` applies `cudnn.benchmark=False`, `cudnn.deterministic=True` and `torch.use_deterministic_algorithms(True, warn_only=False)` before the CUDA gate.
  - nnU-Net's `nnUNetPredictor.__init__` turns `cudnn.benchmark` back on for CUDA devices. The launcher wraps it, re-applies the policy, and refuses any other change.
  - The effective settings are verified at entry and exit of every `predict_sliding_window_return_logits` call and after the TotalSegmentator call. Any deviation fails the run (exit 9).
  - An operation without a deterministic implementation also fails the run (exit 9). Nothing falls back to a non-deterministic kernel.
  - The policy is part of the run configuration (schema `/2`), so the configuration hash differs from every earlier (benchmarking-on, schema `/1`) run. The verified settings are in `restricted_loading.json` under `determinism`.
- **Outputs.** Fresh and checkpoint-restored outputs are validated against all of the following, and invalid ones never enter the Boundary-B archive:
  - label map and input grid;
  - launcher and allowlist provenance;
  - output hash (native and saved mask, `output_record.json`);
  - the current input NIfTI hash, weight hashes, run-configuration hash (including the determinism policy) and image build;
  - the launcher's verified determinism record: requested policy, effective settings at every prediction call and at the end. Outputs from the earlier benchmarking-on configuration have none and are rejected;
  - CUDA gate and GPU use.
- **SNOMED mapping.**
  - Never stored in this repository. The operator places it in `snomed_mappings/` (git-ignored) before a private build: the CSV, its status file, and an approval record only once approved.
  - nb3 refuses GCS upload or DICOM-store import unless the SHA-256 of the **effective** mapping (bundled table plus any override) is explicitly approved (shared change S9).
  - For MRI model IDs, missing governance or MappingStatus always counts as provisional.
- **Experimental repeats.** nb2 `experimental_repeat = True` (local) or submissions with `checkpointGcsPath` empty (Terra, the preset default) make every repeat a fresh launcher execution: nothing is restored from or saved to a checkpoint. Each launcher invocation records its own execution ID, which a restored output keeps.
- **Image identity.** Docker's `.Id` depends on the image store: with the containerd store (Docker Desktop default) it is the OCI index or manifest digest, not the config digest. Stage 1B-3 records the OCI index, platform manifest and config digests separately, each verified from the exported image content.
- **Source provenance.** Builds pass `GIT_HASH` (base commit), `SOURCE_STATE` (`clean`/`uncommitted`) and, for uncommitted work, `SOURCE_TREE_SHA256` (see the Dockerfile header). `PATH_TO_DOCKERFILE` is a repository path, never a commit URL.
- **Telemetry.** The inherited `config.json` is set to `send_usage_stats=false` in the MRI layer. The launcher additionally replaces TotalSegmentator's usage senders with no-ops and blocks outbound sockets.
- **DICOM SEG.** The first MRI validation uses binary, uncompressed SEG (`--compress none`), verified for the pinned output-conversion image `c3f0ffa7…`. Known limitation: dcmqi omits `SpatialLocationsPreserved` in the SEG frames.
- **Images.** No CI job builds or pushes these images. A public push of any image containing MRI weights needs the separate release gate (G-REL).
  - Images built before Stage 1B-5d carry the benchmarking-on launcher. They stay as they are, as the record of that configuration. Their outputs are never relabelled as deterministic, and nb2 from Stage 1B-5d on does not accept them.

Design and test records are kept outside the repository (the `cloudsegmentator_validation/integration_planning`
folder: `stage0/`, `stage1a/`, `stage1a_followup/`, `stage1b_image_inspection/`, `stage1b0/`, `stage1b0_prefreeze/`).
