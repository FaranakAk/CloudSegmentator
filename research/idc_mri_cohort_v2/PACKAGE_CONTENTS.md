# Package contents and omissions

**Source of the content.** `cohort_design_v2/` is an unchanged copy of the study's committed files (`git archive` of commit `878735b840797db721d447a56e3f0f5b33e6f91e`), minus the omissions below. No locked or decision record was edited.

## Added for this package

These files are not study records:
- `README.md`, this file and `DATA_ATTRIBUTION.md`;
- `tools/`;
- `environment/README.md` and `environment/conversion_requirements.txt`.

`docs/` holds the communication report, the evaluation handoff and the figures, supplied separately. They were edited for publication; no result, record or scientific decision changed:
- `docs/Scientific_report.md`:
  - Google Drive links to the final records were replaced with links to the same files in this repository;
  - training-source provenance is described as collection-level (documented or inferred correspondence), not confirmed series-level training exposure;
  - section 9 states the package's actual verification status;
  - section 10 (use of AI assistance) was added.
- `docs/Evaluation_handoff.md`: one sentence on the meaning of the provenance groups was added.

The study records in `cohort_design_v2/` were not edited. Where they say "training-source collection" or `ts_source_collection`, this means collection-level correspondence only (see the README).

## Omitted, with consequences

| Omitted | Why | Effect on replay | Smallest remedy |
|---|---|---|---|
| Raw DICOM, NIfTI, review images (montages), review ZIPs, extracted batch copies, model weights, virtual environments, caches | Image data are retrievable from IDC; the rest is bulky, generated or third party | None. Route 1 retrieves and converts the images | – |
| `02A_population_inventory/idc_mri_population.parquet` (12.1 MB, SHA-256 `329c2a2c1f0515ed0ff192225d51dfb81c3a23c159d7af8e10c536dbe8df410b`) | Generated; size | None: rebuilt byte-identically by route 2 | – |
| `02B1b_anatomical_classification/idc_mri_anatomical_classification_provisional.parquet` (5.6 MB, `1e9b23356d86ff3087b1eb36fdbaa6df32ae88463b7f56996c9efeaab97e4713`) | Generated | None: rebuilt byte-identically | – |
| `03_integrated_characterization/idc_mri_integrated_characterization.parquet` (6.9 MB, `42ee48b9e3733293c25f574792c80584658c1d30ec9a9f2338ce2a7ec78537bd`) | Generated | None: rebuilt byte-identically | – |
| `02B1c_interpretation_audit/classification_v0.2_snapshot/idc_mri_anatomical_classification_provisional.parquet` (5.6 MB, `eeb65675f41cbe2e5caa7d6f46b55450690f4e7b4233b67445c264e81378845d`) | Superseded v0.2 output, kept only for the audit; its scripts are included | Not needed for the cohort. Its regeneration was not tested | Provide on request |
| `02B1c_interpretation_audit/private_comparison_key/` (3 files) and the per-case files derived from it: `comparison_results/case_comparison.csv`, `comparison_results/disagreements_for_review.csv`, `comparison_results/recurrent_disagreements.csv`, `analysis/disagreement_assessment.csv`, `scripts/03_followup_checks.py`, `02B1b_anatomical_classification/version_comparison/POST_AUDIT_REFINEMENT_audit_cases.csv` | They link each blinded case to its series and to the classifier's answer. Publishing them would end the blinding of the 150 audit cases | `02B1c` scripts 02–03, `tests/test_package.py` and `02B1b …/04_compare_versions.py` cannot run. The audit's conclusions, aggregate tables and reports are included. The cohort does not depend on them | Share the key privately with named collaborators, on the understanding that it ends blinding for these cases |
| `01_model_characterization/evidence/raw/` (253 files, 17 MB): captured third-party sources, API responses, dataset listings | Third-party content whose redistribution was not reviewed | The findings, versions and hashes derived from them are included; `sources.md` gives every source address. The capture scripts need network access | Re-fetch from the public sources, or share privately |

**Not in this package.** None of the following is in this package: archived cohort work, unrelated workstreams, project status files, or personal paths and credentials. A scan for user paths, e-mail addresses and tokens in the included files found none.

## Identifiers

The records include IDC identifiers: PatientID, StudyInstanceUID, SeriesInstanceUID, crdc_series_uuid and de-identified study dates, together with sex and age where IDC provides them. These come from IDC's public, de-identified metadata and are needed to retrieve the exact series. The AI review materials use anonymous volume codes only.

## Regenerated hashes

| File | SHA-256 |
|---|---|
| `04_cohort_design/candidate_sampling_frame.parquet` (included, frozen) | `45c549a18516f9b2bed48fbdde0851359bf87822ffa9c030d4d2ca072d38f49c` |
| `04_cohort_design/tables/same_study_t1_t2_pairs.parquet` (included, frozen) | `d16dae42d5bb8528f33088859676939c89868eea4a7db29327e38bfc7886a3a7` |
