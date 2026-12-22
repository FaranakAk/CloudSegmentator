# IMPACT-Seg (MRI) for the harmonized workflow — internal validation

IMPACT-Seg 1.9.0 on KonfAI 1.9.0, Hugging Face `HCedric/IMPACTSeg@21c630b7987c70fac1bd5dd4613f5b3bab56a3d8`,
app `fine-3d`. Model ID `impact_seg` (SeriesNumber slot 18). The configuration is the pinned research one,
unchanged. **Internal research use only:** the SNOMED mapping is provisional and delivery is refused (see Limitations).

## Configurations (harmonized `twoVM.wdl` inputs only)

| Preset | Purpose | Differs from the default |
|---|---|---|
| [`inputs.impact_seg.internal_validation.json`](inputs.impact_seg.internal_validation.json) | Default: primary only, `uncertainty_mode` `none` | — |
| [`inputs.impact_seg.uncertainty_pilot.json`](inputs.impact_seg.uncertainty_pilot.json) | Internal research pilot with uncertainty | `inferenceParamsYaml: "uncertainty_mode: stack"`, `inferenceGpuType: nvidia-l4`, `inferenceGpuCount: 1`, `inferenceCpus: 4` |

Both use BINARY SEG, the committed provisional table as `snomedMappingPath`, radiomics and SR off, no delivery URIs, and
`inferenceRAM` 26. The WDL writes `inferenceParamsYaml` verbatim into `inference_params.yaml` and passes it to the nb2
papermill call with `-f`. With the pilot preset papermill injects `uncertainty_mode = "stack"`; the default injects
nothing, so the notebook default `none` applies. The value also enters the WDL fallback `run_id`.

Placeholders to fill per submission: the two image references (`<SEGMENTATOR_REGISTRY>…@sha256:<digest>`) and
`gitBranch` (the full commit SHA). `inferenceZones` keeps the WDL default (`us-east4-a/b/c`). Whether the backend can
place an L4 with 4 vCPU and 26 GB in those zones is a backend question (Google's predefined L4 machines are G2:
`g2-standard-4` has 16 GB and `g2-standard-8` has 32 GB). It is not decided by this model.

Resources measured locally on an RTX 4080 16 GB, device-level `nvidia-smi`, PyTorch cache included, on four series
(C01, MR035, MR044, MR069):

- GPU above the desktop baseline: `ens5mean` up to 9.8 GiB; the uncertainty run up to 12.5 GiB.
- Host RAM: cgroup peak 2.6 GiB for nb2; 1.4 GiB for the downstream analysis.
- nb2 time: 28–67 s per series with uncertainty.
- Temporary uncertainty storage: up to 0.33 GB per series.
- Boundary-B size: 5–35 MB per series.

## Primary segmentation

There is one primary segmentation: the official five-fold **probability-mean ensemble** (`ens5mean`). It runs as
`python -m konfai_apps infer <app> -i … -o … --gpu 0 --tmp_dir …`, with no `--set`, no preset, no
`-uncertainty` and no `--ensemble_models`.

- Without `-uncertainty`, KonfAI rewrites the app's `Concat` / `InferenceStack` configuration to `combine: Mean`,
  `reduction: Mean` (`konfai_apps/app_repository.py::_disable_uncertainty`).
- `fusion:MostConfident` then takes the arg-max of the mean probabilities with `ignore_classes` 115, 116, 127, 128
  and 129 suppressed.

Every run is checked against the validated records ([`impact_seg_launcher.py`](impact_seg_launcher.py) `run`):

- `Weights.json`: the fold SHA-256 values, in order.
- The `konfai-run.json` revision.
- The effective `Prediction.yml`: a semantic check, plus its CRLF→LF-normalized SHA-256 `c47d0f09…`, identical in
  all 115 research runs.
- `Plan.json`: the default plan. An out-of-memory re-plan, a coarser resample or a smaller patch is refused.
- The workspace application files, against the snapshot.
- Evidence that the run used `cuda:0`.
- The output's grid and labels.

A timeout, an out-of-memory failure or a non-zero exit fails the series. Nothing is retried with other settings.

**Residency.** During `ens5mean`, KonfAI keeps the weights of all five folds on the GPU at the same time when they
fit (`ModelComposite.keep_resident`; the log line `[KonfAI] VRAM: the 5 checkpoints stay on the device.`). The forward
passes still run **one member after another** for each patch batch, through one network whose weights are swapped,
and a running float32 sum gives the mean. If the copies do not fit, the members are reloaded for each forward
instead. Both ways are the official computation.

The optional fold mode is different: it runs **five separate processes**, one per fold (`--ensemble_models
foldK.safetensors`). Each one repeats preprocessing and I/O and holds a single set of weights.

## Boundary B (per series)

| Path under `<uid>/impact_seg/` | Content |
|---|---|
| `segmentations/<uid>.nii.gz` | `ens5mean` labels on the input grid (uint8). The only file nb3 converts. |
| `native/<uid>.mha` | The engine's `Output.mha`, byte for byte. Its SHA-256 is in `engine_run.json` and `output_record.json`. |
| `coverage/<uid>.nii.gz`, `coverage/coverage.json` | Coverage mask and record, for every series (see below). |
| `engine_run.json`, `label_map.json`, `output_record.json` | Launcher record, the 126 native IDs and names (gaps kept), hashes and identity. |
| `uncertainty_status.json` | Auxiliary state, always present: `disabled`, `pending`, `complete` or `failed` (stage and error). An unreadable or schema-invalid status is treated as `corrupted`: it is never trusted, and it is replaced. |
| `uncertainty/folds/fold_0.nii.gz` … `fold_4.nii.gz` | Only when the state is `complete`: standardized per-checkpoint labels. `fold_k` = stack channel k = `fold<k+1>.safetensors`. |
| `uncertainty/uncertainty_run.json` | Only when `complete`: execution and restoration provenance. |

The standardized NIfTI is made with a temporary SimpleITK NIfTI of the MHA, the shared
`segmentator_mri.save_on_input_grid` (grid within 0.1 voxel) and a voxel-for-voxel comparison with the MHA. A
suppressed ID, an ID outside the 126, or a label outside the model grid fails the series.

Checkpointing keeps two **units** per series, each a tar of exact files, so the MHA and all subfolders survive a
restore unchanged:

| Object under `<checkpoint_gcs>/<run_id>/seg/<uid>/` | Holds | Saved |
|---|---|---|
| `impact_seg.tar.lz4` (primary unit) | `segmentations/`, `native/`, `coverage/`, `label_map.json`, `output_record.json`, `engine_run.json` | once, by the attempt that computed it, before any auxiliary work |
| `impact_seg_uncertainty.tar.lz4` (auxiliary unit) | `uncertainty_status.json` (state `complete`) and `uncertainty/` | once its state is `complete`; `pending`, `failed` and `disabled` are never saved |

Each unit carries `checkpoint_unit.json` (schema `cloudsegmentator.impact_seg.checkpoint_unit/1`) written by its
producer: the ledger attempt id and start, the execution record of the engine calls that produced it, the identities,
the exact inventory and file hashes and, for the auxiliary unit, the primary unit it is bound to (`primary_unit`:
`record_sha256`, `payload_sha256`, `generation`, `producer_attempt_id`). The notebook (not the image) does this; the shared checkpoint helper is used unchanged.

- **Restore**: a unit is merged only after its archive (the listed generation, size, MD5, CRC32C), member paths, record,
  inventory, payload hashes, identities, producer (an earlier attempt with a ledger record; object and save times
  consistent with it) and binding verify. An auxiliary unit's binding must name the accepted primary unit exactly: all
  four fields present, well formed and equal, and no other field. Anything else, including objects of another series or
  name, is isolated (not merged, recorded) and recomputed; a rejected auxiliary unit leaves the accepted primary unit
  accepted.
- **Save**: a unit is uploaded only when this attempt's recorded engine calls produced it (`if_generation_match` on the
  generation this attempt knows), then read back by that generation (archive, record and payload). A restored,
  unchanged unit is never uploaded again, so its producer stays its own. Hash equality never counts as computation.
- **Evidence**: every save, read-back, rejection and failure is journalled per attempt
  (`<run_id>/evidence/impact_seg/<attempt id>.json`). The final attempt copies the listing with generations, the unit
  records, the read-backs, every journal and an attribution per unit into `engine_provenance.json`
  (`checkpoint_evidence`). A unit whose generation, read-back, payload, producer or binding does not check out is
  `attributed: false`.
- **Finalization** (once, in that order): failed read-backs of this attempt's units are retried; the journal is sealed
  and uploaded (`if_generation_match` on its last generation) and read back at the generation the upload created; then
  the final listing is taken, so it shows that generation. Attribution, the inference ledger check and the earlier
  journals are read from that listing. `checkpoint_evidence` holds the exact uploaded journal text
  (`final_journal_text`, its SHA-256 and generation in `finalization.final_journal`), `finalization.status`
  (`complete`, or `incomplete` with problem codes such as `journal_upload_failed`, `journal_readback_failed`,
  `final_listing_failed`, `journal_generation_changed`, `ledger_record_changed`) and, apart from the snapshot, anything
  recorded after the seal (`diagnostics_after_snapshot`). nb2 writes nothing to the checkpoint prefix after the seal.
- Log lines per series: `  [unit] <uid> impact_seg primary computed|rejected_recomputed|restored_validated …` and
  `  [unit] <uid> impact_seg uncertainty computed|recomputed|restored_validated|disabled|failed …`; a fully restored
  series also prints `  restored from checkpoint (validated); uncertainty <state>`, a series whose primary was
  computed in this attempt `  impact_seg: <s>s primary computed …`, and a series whose primary was restored but whose
  uncertainty ran `  partially restored: primary restored_validated, uncertainty <state> …`.
- **GPU memory**: `nvidia-smi` is polled every second (`engine_provenance.json` `gpu_memory`): GPU identity and total,
  every sample with its time and phase (`<uid>/coverage`, `<uid>/primary`, `<uid>/uncertainty`), the sample count,
  failed polls and the sampled peak. It is a device-level sampled peak, not the PyTorch allocator peak.

Tests: `tests/test_impact_seg_nb2_checkpoint_units.py` runs whole notebook attempts in the built image against a local
GCS stand-in (`tests/nb_harness.py`, `tests/fake_gcs.py`), with no model, GPU or network; its `Sampler` and `Binding`
classes run anywhere.

Primary and auxiliary outputs are validated separately (`validate_primary`, `validate_auxiliary`):

- A restored primary is reused only if it matches the current input and **inference identity**: the launcher,
  restoration, common and nb2 modules, the shared `segmentator_mri.py`, the snapshot manifest, the effective
  configuration, the label map, and `C.inference_build_sha256` (base image, Dockerfile, inference and system locks and
  installed packages, inference code, vendored geometry). Otherwise the primary is re-run. The uncertainty mode and
  the downstream analysis code (the `analysis` section of `image_build.json`) are not part of it.
- The validated primary unit is saved before any auxiliary work; the auxiliary unit after a successful completion.
- A restored auxiliary output is kept only if it is `complete` and matches this primary, input and **auxiliary
  identity** (method, effective uncertainty configuration, ordered checkpoints, restoration module, KonfAI restoration
  sources). Anything else is removed and recomputed without repeating the primary: `pending`, `failed`, tampered, or
  of another mode.
- An auxiliary failure records `failed` and keeps the valid primary and coverage. A failed primary is never
  delivered.
- A mode switch keeps the primary. Switching to `none` removes the auxiliary output and records `disabled`. Switching
  to `stack` or `folds` runs only the auxiliary work for the new mode.
- Auxiliary outputs are staged in the work folder and moved into place only after every check passes. The final gate
  turns an invalid auxiliary output into `failed` and leaves a valid primary in place.
- `engine_provenance.json` → `uncertainty` records the cohort-level states and failures.

## Coverage

`impact_seg_launcher.py coverage` applies KonfAI's own `Canonical` and `Resample` transforms (1.5/1.5/2.0 mm,
`align: extent`, fill 0) to a zero volume, then applies their inverses to a ones volume. Nonzero means covered. No
model is involved; this takes about 1 s on CPU.

- **Predicted coverage.** This engine-transform mask is the coverage of record. The vendored geometric
  reconstruction (`ims_geometry.coverage_masks`) is also computed, and its disagreement is recorded: 0 voxels on 68
  of 70 research inputs, and 1–2 boundary voxels on the other 2.
- **Empirical check.** After inference, nb2 requires background in every uncovered voxel of the output, and of every
  fold in fold mode. This checks consistency with the engine's behaviour; it does not prove the mask. The mask
  equalled the stored research mask on s0751 (2.57 % uncovered).

Predictions are never altered to compensate for uncovered voxels. `coverage.json` records:

- covered and uncovered counts and fractions;
- the native, canonical and model grids;
- whether the canonical mapping is an exact signed permutation or an oblique world-space resample;
- the obliquity;
- the patch count.

## Optional within-model uncertainty (`uncertainty_mode`, default `none`)

Enable it with `inferenceParamsYaml: "uncertainty_mode: stack"`. No WDL change is needed; the parameter also changes
the WDL `run_id`.

- **`stack` (optimized).** After the unchanged primary, one separate official
  `konfai-apps infer <app> -uncertainty` run (`impact_seg_launcher.py run-uncertainty`).
  - **Checks:** the effective configuration (LF SHA-256 `4eb4be28…`, Concat, `InferenceStack` in Seg mode, uint8, the
    same patching, resampling and `ignore_classes`), `Plan.json`, and `Weights.json`, which must list the five
    checkpoints in order.
  - **The stack:** five uint8 channels on the model grid of KonfAI's forward transforms (size, spacing, origin and
    direction), `konfai_members = 5`, supported IDs only.
  - **Restoration:** [`impact_seg_restore.py`](impact_seg_restore.py) restores each channel with KonfAI's own
    `Resample.inverse` and `Canonical.inverse`, with fresh attributes per channel; the KonfAI source files are pinned.
  - **What is kept:** `InferenceStack.mha` and the official vote stay in the work folder; only their hashes and sizes
    are recorded. On C01, the recorded stack restored this way equals the five real standalone Linux fold outputs
    voxel for voxel (launcher test `test_replay_c01_equals_real_standalone_folds`).
- **`folds` (validation reference).** Five standalone single-fold runs. Only when chosen explicitly; a `stack`
  failure never falls back to it.

Both modes write the same `uncertainty/` (fold masks plus `uncertainty_run.json`). The status file lists each mask
with its channel, checkpoint name and SHA-256, output file and mask SHA-256.

**Downstream fold agreement (CPU).** [`impact_seg_analysis.py`](impact_seg_analysis.py) runs on an extracted
Boundary-B tree, in the analysis venv or an environment with the same versions. Results are written outside the tree.

```
python impact_seg_analysis.py derive --model-dir <bb>/<uid>/impact_seg --out-dir <outside>/<uid>
python impact_seg_analysis.py cohort --boundary-b <bb> [--expected-uids <uids.txt>] [--out-dir <outside> [--derive]]
```

**Batch verification (`cohort`).** It needs only the extracted archive, plus an optional independent expected-UID
list. That list is a JSON list or one UID per line. Take it from the batch manifest, not from the archive, so series
that failed before nb2 are included.

- **Primary checks**, per series:
  - the record hashes;
  - `reference.nii.gz` equal to the recorded input;
  - the validated label map;
  - the mandatory coverage mask and record: hashes, status, input binding, binary uint8, uncovered count, and the
    same grid as the segmentation.
- **Auxiliary class**, per series: `disabled`, `pending`, `failed` (with details), `complete` (fully verified) or
  `corrupted` (unreadable, inconsistent, bound to another primary, or a `complete` claim that fails verification).
- **Batch checks:**
  - missing, unexpected and duplicate UIDs;
  - expected series absent from the archive's own `requested` list;
  - `engine_provenance.json` series lists (`delivered` + `failed` = `requested`, `delivered` = present) and
    uncertainty states against what is present.
- **Verdicts:** `primary_complete` and `uncertainty_complete`. `disabled` is the valid class when uncertainty was not
  requested. The exit status is 0 only when `uncertainty_complete` holds.
- **Output:** `cohort_status.json` in `--out-dir`. With `--derive`, every verified `complete` series is also derived.

- **Inputs:** only the retained standardized masks, coverage and records. It refuses a state other than `complete`,
  any hash that differs from its record, a different grid, or an output folder inside Boundary B.
- **Computation:** the validated [`impact_seg_derive.py`](impact_seg_derive.py), unchanged (vendored
  `ims_analysis.py`). It writes `max_vote_count.mha` (0 = uncovered), `per_structure.csv` (all 126 labels),
  `pairwise.csv` and `summary.json`, with members named fold1..fold5 in the validated order.
- **Record:** `analysis_record.json` holds the input bindings and the analysis code and dependency identities.

## Terminology (nb3 interface; codes are assigned by the coordinating session)

nb3 needs a mapping CSV, either baked into `snomed_mappings/` (see its README) or passed as `snomedMappingPath`:

- One row per label, keyed by `label_name` (the native names in `label_map.json`). Every present label must map,
  or no SEG is written.
- `MappingStatus` on every row.
- The 15 columns `SegmentedPropertyCategoryCodeSequence`, `SegmentedPropertyTypeCodeSequence`,
  `SegmentedPropertyTypeModifierCodeSequence`, `AnatomicRegionSequence` and `AnatomicRegionModifierSequence`, each
  with `.CodingSchemeDesignator`, `.CodeValue` and `.CodeMeaning`. Unused columns are left empty.
- Optionally `recommendedDisplayRGBValue`.

It also needs `snomed_mapping_status.json` (`sha256`, `status`, `source`) and, for delivery,
`snomed_mapping_approval.json` bound to the effective mapping's SHA-256. nb3 takes coding-scheme designators as given:
category `SCT 91723000 Anatomical Structure`, and the `99IDCMRAC` / `99IDCMRN` type codes, need no shared change.

The image bakes no table. For internal validation the coordinating session's table
(`snomed_mapping_impact_seg.IDCMR_TEMP.PROVISIONAL.csv`) is passed to nb3 as `snomedMappingPath`. The Boundary-B archive
then carries no `snomed_mapping.csv`, so the effective table is the override alone (`bundled_rows` 0 in
`run_summary.json`). A label without a row stops that series' SEG rather than falling back to another table. Before a
run, check that the override has exactly the 126 names in `label_map.json`. nb3 marks the run provisional and refuses
bucket or DICOM-store delivery.

## Environments and build

- **Inference venv:** the validated Windows versions (`lock/inference.pins.txt`, without colorama).
- **Analysis venv:** numpy 2.5.5, scipy 1.17.1, SimpleITK 2.5.8.
- **System Python:** SimpleITK 2.5.8 added to the base image.

`lock/build_linux_lock.py` writes the hashed Linux locks. Run it inside the pinned base image, with network access:

```
docker run --rm -v <this folder>/lock:/lock imagingdatacommons/cloudsegmentator-base@<BASE_DIGEST> python3 -B -I /lock/build_linux_lock.py
```

It resolves each `*.pins.txt` with pip's resolver on the image's platform (PyPI, plus the PyTorch cu126 index for the
inference venv). It then writes `<lock>.linux.lock.txt`: every wheel pinned by version and SHA-256, the indexes
named. It also writes `linux_lock_record.json` and fails if a pinned version or a validated hash changes. The resolver
adds 19 Linux-only torch dependencies (CUDA 12.6 wheels, cuda-bindings, triton 3.8.0). The analysis and system locks
add nothing.

The [`Dockerfile`](Dockerfile) needs:

- a pinned `BASE_DIGEST`;
- the three `lock/*.linux.lock.txt` files;
- the snapshot under `weights/hf/` ([weights/README.md](weights/README.md)), copied as ordinary files.

It installs each venv with `--no-deps --require-hashes` and runs `pip check`. It verifies every snapshot file, runs
`verify-install` and a CPU coverage self-test, and writes `image_build.json`.

For a release-like build, the context is the committed folder plus the snapshot, which is not tracked:

```
git archive <commit> workflows/models/impact_seg | tar -x -C <ctx>
cp -r weights/hf <ctx>/workflows/models/impact_seg/weights/
docker build --build-arg BASE_DIGEST=<digest> --build-arg GIT_HASH=<commit> --build-arg SOURCE_STATE=clean <ctx>/workflows/models/impact_seg
```

For uncommitted sources, pass `SOURCE_STATE=uncommitted` and `SOURCE_TREE_SHA256`, computed as in
`../totalseg_mr/Dockerfile`.

**Network input check.** Before inference, `impact_seg_launcher.py coverage` builds the network input with KonfAI's
own reader, Canonical and Standardize. It refuses the series only if the result is non-finite: for example a constant
orthogonal image, or a scale factor that overflows float32. Stored NaN or infinite values are not refused, because the
reader turns them into 0. nb2 records both counts.

**Line endings.** `.gitattributes` keeps every text file LF and stores the two vendored files byte for byte
(`-text`). `vendor/ims_geometry.py` is CRLF, as validated, so its SHA-256 holds on any checkout.

**Platform.** On C01 the Linux image's `ens5mean` differs from the Windows research run in 21 of 5,324,800 voxels,
all on label boundaries. Each platform repeats itself exactly. Compare Linux outputs only with Linux references.

## Limitations

- **Terminology.** The terminology is the coordinating session's temporary `IDCMR_TEMP` table, marked provisional.
  nb3 marks every SEG provisional and refuses delivery. This is internal research output, not for release.
- **Validation scope.** Validation covered C01 and three cohort series (largest native grid, largest model grid,
  greatest coverage loss), on one local GPU. The resource figures are not a cohort-wide bound.
- **Grid regularization.** Source slice positions are regularized by nb1. On MR035 the source slices are 1.4999918 mm
  apart against the grid's 1.5 mm, a drift of up to 0.0015 mm, or 0.001 voxel. This is within the shared 0.1-voxel
  criterion, and voxel identity holds.
- **Failure reporting.** Auxiliary failures are reported inside the archive (`uncertainty_status.json`,
  `engine_provenance.json`) and in the output notebook. The WDL has no separate declared output for them.

## Tests

```
IMPACT_SEG_IMS_ROOT=<research tree> <python with nibabel, SimpleITK, scipy> -m unittest discover -s workflows/models/impact_seg/tests -p "test_impact_seg_nb2.py"
IMPACT_SEG_IMS_ROOT=<research tree> <inference venv python> -m unittest discover -s workflows/models/impact_seg/tests -p "test_impact_seg_launcher.py"
```
