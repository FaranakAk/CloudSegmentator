# IDC MRI cohort v2: selection and QC reproducibility package

This package lets you verify, retrieve and re-derive an MRI cohort from the NCI Imaging Data Commons (IDC), release v25. The cohort was selected to compare TotalSegmentator MRI, MRSegmentator, VIBESegmentator and IMPACT-Seg.

It holds the scripts, configuration and records of the study, and is separate from the CloudSegmentator application code. **No image data, model weights or segmentation results are included, and no segmentation has been run on this cohort.**

## Start here

| I want to… | Go to |
|---|---|
| **Read the scientific report** | [docs/Scientific_report.md](docs/Scientific_report.md) (evaluation plan: [docs/Evaluation_handoff.md](docs/Evaluation_handoff.md)) |
| **Retrieve and verify the final cohort** | [Route 1](#route-1-verify-and-retrieve-the-64-locked-volumes): check the lock, download the 64 locked series from IDC, convert and check them |
| **Reproduce the cohort selection process** | [Route 2](#route-2-re-derive-the-cohort): rebuild the inventory, classification, characterization and sampling frame, then replay the draw and replacements |

| | |
|---|---|
| Lock | `idc-mri-cohort-C-lock-1`, [cohort_lock.json](cohort_design_v2/05_cohort_selection/lock/cohort_lock.json), SHA-256 `66d7a24027030da5ca2c21c210dcd6f0418d103973ac474dc5b8733fab2336dd` |
| Cohort | 64 MRI volumes (20 same-study T1/T2 pairs), 44 collection-scoped patients, 22 collections; abdomen and pelvis. Half of the patients come from IDC collections with a documented or inferred correspondence to TotalSegmentator MRI training sources (`provenance = ts_source_collection`), half from other collections (see note below) |
| Evaluation data | The 64 rows of [cohort_lock_manifest.csv](cohort_design_v2/05_cohort_selection/lock/cohort_lock_manifest.csv) only. The 6 rejected or superseded volumes are listed in [rejected_and_superseded.csv](cohort_design_v2/05_cohort_selection/lock/rejected_and_superseded.csv) |
| Data licences | Locked series: CC BY 3.0 and 4.0. The population-wide metadata records also include one CC BY-NC 4.0 collection and one NLM-licensed collection. Attribution is required, and the Apache-2.0 code licence does not cover data-derived records: see [DATA_ATTRIBUTION.md](DATA_ATTRIBUTION.md) |
| Contents and omissions | [PACKAGE_CONTENTS.md](PACKAGE_CONTENTS.md) |

**Training-source provenance is collection-level only.** The study identified 18 such collections in IDC v25: 15 by documented correspondence and 3 by inferred correspondence. No training series could be identified by DICOM UID. A `ts_source_collection` volume is therefore not confirmed to have been used in training. An `other_collection` volume is not confirmed to be training-independent. In the study records, the label `ts_source_collection` and phrases such as "training-source collection" have this collection-level meaning.

## Layout

```text
README.md  PACKAGE_CONTENTS.md  DATA_ATTRIBUTION.md
docs/                          report, evaluation handoff, figures and their data
environment/                   pinned package sets (see environment/README.md)
tools/verify_lock.py           checks the lock, the freeze and (optionally) local image files
tools/replay_selection.py      replays the frozen draw and the recorded replacements against the lock
cohort_design_v2/
  01_model_characterization/   model versions, training data and IDC overlap (findings; raw captures omitted)
  02A_population_inventory/    the complete IDC v25 MRI inventory (idc-index 0.13.7)
  02B1a_anatomical_metadata_exploration/
  02B1b_anatomical_classification/   rule-based anatomical classification v0.3
  02B1c_interpretation_audit/  blinded AI audit of the v0.2 classification (case key omitted)
  03_integrated_characterization/    acquisition characterization, duplicate check, frozen DICOMweb sample
  04_cohort_design/            sampling frame, design C, frozen protocol, seed and draw code
  05_cohort_selection/         draw, retrieval, technical QC, visual QC, replacements, lock
```

Each step folder has its own report. Inside `cohort_design_v2/`, the paths are those of the original project, and the scripts resolve them relative to their own location.

## Setup

The study ran on Windows 11 x64 with CPython 3.12.10. Other platforms are untested.

The setup below uses Windows paths; on Linux or macOS use `.venvs/<name>/bin/python`. Run everything from this folder.

```bash
python -m venv .venvs/cohortchar-idc25
.venvs/cohortchar-idc25/Scripts/python -m pip install -r environment/cohortchar-idc25/pip_freeze.txt   # idc-index 0.13.7, idc-index-data 25.1.1
python -m venv .venvs/convert
.venvs/convert/Scripts/python -m pip install -r environment/conversion_requirements.txt              # only for route 1, step 3
```

Below, `PY` stands for `.venvs/cohortchar-idc25/Scripts/python -I -B`.

## Route 1: verify and retrieve the 64 locked volumes

| Step | Command | Result |
|---|---|---|
| 1. Check the records (no download) | `PY tools/verify_lock.py` | Lock hash, 16 locked records, 15 frozen design files, manifest consistency |
| 2. Retrieve the series (1.23 GB, 3,108 files, public AWS bucket, anonymous) | `PY cohort_design_v2/05_cohort_selection/scripts/01_retrieve.py cohort_design_v2/05_cohort_selection/selection/active_cohort_manifest.csv` | Files in `data/raw/idc_cohort_v2/`; every file checked against the bucket's size and MD5; record in `05_cohort_selection/retrieval/download_*_active_cohort_manifest.csv` |
| 3. Convert and run the automated checks | `.venvs/convert/Scripts/python -I -B cohort_design_v2/05_cohort_selection/scripts/02_convert_and_check.py cohort_design_v2/05_cohort_selection/selection/active_cohort_manifest.csv` | NIfTI in `data/derived/idc_cohort_v2/nifti/`, no resampling; results in `technical_qc/technical_qc_*_active_cohort_manifest.csv` |
| 4. Check the files | `PY tools/verify_lock.py --data` | DICOM series hashes and NIfTI SHA-256 against the lock |

**About step 4:**
- The DICOM check is exact.
- The NIfTI hashes were recorded with pydicom 3.0.2, SimpleITK 2.5.7, nibabel 5.4.2 and numpy 1.26.4. Other versions can change the file bytes without changing the image. **A differing NIfTI hash is not, on its own, a failure, and a matching voxel hash alone is not equivalence.** To establish equivalence, check both:
  - **voxel values:** `pixel_sha256` in the new technical QC table equals the lock manifest;
  - **spatial geometry:** dimensions, spacing, orientation, extent and position in the new technical QC table equal the recorded [technical_qc_final_cohort.csv](cohort_design_v2/05_cohort_selection/technical_qc/technical_qc_final_cohort.csv).

  `PY tools/verify_lock.py --data --qc cohort_design_v2/05_cohort_selection/technical_qc/technical_qc_volumes_active_cohort_manifest.csv` does both comparisons, using the table that step 3 writes. It was tested against the study's recorded conversion outputs, not against a fresh conversion.

`data/` is git-ignored. The lock manifest lists every series by `SeriesInstanceUID` and `crdc_series_uuid`, with its licence and DOI. The IDC viewer or `idc-index` also work for single series.

## Route 2: re-derive the cohort

These steps are deterministic: rules, frozen inputs and one frozen seed. The four large intermediate parquet files are not stored here; each is rebuilt and checked by hash. Run the commands in this order.

| Step | Commands (`PY` + script) | Check |
|---|---|---|
| 2A inventory | `cohort_design_v2/02A_population_inventory/scripts/01_extract_population.py` (local idc-index tables; the side tables are fetched once from IDC's public bucket if not cached) | `idc_mri_population.parquet` = `329c2a2c…f410b`; the script runs its own join and count checks |
| 2B.1b classification | `…/02B1b_anatomical_classification/scripts/01_classify.py`, then `…/tests/test_classification.py` (the tests read the parquet that `01_classify.py` writes) | `idc_mri_anatomical_classification_provisional.parquet` = `1e9b2335…4713`; 47 tests |
| 3 characterization | `…/03_integrated_characterization/scripts/test_rules.py`, `01_characterize.py`, then `04_duplicate_check.py` (it adds a column to the same file) | `idc_mri_integrated_characterization.parquet` = `42ee48b9…37bd` |
| 4 sampling frame | `…/04_cohort_design/scripts/01_candidate_frame.py`, `02_feasibility.py`, `test_draw.py` | `candidate_sampling_frame.parquet` = `45c549a1…f49c` and `tables/same_study_t1_t2_pairs.parquet` = `d16dae42…a3a7`; `PY tools/verify_lock.py` confirms the whole freeze |
| 5 selection replay | `PY tools/replay_selection.py` | The draw equals the initial manifest. Rounds 1 and 2 pick exactly the logged replacements. The final state equals the lock |

The full hashes are in [PACKAGE_CONTENTS.md](PACKAGE_CONTENTS.md) and in each step's `_common.py`.

**Run order and refusals.**
- Steps 2B.1a (`02B1a_…/scripts/00`–`06`) and the figure and table scripts of each step regenerate the reports' tables. They are not needed for the chain above, which reads the committed 2B.1a outputs.
- `04_cohort_design/scripts/05_run_selection.py` refuses to run again: there is no new draw. Use `replay_selection.py`.
- `03_integrated_characterization/scripts/02_dicomweb_sample.py` refuses to run again. The network sample it took is kept in `03_integrated_characterization/dicomweb/`.

### Replay versus re-review

| Part | How it can be reproduced |
|---|---|
| Inventory, classification, characterization, sampling frame, draw, replacement order | **Exactly**, by the commands above |
| Technical QC (conversion, geometry, missing slices, pairing) | Exactly, after route 1: the frozen, automated checks of `02_convert_and_check.py` |
| Visual QC: what was rejected and why | **Replayed, not re-judged.** The AI screening answers and the researcher's decisions are kept as records. `replay_selection.py` takes the rejections from `replacement_log.csv` |
| Visual QC itself | **Not reproducible.** It was a subjective judgment. The blinded AI review (ChatGPT, Temporary Chat) and the researcher review could be repeated with the kept instructions and templates, but another reviewer may answer differently. It was screening plus researcher decisions, **not expert anatomical validation** |
| 2B.1c audit comparison | Not reproducible from this package: it needs the private comparison key (see PACKAGE_CONTENTS.md) |

## Tests run for this package

These were run on 2026-12-15 on the study machine, with the study's existing environments (not freshly installed ones):

| Test | Result |
|---|---|
| `tools/verify_lock.py` | Pass. With the study's local data (`--data`): 64/64 DICOM series and 64/64 NIfTI hashes match |
| `tools/verify_lock.py --qc` | Pass on the study's recorded conversion outputs (initial and both replacement rounds, combined). It fails, as intended, on a copy with one changed spacing, one changed pixel hash, one changed orientation and one missing row |
| `tools/replay_selection.py` | Pass |
| `02B1b …/test_classification.py` | 47 pass, in the scratch copy after `01_classify.py` had regenerated the parquet (the order in the route 2 table) |
| `03 …/test_rules.py` | 7 pass |
| `04 …/test_draw.py` | 150 test draws pass (test seeds only) |
| `05 …/test_montages.py` | 90 orientation checks pass (totalseg218 environment) |
| Route 2, steps 2A–4, in a scratch copy | All five hashes reproduced byte-identically. Apart from these, only a timestamp in `extraction_provenance.json` differed |

**Not run:**
- Route 1 retrieval and conversion in a fresh environment: these would download 1.23 GB. The DICOM and NIfTI checks were run against the study's own retrieved files.
- `05 …/test_checks.py`: it needs retrieved DICOM of a rejected series.
- `02B1c …/test_package.py`: it needs the private key.
- `05 …/04_model_input_check.py`: it needs the four model environments.
- Installation from the pinned files on a new machine.

## Software and model versions

- **IDC:** v25 via idc-index 0.13.7 and idc-index-data 25.1.1. Installation and release checks: [environment/cohortchar-idc25/README.md](environment/cohortchar-idc25/README.md).
- **Models:** versions, checkpoints and training-data evidence are in [01_model_characterization/model_characterization_report.md](cohort_design_v2/01_model_characterization/model_characterization_report.md) and [sources.md](cohort_design_v2/01_model_characterization/sources.md).
- **Model readers:** the cohort was checked with the image readers of TotalSegmentator 2.18.0, MRSegmentator 2.0.0, TPTBox 1.1.0 (VIBESegmentator) and IMPACT-Seg konfai 1.9.0. No weights were loaded for this check. Their locked package sets are in `environment/`.
