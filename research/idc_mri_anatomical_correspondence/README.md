# IDC MRI anatomical label correspondence across four segmentation models (v2.1)

This package maps the output labels of four MRI segmentation models onto each other, so that model-agreement analyses on NCI Imaging Data Commons (IDC) MRI compare like with like. The four models are TotalSegmentator MRI, MRSegmentator, VIBESegmentator and IMPACT-Seg. The package is Action Item 4 of the IDC MRI segmentation pilot; the companion cohort package (Action Item 3) is [../idc_mri_cohort_v2/](../idc_mri_cohort_v2/).

It holds the study's tables, scripts, figures and reports, and is separate from the CloudSegmentator application code. **No MRI volumes, segmentation masks or model weights are included. Correspondences are provisional comparison candidates, not validated anatomical equivalences.**

**Public edition.** This package excludes two kinds of material held in the study:
- the SNOMED CT code/meaning mappings proposed in the author's draft contributions to the model repositories. Code-free anatomical qualifications and the draft pull-request references are kept;
- all AMOS22 images, annotations, predictions and masks, including evidence sheets E3–E5. Scalar measurements and aggregate findings are kept.

See [DATA_ATTRIBUTION.md](DATA_ATTRIBUTION.md). Neither exclusion changes a correspondence, eligibility decision, selected target or headline count.

## Start here

| I want to… | Go to |
|---|---|
| **Browse everything in one file** | [IDC_MRI_anatomical_correspondence_v2.1_public.xlsx](anatomical_correspondence/task2/deliverables/IDC_MRI_anatomical_correspondence_v2.1_public.xlsx) (public edition; 11 sheets, live summary formulas) |
| **Read the summary report** | [Meeting summary, public edition (.docx)](docs/IDC_MRI_anatomical_correspondence_meeting_summary_v2.1_public.docx) |
| **Read the methods and refinement notes** | Task 1: [REPORT.md](anatomical_correspondence/REPORT.md); Task 2 (v2.1): [task2/README.md](anatomical_correspondence/task2/README.md) |
| **Use the tables** | [Machine-readable tables](#machine-readable-tables) |
| **Reproduce or verify** | [Reproduction](#reproduction) |
| **Check what is omitted and why** | [PACKAGE_CONTENTS.md](PACKAGE_CONTENTS.md); data terms: [DATA_ATTRIBUTION.md](DATA_ATTRIBUTION.md) |

## Models and configurations

| Model | Software and code | Checkpoint | Configuration | MRI output labels |
|---|---|---|---|---:|
| TotalSegmentator MRI | 2.18.0 (commit `c59be95b`) | v2.5.0 weights, Dataset850 + Dataset851, fold 0 | `total_mr` (tasks 850+851 merged, IDs 1–50) | 50 |
| MRSegmentator | 2.0.0 (commit `96585773`) | weights v1.2 `base` (Dataset050), 5 folds | default base model | 40 |
| VIBESegmentator | repository `d72826ed` + TPTBox 1.1.0 | model ID 100 (Dataset100, folds 0–2, dataset release 1.5) | ID100 default | 71 (67 named + 4 residual tissue) |
| IMPACT-Seg | konfai / impact-seg-konfai 1.9.0 (HF `HCedric/IMPACTSeg@21c630b7`) | fine-3d, folds 1–5 | probability-mean ensemble | 126 (5 suppressed of 131) |

Full identities, label-definition sources and excluded classes: [model_version_task_table.csv](anatomical_correspondence/sources/model_version_task_table.csv). Every native label is keyed by model + checkpoint/task + native ID (for example `TS218/Dataset850/26`), never by name or output ID alone.

## Headline results

| Quantity | Value |
|---|---:|
| MRI output labels, all four models (including 4 VIBE residual tissue classes) | 287 |
| Named anatomical output labels | 283 |
| Correspondence rows (one per side; not a count of structures) | 101 |
| Selected multi-model comparison targets | 54 |
| …of which provisional direct four-model candidates | 20 |
| …of which conditional four-model targets | 14 |
| …of which iliac three-model subset / other three-model / two-model / pending | 4 / 9 / 5 / 2 |
| Unique native labels (no counterpart): VIBE / IMPACT / TS / MRS | 8 / 42 / 0 / 0 |

The 54 selected targets are a curated analysis set. Each native label contributes to at most one of them, with one intentional overlap: VIBE `vertebra_body` feeds both the vertebral-body and whole-vertebra targets. **They are not statistically independent.**

Focused mask measurements on existing model outputs covered 7 cases (C01 from IDC TCGA-LIHC, four TotalSegmentator MRI v3 test-split cases and two AMOS22 cases). All were checked on the exact image grid, with no resampling. The measurements describe output behaviour; segmentation error cannot be separated from label definition.

- **Liver.** TS liver is the smallest mask. Net volume of the other models is +101 to +294 ml (6–22%). Model-exclusive volume (model mask minus TS mask) is 111–299 ml, 37–83% of it within 3 mm of the TS surface. These are systematic boundary differences plus hilar fat, consistent with possible annotation-convention differences. Liver stays conditional.
- **IMPACT iliac vessels.** The `common_iliac_*` outputs run 147–189 mm and end within about 6 mm of the TS/MRS/reference ends. This is consistent with common + external iliac coverage, but exact branch inclusion is unverified. The iliac rows form a three-model conditional subset (TS, MRS, IMPACT), outside the four-model core.
- **IMPACT vertebrae.** These show a whole-vertebra-like extent including posterior elements. TS and MRS vertebrae are body-only. Vertebral-body, whole-vertebra and level-wise targets are kept separate.
- **TS `spinal_cord`.** The output is canal-like rather than cord-only, so it is not compared with VIBE `spinal_cord`. "Spinal canal contents" is a conditional union target; the precise dural-sac/canal-content definition is unverified.
- **VIBE heart.** `heart + atrial_appendage_left` is an anatomically motivated conditional union, not an established equivalence to the other whole-heart masks. The recipe was not selected by Dice.

`99IDCMRAC:<corr_id>` identifiers are proposed harmonization codes, in a private scheme, for future DICOM SEG implementation. They are not finalized semantic definitions or validated DICOM coding. SNOMED CT codes are not part of this public edition.

## Machine-readable tables

| Table | Content |
|---|---|
| [unified_native_label_inventory.csv](anatomical_correspondence/inventories/unified_native_label_inventory.csv) | All native labels of the four models, with names, IDs, definitions, sources and code-free terminology qualifications; SNOMED CT codes excluded (per-model files: [TS](anatomical_correspondence/inventories/ts_native_labels.csv), [MRS](anatomical_correspondence/inventories/mrs_native_labels.csv), [VIBE](anatomical_correspondence/inventories/vibe_native_labels.csv), [IMPACT](anatomical_correspondence/inventories/impact_native_labels.csv); [excluded classes](anatomical_correspondence/inventories/non_anatomical_and_excluded_classes.csv)) |
| [correspondence_v2.csv](anatomical_correspondence/task2/refined/correspondence_v2.csv) | 101 refined correspondence rows: native labels, keys and form per model, anatomical relationship, evidence strength, comparison eligibility, comparison set, proposed code |
| [pairwise_v2.csv](anatomical_correspondence/task2/refined/pairwise_v2.csv) | Pairwise relationship and eligibility for every model pair of every row |
| [comparison_targets_v2.csv](anatomical_correspondence/task2/refined/comparison_targets_v2.csv) | Target status of every row; the 54 selected targets are flagged `counted_in_selected_comparison_targets = Y` |
| [curation/harmonization_rules_v2.csv](anatomical_correspondence/task2/curation/harmonization_rules_v2.csv) | Harmonization rules H01–H13 (evaluation domain, unions, laterality, resampling, coding) |
| [refined/harmonization_rules_v2.csv](anatomical_correspondence/task2/refined/harmonization_rules_v2.csv) | Union recipes: for every row and model, the operation (`IDENTITY` or `UNION`) over the listed native keys, and whether that model is comparable for the target (*Union Recipes* sheet of the workbook). The file name is the study's own |
| [native_label_disposition_v2.csv](anatomical_correspondence/task2/refined/native_label_disposition_v2.csv) | Cross-model disposition of every native label (comparable, pending, relation only, unique, residual, excluded) |
| [task2_findings.csv](anatomical_correspondence/task2/curation/task2_findings.csv), [investigation/](anatomical_correspondence/task2/investigation/) | Findings T2F01–T2F05 and the per-case measurements behind them, including the [geometry log](anatomical_correspondence/task2/investigation/geometry_log.csv) |
| [statistics_v2.json](anatomical_correspondence/task2/refined/statistics_v2.json) | Every count quoted in the workbook and the summary |
| [unresolved_questions_and_evidence_gaps.csv](anatomical_correspondence/questions/unresolved_questions_and_evidence_gaps.csv), [question_status_v2.csv](anatomical_correspondence/task2/curation/question_status_v2.csv) | Open questions Q01–Q21 and their v2.1 status |
| [source_files.csv](anatomical_correspondence/sources/source_files.csv), [reusable_anatomical_findings.csv](anatomical_correspondence/findings/reusable_anatomical_findings.csv) | Label-definition sources with SHA-256; prior project findings reused as evidence |

Figures: [F1 native output coverage](anatomical_correspondence/task2/figures/F1_native_output_coverage.png), [F2 eligibility of the selected targets](anatomical_correspondence/task2/figures/F2_comparison_eligibility_selected_targets.png), [F3 model-pair overlap and UpSet](anatomical_correspondence/task2/figures/F3_model_pair_overlap_selected_targets.png). Evidence sheets: [E1 liver scope (C01)](anatomical_correspondence/task2/evidence_sheets/E1_liver_scope_C01.png), [E2 iliac extent (s1119)](anatomical_correspondence/task2/evidence_sheets/E2_iliac_extent_s1119.png). Evidence sheets E3–E5 show AMOS22 images and are withheld (see [DATA_ATTRIBUTION.md](DATA_ATTRIBUTION.md)).

## Layout

```text
README.md  PACKAGE_CONTENTS.md  DATA_ATTRIBUTION.md  package_manifest.sha256
docs/                        public edition of the Word summary
environment/README.md        interpreters and package versions
tools/verify_package.py      manifest, withheld-file, rebuild, privacy and SNOMED-exclusion checks
anatomical_correspondence/   the study folder (paths as in the project)
  REPORT.md  README.md       Task 1 report (v1 correspondence) and its README
  inventories/ correspondence/ curation/ findings/ questions/ sources/ validation/   Task 1 (v1) tables and checks
  scripts/                   Task 1 build script and validator self-tests
  task2/                     v2.1 refinement (read task2/README.md)
    curation/                hand-curated inputs: row and pair overrides, findings, question status, rules
    refined/                 generated v2.1 tables and statistics
    investigation/           per-case mask measurements and geometry log
    figures/ evidence_sheets/ deliverables/   F1–F3, E1–E2, public workbook
    scripts/                 measurement, build, figure, document and validation scripts
    validation/              recorded build and deliverable checks
```

Task 1 produced the v1 correspondence; Task 2 refined it to v2.1 without editing the Task 1 files. Inside `anatomical_correspondence/`, the scripts resolve paths relative to their own location.

## Reproduction

Run from this folder. `PY` stands for CPython 3.12 run as `python -I -B`; `PYM` is an interpreter with numpy, scipy, matplotlib and SimpleITK (versions in [environment/README.md](environment/README.md)).

| Step | Command | Inputs | Reproducible from this package? |
|---|---|---|---|
| Verify the package | `PY tools/verify_package.py` (add `--figures PYM` to rebuild the figures) | package files | **Yes.** Rebuilds the tables and workbook in a temporary copy and compares them with the package |
| Refined tables and statistics | `PY anatomical_correspondence/task2/scripts/build_refined.py` | Task 1 tables, `task2/curation/` | **Yes, byte-identical** |
| Figures F1–F3 | `PYM anatomical_correspondence/task2/scripts/make_figures.py` | refined tables | **Yes, byte-identical** (tested with matplotlib 3.11.2) |
| Public workbook | `PY anatomical_correspondence/task2/scripts/build_workbook.py` | refined tables, Task 1 tables | **Yes.** Identical content; only the creation timestamp differs |
| Word summary | `PY anatomical_correspondence/task2/scripts/build_summary_docx.py` | evidence sheets E1–E5 | **No.** It needs the withheld E3–E5; the public edition is in `docs/` |
| Deliverable validation | `PY anatomical_correspondence/task2/scripts/validate_deliverables.py` | full Word summary, E3–E5, LibreOffice | **No** (same reason). The recorded result is 64/64 PASS: [deliverable_checks_v2.csv](anatomical_correspondence/task2/validation/deliverable_checks_v2.csv) |
| Mask measurements and evidence sheets | `survey_ws3.py`, `survey_amos.py`, `measure.py`, `measure_discrepancy.py`, `evidence_sheets.py` | MRI volumes, reference masks and model outputs under the project's `data/` and `results/` | **No.** The images and masks are not redistributed; the outputs are in `task2/investigation/` |
| Task 1 build | `PY anatomical_correspondence/scripts/build_correspondence.py` | model label-definition files, environment files, prior project records and sibling contribution working copies listed in [source_files.csv](anatomical_correspondence/sources/source_files.csv) | **No.** Those inputs are third-party or unpublished; their SHA-256 values are recorded |

**Note:** `validate_deliverables.py` and `build_refined.py` rewrite their outputs in `task2/validation/` and `task2/refined/`. `tools/verify_package.py` runs them in a temporary copy instead.

## Limitations

- **Small sample.** The output-behaviour evidence comes from 7 cases from 3 sources. VIBE and IMPACT outputs co-occur only in C01, which has a liver-centred field of view, so VIBE iliac extent could not be checked.
- **Agreement, not accuracy.** All four models share label lineage: TS-MRI drafts came partly from MRSegmentator, MRSegmentator and VIBESegmentator were bootstrapped from TotalSegmentator CT, and IMPACT-Seg kept TS-MRI labels. The TS-MRI v3 reference masks share that lineage. Agreement between the models is therefore not independent evidence of accuracy.
- **Interpretation.** Observed extents mix label definition with segmentation error. No expert anatomical review was done. High overlap is not taken as proof of equivalence, and an empty prediction is not taken as absence of anatomy.
- **Metrics.** Surface-distance metrics complement overlap metrics but do not eliminate the effects of anatomical scope differences. The evaluation domain must come from image coverage (rule H07), never from predicted extents.
- **Known error in the Task 1 report.** The two-model row of Task 1 `REPORT.md` is wrong; the correct values are 2 direct / 7 conditional / 4 pending / 1 not comparable. A note at the top of the public `REPORT.md` points to the corrected Task 2 statistics. The study report is otherwise unchanged.
- **SNOMED CT.** The proposed SNOMED CT mappings are intentionally excluded, so this package provides no SNOMED CT coding. The `snomed_source` column records where each excluded mapping came from: the draft pull requests `fedorov/TotalSegmentator#1`, `FaranakAk/MRSegmentator#1` and `FaranakAk/VIBESegmentator#1`, which are open and unmerged.
- **AMOS22.** The AMOS licence is unresolved (DATA_ATTRIBUTION.md §2). The AMOS-based measurements are included as scalar results only, and no licensing clearance is claimed.
