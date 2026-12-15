# TotalSegmentator MRI: primary-source characterization

> **Supersession note (added 2026-12-11, report r2).** This is a preliminary evidence file. Its original text is kept unchanged below. Line numbers cited here are those of the original text, before this note was inserted. Later integrated analysis supersedes the following "unknown" or "not downloaded" findings; where they differ, `../model_characterization_report.md` takes precedence.
> - Lines 107, 145, 221, 256, 288, on per-image metadata, IDC identity, test-set IDC composition and field-strength values: the v2 `meta.csv` was later extracted without downloading the archive [TS-META2; `totalsegmentator_mri_meta_summary.md`]. It gives 127 IDC-sourced dataset images (111 train, 16 internal test) and the field-strength, vendor and slice distributions. It contains **no DICOM UIDs**, and none exists elsewhere (`idc_training_series_uid_mapping_search.md`).
> - Line 257, on the inference that unknown-sex rows are IDC cases: `meta.csv` shows 115 of 127 IDC rows with blank sex, plus one metadata-less row. The report records the 116-vs-127 discrepancy without using this inference to reconcile it.
> - Line 258: the count is **18** IDC image collections (plus 2 annotation collections and 1 analysis result), all in IDC v25. "Must exclude the exact training series" is superseded by the post-review training-overlap policy: exact identification is unavailable, collection provenance is descriptive only, and no collection is excluded (report §5).
> - Lines 164 (5.11) and 289, on normalization and plans not inspected: confirmed from the local checkpoint `plans.json` (channel "MR", ZScoreNormalization, 1.5 mm isotropic, `numTraining` 1088) [`nnunet_plans_summary.json`].


- Scope: MR tasks of the TotalSegmentator package (`total_mr` first, other `*_mr` tasks briefly).
- Pinned local version: `totalsegmentator==2.18.0`, plus GitHub source commit `c59be95b839252dd993e1e32ff3369168d9f4eab` (wasserth/TotalSegmentator).
- Investigation date / access date for every source below: **2026-12-11** (unless stated otherwise).
- Category tags: [DOCUMENTED-TRAINING] [HARD-REQUIREMENT] [AUTHOR-RECOMMENDATION] [EMPIRICAL-GENERALIZATION] [INFERENCE] [UNKNOWN]
- Raw copies of sources: `cohort_design_v2/01_model_characterization/evidence/raw/totalsegmentator/`. Files there are named `c59be95_<path with / replaced by _>` for repo files at the pinned commit. Line numbers below refer to those files, which are byte copies of `https://raw.githubusercontent.com/wasserth/TotalSegmentator/c59be95b.../<path>`.
- Abbreviations: **P-v1** is arXiv 2405.19492v1 (29 May 2024). **P-v2** is arXiv 2405.19492v2 (26 Feb 2025), the "accepted version" of Radiology 2025;314(2):e241613. **RAD** is the Radiology journal version (doi 10.1148/radiol.241613). Its full text could not be accessed; only the Europe PMC abstract was available.

---

## 0. Critical version and provenance notes (read first)

| # | Fact | Tag | Source |
|---|---|---|---|
| 0.1 | Commit `c59be95` is **not** the `v2.18.0` git tag. Tag `v2.18.0` points to `184fa4765456492b2ab81a981cc387465906b003`, and `c59be95` is 33 commits ahead of that tag (status "ahead", behind 0). `setup.py` at `c59be95` still says `version='2.18.0'` (line 5), and the CHANGELOG has an unreleased "## Master" section on top (lines 1-5). A PyPI install of `totalsegmentator==2.18.0` (uploaded 2026-08-12T13:15:06) therefore corresponds to the tag, not necessarily to `c59be95`. | DOCUMENTED (repo metadata) | GitHub API `compare/v2.18.0...c59be95` (saved as `github_api_compare_v2.18.0_to_c59be95_20261211.json`); GitHub API tags; PyPI JSON API |
| 0.2 | Between tag v2.18.0 and `c59be95`, `totalsegmentator/map_tasks_config.py` and `map_to_binary.py` are **unchanged**, so MR task IDs, weights, resampling targets and trainers are identical. These files changed: `nnunet.py` (trainer-class import refactor; `statistics_extra` arg), `python_api.py` (`--save_lowres` now allowed for the default 1.5 mm models), `dicom_io.py` (gantry-tilt DICOM handling: converts without resampling and keeps the tilt as shear in the affine), `bin/TotalSegmentator.py` (help text). The MR inference preprocessing (canonical reorientation, resampling, int32 cast) is not touched by these diffs. | DOCUMENTED | Same compare JSON (patches) |
| 0.3 | **A newer major version exists on GitHub but not on PyPI.** Tags `v3.0.0` and `v3.0.1` (v3.0.1 commit date 2026-11-17, branch `totalseg_v3`) have `setup.py version='3.0.0'`. The v3 CHANGELOG says: "update `total_mr` and `appendicular_bones_mr` to improved model. The previous `total_mr` models remain available as `total_v2_mr`." It also says it makes `thigh_shoulder_muscles(_mr)` openly available (Apache-2.0) and changes the default input resampling order from 1 back to 3. In v3.0.1 `total_mr` uses task IDs 870/871 (1.5 mm, `model: 3d_fullres_15mm`), 872 (3 mm) and 873 (6 mm), with weights `Dataset87x_TotalSegMRI_*_1751subj` in release `v3.0.0-weights` (published 2026-09-07). `body_mr` uses 622/623 (`mri_body_1751subj`). PyPI latest is still `2.18.0` (checked 2026-12-11). Current master HEAD is `88060518cc3d556fbcf1894d05f1d1e65de52277` (2026-11-17, "update readme"), 6 commits ahead of `c59be95`, with no changes to MR task config. | DOCUMENTED | `v3.0.1_CHANGELOG.md` lines ~4-20; `v3.0.1_totalsegmentator_map_tasks_config.py` lines 64-80, 628-637; GitHub releases API (`github_api_releases_20261211.json`); `github_api_compare_c59be95_to_master_20261211.json` |
| 0.4 | The MR training dataset on Zenodo also has a v3.0.0 (doi 10.5281/zenodo.22688334, 2026-09-10) with **1296 MRI** images: "We added 246 whole body MR images, 249 pediatric MR images, and 170 MR images where the model failed before. Moreover, we improved the label quality on all existing cases." This applies to the v3 models, **not** to the 2.18.0 weights. | DOCUMENTED-TRAINING (for v3 only) | Zenodo API record 11367004 (concept) resolving to 22688334, saved as `zenodo_api_record_11367004.json` |

---

## 1. Versions, tasks, weights, fast modes, licences

### 1.1 MR tasks in 2.18.0 (`c59be95`): task to nnU-Net dataset ID, resolution and trainer

Source: `c59be95_totalsegmentator_map_tasks_config.py` (TASK_CONFIGS lines 23-~520; TASK_ID_WEIGHTS_CONFIGS from line 528). Weights URL pattern: `https://github.com/wasserth/TotalSegmentator/releases/download/{version}/{foldername}.zip` (`libs.py` lines 197, 219). Commercial or licensed weights come from `https://backend.totalsegmentator.com:443/download_weights` with a licence number (`libs.py` lines 68-111, 229-236). All facts in this table are [HARD-REQUIREMENT] (code configuration).

| Task | Mode | nnU-Net dataset ID(s) | Weights folder / release | Resample target (mm) | Trainer | Licence (README) | Config lines |
|---|---|---|---|---|---|---|---|
| `total_mr` | default | 850 + 851 (2 models: organs 29 classes, muscles 21 classes) | `Dataset850_TotalSegMRI_part1_organs_1088subj`, `Dataset851_TotalSegMRI_part2_muscles_1088subj`, `v2.5.0-weights` | 1.5 iso | `nnUNetTrainer_2000epochs_NoMirroring` | Apache-2.0 ("Openly available") | 64-88; weights lines 604-607 (850-853), 608-610 (597/598/756), 645/647 (576/589), 652 (615), 658/663/664/666 (855/925/856/857) |
| `total_mr` | `--fast` | 852 | `Dataset852_TotalSegMRI_total_3mm_1088subj`, v2.5.0-weights | 3.0 iso | same | Apache-2.0 | 66-71 |
| `total_mr` | `--fastest` | 853 | `Dataset853_TotalSegMRI_total_6mm_1088subj`, v2.5.0-weights | 6.0 iso | same | Apache-2.0 | 72-76 |
| `body_mr` | default / fast | 597 / 598 | `Dataset597_mri_body_139subj` / `Dataset598_mri_body_6mm_139subj`, v2.5.0-weights | 1.5 / 6.0 | `nnUNetTrainer_DASegOrd0` | Apache-2.0 | 90-103 (fast entry has the comment `# todo: train`) |
| `vertebrae_mr` | default only | 756 | `Dataset756_mri_vertebrae_1076subj`, v2.5.0-weights | 1.5 | `nnUNetTrainer_DASegOrd0_NoMirroring` | Apache-2.0 | 171-176 (comment: `# "disallow_fast": True # probably should have but does not for some reason.`) |
| `liver_segments_mr` | default | 576 (crop to liver from total_mr, +10 vox) | `Dataset576_mri_liver_segments_120subj`, v2.5.0-weights | [1.125, 1.1875, 3.0] | `nnUNetTrainer_DASegOrd0_NoMirroring` | Apache-2.0 (marked * = "not trained on the full totalsegmentator dataset ... expect them to work less robustly") | 280-287 |
| `liver_lesions_mr` | default | 589 (crop liver, robust_crop) | `Dataset589_ct_mri_liver_lesions_750subj` (name says CT+MRI), v2.5.0-weights | [0.8604, 0.8574, 1.0] | `nnUNetTrainer_DASegOrd0` | Apache-2.0 (*) | 298-305 |
| `appendicular_bones_mr` | default | 855 | `Dataset855_TotalSegMRI_appendicular_bones_1088subj` (licence server) | 1.5 | `nnUNetTrainer_2000epochs_NoMirroring` | Licence required (free non-commercial) | 389-395 |
| `tissue_types_mr` | default | 925 | `Dataset925_MRI_tissue_subset_903subj` (licence server) | 1.5 | `nnUNetTrainer_DASegOrd0_NoMirroring` | Licence required | 403-409 |
| `face_mr` | default | 856 | `Dataset856_TotalSegMRI_face_1088subj` (licence server) | 1.5 | `nnUNetTrainer_2000epochs_NoMirroring` | Licence required | 424-430 |
| `thigh_shoulder_muscles_mr` | default | 857 (same model as CT `thigh_shoulder_muscles`; comment "at the moment only one mixed model for CT and MR") | `Dataset857_TotalSegMRI_thigh_shoulder_1088subj` (licence server) | 1.5 | `nnUNetTrainer_2000epochs_NoMirroring` | Licence required in 2.18.0 (open in v3.0.0) | 441-454 |
| `brain_aneurysm` (MR TOF; no `_mr` suffix) | default | 615 (`Dataset615_MAXIMUS`) | v2.5.0-weights | [0.3906, 0.3906, 0.5] | `nnUNetTrainerDiceTopK10Loss_2000epochs` | README: "CC BY-NC 4.0 license, no commercial license available" | 343-350; info_msg "This task only works with TOF MRI images." |

- All non-default MR tasks set `disallow_fast: True` except `vertebrae_mr` and `body_mr`. [HARD-REQUIREMENT]
- The `total_mr` split into 2 parts (850 organs, 851 muscles) comes from `map_to_binary.py` `class_map_parts_mr` (line 1027) and `map_taskid_to_partname_mr` (lines 1141-1144): 29 organ classes + 21 muscle classes = 50. [HARD-REQUIREMENT]
- README text on fast mode: "`--fast`: ... It will run a lower resolution model (3mm instead of 1.5mm)." (`c59be95_README.md` line 129). `--fastest` (6 mm) appears only in code and in `--save_lowres` help (line 137). [DOCUMENTED]
- README line 57: "If the taskname ends with `_mr` it works for MR images, otherwise for CT images." [AUTHOR-RECOMMENDATION]
- Package code licence: Apache 2.0 (`c59be95_LICENSE` line 1; `setup.py` line 12). [DOCUMENTED]

### 1.2 Weights history for `total_mr` (GitHub releases API, `github_api_releases_20261211.json`)

| Release tag | Published | MR total weights | Notes |
|---|---|---|---|
| v2.2.0-weights | 2024-05-28 | `Dataset730-733_TotalSegmentatorMRI_*_495subj` | 495 = P-v1 training size ("split into 495 training images and 30 test images"). The match between the release and P-v1 is an [INFERENCE] from the count. |
| v2.5.0-weights | 2025-01-15 | `Dataset850-853_TotalSegMRI_*_1088subj` (+597/598 body, 756 vertebrae) | Release body: "Add weights for new models: kidney_cyst, breasts, mri body, mri body 6mm, mri vertebrae, lung nodules, improved mr models". 1088 = P-v2 training size ("training (n = 1088; CT and MRI)"). The match between the 2.18.0 weights and the P-v2 model is an [INFERENCE] from the count and timing. |
| v3.0.0-weights | 2026-09-07 | `Dataset870-873_TotalSegMRI_*_1751subj` (+622/623 body) | Used only by v3.0.x code (see 0.3). |

### 1.3 CHANGELOG entries relevant to MR (`c59be95_CHANGELOG.md`)

- Release 2.2.1 (line 142): "add mr models". [DOCUMENTED]
- Release 2.5.0 (line 107): "**major update to all MR models**: double the number of training subjects (this includes a retraining of these models. Therefore results can be different from previous versions.)". Line 108: "`total_mr` task now contains 50 main classes instead of 56." Lines 110-114 add `vertebrae_mr`, `appendicular_bones_mr`, `thigh_shoulder_muscles_mr`, `body_mr`. [DOCUMENTED-TRAINING]
- Release 2.7.0 (line 98): add `liver_segments_mr`. Release 2.8.0 (line 93): "improved `tissue_types_mr` model". Release 2.13.0 (line 54): add `liver_lesions_mr`. Release 2.12.0: add `brain_aneurysm`; line 66: "if DICOM input automatically detect modality and check if correct model for this modality is used. If not, warn the user and use the correct model." [DOCUMENTED]
- Release 2.15.0 (line 28): adds `--resampling_order`, "Default remains 3". Release 2.16.0 (line 24): "change the default input image resampling order from 3 to 1". [DOCUMENTED]. Implication: the paper-era models were run with order-3 input resampling, and 2.18.0 uses order 1 by default. This is an [INFERENCE] from release ordering; no MR-specific accuracy data for the change was reported ("very similar segmentation accuracy").

### 1.4 What the paper evaluated vs. what 2.18.0 ships

| Aspect | P-v1 (May 2024) | P-v2 / RAD (2025) | 2.18.0 code |
|---|---|---|---|
| Structures | "59 anatomical structures" (56 classes in 2×28-class models + 3 tissue types in a separate model) | "80 anatomic structures", split into "6 models" | `total_mr` = 50 classes (2 models). Remaining paper structures are spread over `appendicular_bones_mr`, `thigh_shoulder_muscles_mr`, `face_mr`, `tissue_types_mr` (licensed) |
| Training size | 495 (298 MR + 227 CT, minus 30 test) | 1088 (561 MR + 527 CT) | weights folder names "1088subj" (850-853, 855-857); 925 = "903subj"; 756 = "1076subj"; 597 = "139subj" |
| 3 mm model | "3 mm model" with all 56 classes | "TotalSegmentator MRI-3", 50 structures | `--fast` = 852 "total_3mm_1088subj" |
| 6 mm model | not reported | not reported | `--fastest` = 853 (no published evaluation found) [UNKNOWN] |
| Tissue model | "subcutaneous fat, skeletal muscle, torso fat" | "subcutaneous adipose tissue, skeletal muscle, visceral adipose tissue" | `tissue_types_mr`: subcutaneous_fat, torso_fat, skeletal_muscle. Weights 925 "MRI_tissue_subset_903subj", "improved" in 2.8.0, so retrained after the paper |
| `vertebrae_mr`, `body_mr`, `liver_*_mr` | not in paper | not in paper | Present. No peer-reviewed MR evaluation found in the sources consulted [UNKNOWN] |

---

## 2. Intended application and anatomical coverage

- Intended use: "To develop and evaluate an automated MRI segmentation model for robust segmentation of major anatomic structures independently of MRI sequence" (P-v2 abstract, Purpose). Use cases: "organ volumetry, disease characterization, surgical planning and opportunistic screening" (P-v2 abstract). [AUTHOR-RECOMMENDATION]
- README line 3: "Tool for segmentation of most major anatomical structures in any CT or MR image." [AUTHOR-RECOMMENDATION]
- README line 50: "This is not a medical device and is not intended for clinical usage." [AUTHOR-RECOMMENDATION]
- `total_mr` labels (50), from README lines 507-561 / `map_to_binary.py` `"total_mr"` (line 232). [HARD-REQUIREMENT]:
  1 spleen, 2 kidney_right, 3 kidney_left, 4 gallbladder, 5 liver, 6 stomach, 7 pancreas, 8 adrenal_gland_right, 9 adrenal_gland_left, 10 lung_left, 11 lung_right, 12 esophagus, 13 small_bowel, 14 duodenum, 15 colon, 16 urinary_bladder, 17 prostate, 18 sacrum, 19 vertebrae (single class, not numbered), 20 intervertebral_discs, 21 spinal_cord, 22 heart, 23 aorta, 24 inferior_vena_cava, 25 portal_vein_and_splenic_vein, 26 iliac_artery_left, 27 iliac_artery_right, 28 iliac_vena_left, 29 iliac_vena_right, 30 humerus_left, 31 humerus_right, 32 scapula_left, 33 scapula_right, 34 clavicula_left, 35 clavicula_right, 36 femur_left, 37 femur_right, 38 hip_left, 39 hip_right, 40 gluteus_maximus_left, 41 gluteus_maximus_right, 42 gluteus_medius_left, 43 gluteus_medius_right, 44 gluteus_minimus_left, 45 gluteus_minimus_right, 46 autochthon_left, 47 autochthon_right, 48 iliopsoas_left, 49 iliopsoas_right, 50 brain.
- Body regions covered by `total_mr` labels: brain (whole-organ only), thorax (lungs, heart, aorta, esophagus, shoulder girdle bones), abdomen, pelvis, proximal lower limb (femur), spine. The region grouping is an [INFERENCE] from the label list. No head/neck structures besides brain. No distal limb bones in `total_mr` (these are in `appendicular_bones_mr`: patella, tibia, fibula, tarsal, metatarsal, phalanges_feet, ulna, radius; README line 98).
- Other MR task labels (README): `body_mr` = body_trunc, body_extremities (l.65). `vertebrae_mr` = sacrum, L5-L1, T12-T1, C7-C1 (25 labels; l.66). `tissue_types_mr` = subcutaneous_fat, torso_fat, skeletal_muscle (l.100). `face_mr` = face_region "(for anonymization)" (l.104). `thigh_shoulder_muscles_mr` = 18 labels (l.106). `liver_segments_mr` = 8 Couinaud segments (l.80). `liver_lesions_mr` = liver_lesions (l.87). [HARD-REQUIREMENT]
- README line 90: `vertebrae_body` "(for MR this is part of the `total_mr` task)". That refers to the `intervertebral_discs`/`vertebrae` classes. The `vertebrae_body` task itself (ID 305, "1559subj") is a CT task. [DOCUMENTED]

---

## 3. Training data

### 3.1 Composition of the model described in P-v2 / RAD (`total_mr` in 2.18.0, per the 1088 count match [INFERENCE])

| Fact | Value | Tag | Source and quote |
|---|---|---|---|
| Total scans | 1143 examinations = 616 MRI + 527 CT | DOCUMENTED-TRAINING | P-v2 Results: "A total of 1143 examinations (616 MRI, 527 CT) were included in this study and split into training (n = 1088; CT and MRI) and an internal test set (n = 55; only MRI) at the patient level." RAD abstract (Europe PMC) uses "scans": "1143 scans (616 MRI, 527 CT)". |
| Training | 1088 = 561 MRI + 527 CT. The 561 is stated in figure captions: Fig 1 "(n= 561)", Fig 4 "(n = 561 MRIs and 527 CTs)" | DOCUMENTED-TRAINING | P-v2 |
| Internal test | 55 MRI only; split "at the patient level" | DOCUMENTED-TRAINING | P-v2 |
| Validation | None: "Hyperparameter optimization was not performed ... an additional validation set was not used." | DOCUMENTED-TRAINING | P-v2 Methods/Datasets |
| Count unit | Mixed: "examinations", "MRIs", "scans", "images", "subjects" (weights/Zenodo). Methods: "For each MRI examination, the series was sampled randomly", so **1 series per examination** for in-house data. Whether patients can repeat across examinations is not stated beyond the patient-level split. | DOCUMENTED / UNKNOWN | P-v2 Methods |
| In-house MRI source | University Hospital Basel PACS, "randomly sampled from the years 01/2011 to 01/2023". The stated number is **576** examinations (see Discrepancies D1). | DOCUMENTED-TRAINING | P-v2 Methods "Training and internal test dataset" |
| Public MRI source | "we added MRI examinations from Imaging Data Commons (8) to increase the image diversity". Results: "Additionally, we added 116 MRIs from Imaging Data Commons". Sources listed in Supplement S1 (see section 8). | DOCUMENTED-TRAINING | P-v2 Methods; Results; Suppl. S1 |
| CT in training | Yes. "a random set of CT examinations were added from the TotalSegmentator training dataset ... only about half of the TotalSegmentator training dataset was included". 527 CT "randomly sampled from the TotalSegmentator training dataset and followed the distributions shown in Figure 3 of the TotalSegmentator CT paper". | DOCUMENTED-TRAINING | P-v2 Methods; Results |
| Sites / scanners / vendors | "The MRIs were acquired by 30 different scanners from three different manufacturers and at 4 different sites." Vendors are not named and sites are not named in the text (may be in Fig 4, an image not extractable here). | DOCUMENTED-TRAINING / UNKNOWN (names) | P-v2 Results |
| Country | Switzerland (Basel, ethics EKNZ BASEC 2023-00446) for in-house data. IDC data are multi-institutional US-led collections (an [INFERENCE] from the collection list). | DOCUMENTED / INFERENCE | P-v2 Methods |
| Field strengths | Varied ("differences in ... field strength"). The numeric distribution is in Figure 4, which could not be read. | DOCUMENTED-TRAINING (existence) / UNKNOWN (values) | P-v2 Results |
| Years | in-house 01/2011-01/2023 | DOCUMENTED-TRAINING | P-v2 |
| Age | MRI dataset (n = 616): range 18-100, median 61.0 (IQR 50.0-72.0). CT (n = 527): range 18-100, median 70.0 (IQR 60.0-80.0). Exclusion: "patients with unknown age or age <18 or >100 are excluded". | DOCUMENTED-TRAINING | P-v2 Table 1A; Methods |
| Sex | MRI: 258 male, 242 female, 116 unknown. CT: 247 male, 184 female, 96 unknown. The text says "MRI training dataset contains 258 (51.6%) males and 242 (48.4%) females". | DOCUMENTED-TRAINING | P-v2 Table 1A (layout garbled in text extraction; values ordered male/female/unknown) |
| Pathology | "a wide variety of different contrasts, pathologies, and image types" (Fig 1). No pathology breakdown reported. | DOCUMENTED-TRAINING (qualitative) / UNKNOWN (distribution) | P-v2 Fig 1 caption |
| Exclusions | "Images with major artifacts like metal artifacts or clinically significant motion artifacts were excluded"; "studies with missing sections" excluded; "Images with minor artifacts, such as minimal flow artifacts, were included". | DOCUMENTED-TRAINING | P-v2 Methods |
| Annotation | Nora Imaging Platform. "initial segmentations were performed independently by two board-certified radiologists (TAD with 12 years of experience and HCB with 7 years of experience)". Model-assisted: pre-existing public models were used for first drafts (S3: SynthStrip for brain; doi 10.1186/s12880-023-01056-9 for gluteus/quadriceps; **MRSegmentator** for gallbladder, stomach, adrenals, small bowel, duodenum, colon, portal/splenic vein, iliac arteries/veins; doi 10.1016/j.ebiom.2024.105467 for tissue types). Iterative nnU-Net loop: "after manual segmentation of the first 10 patients ... preliminary nnU-Net was trained ... Retraining ... after reviewing and refining 125 additional patients. In the end, all 616 MRI examinations had annotations that were manually reviewed and corrected if necessary." Annotators were blinded to clinical information. | DOCUMENTED-TRAINING | P-v2 "Data Annotation"; Suppl. S3 |
| Training config | nnU-Net `3d_fullres` only, no mirroring augmentation ("otherwise, the model was not able to properly distinguish between left and right"), "Normalization was set to 'MR' for all our experiments even when only training on CT images", 2000 epochs, "No ensembling". The 80 structures were split into six parts. | DOCUMENTED-TRAINING | P-v2 Suppl. S4 |
| Training resolution | "1.5 mm isotropic resolution (baseline resolution of the training dataset)"; second model at 3 mm isotropic. | DOCUMENTED-TRAINING | P-v2 "Model" |

### 3.2 P-v1 composition (historical; the v2.2.0-weights 495subj model)

- 251 Basel PACS MR examinations (2011-2023) + 47 IDC MR images = 298 MR, plus 227 CT, for 525 total. Split: 495 train / 30 test (MR only). Ethics EKNZ BASEC Req-2022-00495. Annotation "supervised by a board-certified radiologist (TAD)". Table 1: MR median age 60.0 (IQR 47-71), 147 M / 104 F / 47 unknown. CT median 69.0, 74 M / 61 F / 92 unknown (P-v1 §2.1, §3.1). [DOCUMENTED-TRAINING, historical]

### 3.3 Other MR tasks: training data

| Task | What is documented | Tag | Source |
|---|---|---|---|
| `vertebrae_mr` | Only the weights folder name "1076subj". No paper, dataset or annotation description found. | UNKNOWN (beyond count in folder name) | map_tasks_config line ~610 |
| `body_mr` | Folder name "139subj" only | UNKNOWN | same |
| `tissue_types_mr` | "903subj" folder name; "improved" in 2.8.0. P-v2 S3 says tissue first drafts came from the ebiom.2024.105467 model. | UNKNOWN (for the shipped model) | CHANGELOG l.93; P-v2 S3 |
| `liver_segments_mr` | Zenodo 20272491: "The training dataset (MR images + manual segmentations) ... It contains segmentation of the 9 couinaud liver segments in 115 cases." CC-BY-4.0. | DOCUMENTED-TRAINING | `zenodo_api_record_20272491.json` |
| `liver_lesions_mr` | Zenodo 20272347: "MR images + manual segmentations ... liver lesions". Folder name "ct_mri_liver_lesions_750subj", so CT and MR may be mixed ([INFERENCE] from the name). README cites doi 10.1007/s10278-025-01716-y (not read). | DOCUMENTED / INFERENCE | `zenodo_api_record_20272347.json` |
| `brain_aneurysm` | Zenodo 17894703: "nnU-Net-based AI model ... unruptured intracranial aneurysms (UICA) in 3D Time of Flight Magnetic Resonance Imaging (TOF-MRI)", Univ. Hospital Basel neuroradiology, CC-BY-NC-4.0. | DOCUMENTED | `zenodo_api_record_17894703.json` |

---

## 4. MRI sequences, orientation, resolution, coverage

| Fact | Value | Tag | Source |
|---|---|---|---|
| Sequences | "pulse sequences (e.g. T1-weighted, T2-weighted, Proton Density)", differences in "contrast, section thickness, field strength, ... echo time, repetition time, resolution, and contrast agent". No exhaustive list, and no per-sequence counts in text. Dixon, DWI/ADC, FLAIR, SSFP, TOF: **not reported** for the `total_mr` training data (searched P-v1, P-v2, README, Zenodo descriptions). | DOCUMENTED-TRAINING (examples) / UNKNOWN (full list) | P-v2 Results "Dataset Characteristics" |
| Contrast agent | Training includes contrast-enhanced and non-enhanced images ("contrast agent" listed as a variable). Proportions not reported in text. | DOCUMENTED-TRAINING / UNKNOWN (proportions) | P-v2 Results |
| Distribution figures | Figure 4: "Histograms showing the distribution of different parameters of the training dataset ... (n = 561 MRIs and 527 CTs)". Figure 1 shows example images. **Not extractable** here (no PDF renderer in this environment; RSNA full text blocked). Figure contents may include sequence, orientation, slice thickness, field strength, vendor and body-region distributions. | UNKNOWN (contents) | P-v2 Fig 4 |
| Acquisition orientation | Not reported numerically. P-v1 §3.2: "Our dataset comprises more diverse clinical images, including lower resolution, varying orientations, and low contrast (see Figure 4)." So the training set includes non-axial acquisitions; proportions unknown. | DOCUMENTED-TRAINING (qualitative) / UNKNOWN (distribution) | P-v1 §3.2 |
| 2D vs 3D acquisition | Not reported. Many training images are thick-section 2D-type stacks: "Many MRIs exhibit high anisotropy, with section thicknesses exceeding 6 mm" (P-v2 Failure cases). Linking this to 2D multi-slice acquisition is an [INFERENCE]. | INFERENCE / UNKNOWN | P-v2 "Failure cases" |
| Slice thickness / in-plane range | Not reported numerically in text (Figure 4 only). The ">6 mm" quote above applies to test-set images. | UNKNOWN | P-v2 |
| Anatomical coverage | "MRIs and CTs of different anatomic regions" (P-v2 Discussion). Fig 1 caption: random clinical series of many types. The Zenodo v2 description says "wide range of different pathologies, scanners, sequences and institutions". Body-region distribution is not in text. | DOCUMENTED-TRAINING (qualitative) / UNKNOWN | P-v2; Zenodo 14710732 |
| Per-image metadata | Zenodo dataset zip contains `meta.csv` with a "source" column ("it contains some images from IDC ... (see column "source" in meta.csv)"). v2.0.0 zip is 5.10 GB and was not downloaded (out of scope), so per-image sequence/orientation/IDC-UID metadata, if present there, was **not verified**. | UNKNOWN (unverified) | `zenodo_api_record_14710732.json` |
| Author guidance on sequence | README line 100 (`tissue_types_mr`): "works on all sequences but for DIXON prefer F for subcut./torso fat and W for muscle as input". `brain_aneurysm`: "only works with TOF MRI images". | AUTHOR-RECOMMENDATION | README |

---

## 5. Input requirements and inference preprocessing (code at `c59be95`)

| # | Behaviour | Tag | File:line (raw copy) and quote |
|---|---|---|---|
| 5.1 | Input: NIfTI (`.nii`/`.nii.gz`) or a DICOM folder or zip. README: "A Nifti file or a folder (or zip file) with all DICOM slices of one patient is allowed as input." Python API also accepts a `Nifti1Image`. | HARD-REQUIREMENT | README l.46; `nnunet.py` 410-419; `python_api.py` 304-307 |
| 5.2 | DICOM conversion uses `dicom2nifti.dicom_series_to_nifti(input_path, output_path, reorient_nifti=True)`. On a gantry-tilt validation error it retries without orthogonality validation (tilt kept in the affine). Change added after tag v2.18.0. | HARD-REQUIREMENT | `dicom_io.py` 278-311 (call at 296) |
| 5.3 | DICOM Modality check (CLI only): if a DICOM's Modality is CT and the task is `total_mr`, it warns and **switches to the CT model**, and vice versa. NIfTI inputs are not checked. | HARD-REQUIREMENT | `bin/TotalSegmentator.py` 267-278; `dicom_io.py` 313-335 |
| 5.4 | Dimensionality: 2D arrays are rejected ("TotalSegmentator does not work for 2D images. Use a 3D image."). For >3D input it warns "Only using first three dimensions" and takes `[:,:,:,0]`, i.e. only the first volume of a 4D/multichannel image. No multichannel model input. | HARD-REQUIREMENT | `nnunet.py` 492-496 |
| 5.5 | No explicit minimum slice count or minimum size check and no rejection of thin or anisotropic volumes was found in `nnunet.py` / `python_api.py`. A single-slice 3D volume (shape X×Y×1) is not explicitly rejected. Behaviour after resampling such input was not tested. | INFERENCE (absence in code read) | `nnunet.py` 382-830 read |
| 5.6 | Reorientation: `img_in = as_closest_canonical(img_in)`, i.e. nibabel `as_closest_canonical` (RAS+ axis order/flip, no interpolation). Output is reverted with `undo_canonical(img_pred, img_in_orig)`. This is computational reorientation, independent of acquisition plane. | HARD-REQUIREMENT | `nnunet.py` 542, 826; `alignment.py` 8-12, 24-46 |
| 5.7 | Resampling of input to the task spacing (`total_mr`: 1.5 mm iso; fast 3.0; fastest 6.0) via `change_spacing(img_in, resample, order=resampling_order, dtype=np.int32, ...)`. Default `resampling_order=1` (CLI `-ro`, `python_api` default 1). **The resampled image is cast to `int32`** (`resampling.py` `change_spacing`: `if dtype is not None: new_data = new_data.astype(dtype)`). | HARD-REQUIREMENT | `nnunet.py` 546-552; `resampling.py` 194-290 (astype ~l.290); `bin/TotalSegmentator.py` 88; `python_api.py` 214 |
| 5.8 | Consequence of 5.7: MR inputs stored as floats with a small dynamic range (e.g. pre-normalised 0-1 data) would be truncated to a few integer levels before nnU-Net normalisation. This is an [INFERENCE] from code; not tested. README "Bad segmentations" asks "does your input image contain the original HU values or are the intensity values rescaled to a different range?" (CT-phrased). | INFERENCE / AUTHOR-RECOMMENDATION | README l.347-350 |
| 5.9 | Large-image split: if voxel count after resampling > 512·512·900 and z > 200 (multi-model tasks such as `total_mr` default), the volume is split into 3 z-parts with 20-voxel margin. `--force_split` forces this. | HARD-REQUIREMENT | `nnunet.py` 568-590 |
| 5.10 | Sliding-window step size 0.8 for `total`, `total_v3`, `total_mr`; 0.5 for others. Gaussian weighting on. TTA mirroring off (`tta=False` → `use_mirroring=False`). Single fold `[0]` (DEFAULT_CONFIG `folds: [0]`). | HARD-REQUIREMENT | `nnunet.py` 594-601, 271, 309-323; `map_tasks_config.py` 15 |
| 5.11 | Intensity normalisation: done inside nnU-Net from the model's plans (not in the TotalSegmentator repo; plans ship with the weights, which were not downloaded). Paper: "Normalization was set to 'MR'". In nnU-Net v2, an unknown channel name such as "MR" maps to the default `ZScoreNormalization` (per-image mean/std, optionally masked to non-zero region if `use_mask_for_norm`). | DOCUMENTED-TRAINING (paper) + INFERENCE (mapping) | P-v2 S4; nnU-Net `map_channel_name_to_normalization.py` lines 6-24 (master `3a1662f`), `default_normalization_schemes.py` 31-56 |
| 5.12 | Cropping: `total_mr` default has no crop. `--body_seg` is ignored for MR ("For MR models the argument '--body_seg' is not supported and will be ignored."). `--roi_subset` with MR always uses the 3 mm `total_mr` model (852) for the rough crop ("For MR always run 3mm model for cropping, because 6mm too bad results"). Crop margin defaults to 20 vox for roi_subset. Subtasks `liver_segments_mr`/`liver_lesions_mr` crop to the `total_mr` liver. | HARD-REQUIREMENT | `python_api.py` 317-337, 366-425 |
| 5.13 | Output: predictions resampled back to input grid (order 0 unless `--higher_order_resampling`). `--save_lowres` keeps the model grid. Shape/affine check vs. input (`check_if_shape_and_affine_identical`). | HARD-REQUIREMENT | `nnunet.py` 783-833 |
| 5.14 | No body-part / field-of-view check before running `total_mr`. Classes outside the FOV are simply predicted or not. | INFERENCE (absence in code) | python_api / nnunet read |
| 5.15 | Hardware: README runtime table (`resources/imgs/runtime_table.png`, RTX 3090) gives CT sizes 512×512×280/458/824: 1.5 mm model 1m17s-3m32s, RAM 7.6-11.8 GB, GPU 6.1-11.4 GB; 3 mm model 34s-1m23s, RAM 7.4-10.6 GB, GPU 5.2-7.5 GB. This is for the CT `total` task; **no MR-specific figures**. Paper: "for runtime and memory requirements, we refer to the previous paper". | AUTHOR-RECOMMENDATION (CT-derived) | README l.253-266; P-v2 "Runtime" |
| 5.16 | Software requirements: README "Python >= 3.10", "PyTorch >= 2.0.0". setup.py `python_requires='>=3.9'`, `torch>=2.1.2`, `nnunetv2>=2.3.1`, `dicom2nifti`, `nibabel>=2.3.0`. See Discrepancies D7. | HARD-REQUIREMENT | README l.25-26; setup.py l.11, 47, 50, 53, 55 |
| 5.17 | Positioning: "is the patient normally positioned in the image? (In axial view is the spine at the bottom of the image? In the coronal view is the head at the top of the image?)" | AUTHOR-RECOMMENDATION | README l.350 |

---

## 6. Documented limitations and author-recommended conditions

- P-v2 Limitations: "Our proposed model showed a lower performance on MRIs than on CT images, as MRI inherently display greater heterogeneity ... Secondly, the retrospective design ... a prospective evaluation will be necessary". [AUTHOR-RECOMMENDATION]
- P-v2 Failure cases: "Many MRIs exhibit high anisotropy, with section thicknesses exceeding 6 mm, making it challenging to detect small structures such as the iliac arteries and veins ... other MRIs display low contrast outside the area of interest". Fig 6 examples: small bowel under-segmentation, colon over-segmentation, pancreas incomplete, iliac artery incomplete, metatarsal incomplete. [EMPIRICAL-GENERALIZATION (internal test)]
- P-v1 Limitations: Dice < 0.9 "primarily due to the lower resolution and quality of most MR images. But also, errors in the ground truth annotations reduced the accuracy." P-v1 Fig 5 (breast exam with little abdominal contrast) is an example of reference-standard errors. [AUTHOR-RECOMMENDATION]
- README: "not a medical device and is not intended for clinical usage" (l.50). Use `--fast` or `--roi_subset` on CPU (l.48). `--roi_subset` "Might be less accurate especially for small classes" (l.130). `--force_split` "Do not use this for small images" (l.265). Tasks marked * "are not trained on the full totalsegmentator dataset ... expect them to work less robustly" (l.116; covers `liver_segments_mr`, `liver_lesions_mr`). [AUTHOR-RECOMMENDATION]
- Per-structure weak spots in the published per-class results (`resources/results_all_classes_mr.json`, 80 structures, last changed 2024-09-16): Dice phalanges_feet 0.088, serratus_anterior 0.23, teres_major 0.511, iliac_vena_right 0.598, trapezius 0.636. Within `total_mr` classes: iliac_vena_right 0.598, iliac_vena_left 0.694, pancreas 0.70, iliac_artery_right 0.716, adrenal R/L 0.721/0.733, scapula_right 0.728, clavicula_left 0.733, prostate 0.743. The file does not state whether values are medians/means, which model version, or which test set; matching the 80-structure set suggests the P-v2 internal test set [INFERENCE]. [EMPIRICAL-GENERALIZATION (internal test)]

---

## 7. Evaluation and generalization evidence

All values are from the P-v2 Table 2 and text (pseudomedian [95% CI]). Reference standard = radiologist-reviewed annotations produced by the same model-assisted workflow, which in places started from MRSegmentator drafts (S3). See D9.

| Test set | n | Model | # structures | Dice | NSD (3 mm) | Tag |
|---|---|---|---|---|---|---|
| Internal MRI test (Basel + IDC mix? composition not reported) | 55 MRI | TS-MRI | 80 | 0.839 [0.825, 0.851] | 0.907 [0.895, 0.919] | EMPIRICAL (internal) |
| Internal MRI test | 55 | TS-MRI | 50 | 0.862 [0.849, 0.874] | 0.941 [0.931, 0.950] | EMPIRICAL (internal) |
| Internal MRI test | 55 | TS-MRI-3 (3 mm) | 50 | 0.779 [0.757, 0.799] | 0.858 [0.839, 0.877] | EMPIRICAL (internal) |
| Internal MRI test | 55 | TS-MRI vs MRSegmentator | 40 | 0.862 vs 0.759 | 0.932 vs 0.833 | EMPIRICAL (internal) |
| Internal MRI test | 55 | TS-MRI vs AMOS nnU-Net | 13 | 0.838 vs 0.560 | 0.919 vs 0.655 | EMPIRICAL (internal) |
| TotalSegmentator CT test | 89 CT | TS-MRI / TS-CT / MRSeg | 40 | 0.966 / 0.970 / 0.944 | 0.996 / 0.997 / 0.984 | EMPIRICAL (internal CT) |
| AMOS22 external | 20 MRI | TS-MRI vs MRSeg | 40 | 0.886 vs 0.860 | 0.946 vs 0.930 | EMPIRICAL-GENERALIZATION |
| AMOS22 external | 20 MRI | TS-MRI vs AMOS nnU-Net | 13 | 0.807 vs 0.907 | 0.886 vs 0.972 | EMPIRICAL-GENERALIZATION |
| CHAOS external | 20 MRI | TS-MRI vs MRSeg | 40 | 0.890 vs 0.819 | 0.976 vs 0.948 | EMPIRICAL-GENERALIZATION |
| CHAOS external | 20 MRI | TS-MRI vs AMOS nnU-Net | 13 | 0.865 vs 0.730 | 0.965 vs 0.897 | EMPIRICAL-GENERALIZATION |

- External reference labels: "Since the two external test sets (AMOS and CHAOS) do not contain reference segmentation masks for all anatomic structures, the missing ones were manually added by a board-certified radiologist (TAD ...)". The external references are therefore partly author-created. [DOCUMENTED]
- Remarkable inconsistency: on the AMOS set, Table 2 lists only 40-structure and 13-structure rows. CHAOS is an abdominal dataset, yet 40-structure results are reported (how non-visible structures were handled is not reported). [UNKNOWN]
- Ablation (P-v2 Table 3, 50 structures, internal MRI test): MRI+CT 0.862, MRI-only 0.845, CT-only 0.040 Dice. On the CT test set: MRI+CT 0.966, MRI-only 0.739, CT-only 0.971. "incorporating CTs enhances MRI segmentation". [EMPIRICAL-GENERALIZATION]
- P-v1 (older model) external AMOS (13 structures): TS-MRI 0.801, MRSeg 0.836, AMOS 0.907. "MRSegmentator outperformed TotalSegmentator MRI by 2 points" on 13 abdominal structures (internal test). This was superseded by P-v2 numbers. [EMPIRICAL, historical]
- No per-sequence, per-orientation, per-field-strength or per-vendor subgroup results were found in P-v1 or P-v2 text. [UNKNOWN]
- Aging study (P-v2): `total_mr`-type model applied to 8672 Basel abdominal T1-weighted MRIs. Failure exclusion used volume lower bounds (S6). The number of failed segmentations is **not reported** in the text. This is an application, not an accuracy evaluation. [EMPIRICAL (application)]
- `--fastest` (6 mm), `vertebrae_mr`, `body_mr`, `tissue_types_mr` (shipped), `face_mr`, `appendicular_bones_mr`, `thigh_shoulder_muscles_mr`: no MR accuracy results found apart from the per-class JSON for the paper structure set. [UNKNOWN]

---

## 8. Overlap with IDC / TCIA

### 8.1 Datasets table

| Dataset | Role | n (unit) | Modality | Sequences | Origin | Public? | TCIA/IDC link (as documented) |
|---|---|---|---|---|---|---|---|
| Univ. Hospital Basel PACS MRI | train + internal test | 576 "MRI examinations" stated in Methods (see D1); 1 random series per exam | MRI | mixed (T1, T2, PD named; others not reported) | Basel, Switzerland, 2011-2023; "4 different sites", 30 scanners, 3 vendors (whole MRI set) | Yes, as part of Zenodo MRI dataset v2.0.0 (616 MRI, CC-BY-NC-SA-2.0) | Not TCIA [DOCUMENTED as PACS-sourced] |
| IDC MRI | train (and possibly internal test; not reported) | 116 "MRIs" (P-v2); 47 in P-v1 | MRI | not reported | NCI Imaging Data Commons; 22 sources listed in Suppl. S1 | Yes (IDC) | **Yes, from IDC/TCIA**, see 8.2 |
| TotalSegmentator CT dataset (subset) | train | 527 CT (random ~half of TS-CT training set) | CT | n/a | Basel PACS; TS-CT paper: "1368 CT images were randomly sampled from the years 2012, 2016, and 2020 from the University Hospital Basel ... PACS", "8 different sites and 16 different scanners" | Yes (Zenodo 6802613; now v3.0.0 with 1939 CT, CC-BY-4.0) | Not documented as TCIA (PACS-sourced per arXiv 2208.05868 §Methods) |
| TotalSegmentator CT test set | test (CT) | 89 CT | CT | n/a | as above | Yes (meta.csv split) | Not TCIA (as above) |
| Internal MRI test | test | 55 MRI ("only MRI") | MRI | not reported | Composition (Basel vs IDC) not reported | Included in Zenodo 616 [INFERENCE: 616 = 561 + 55] | Unknown whether any IDC cases are in the test set [UNKNOWN] |
| AMOS22 MRI | external test | 20 MRI ("from the AMOS22 challenge test set"; P-v1 says "20 MR validation images") | MRI | not reported in TS papers | AMOS22 challenge (Zenodo 7262581) | Yes | Not documented as TCIA in TS sources [UNKNOWN in TS sources] |
| CHAOS MRI | external test | 20 MRI ("CHAOS challenge test set") | MRI | not reported in TS papers | CHAOS challenge (Zenodo 3362844) | Yes | Not documented as TCIA in TS sources |
| Basel aging-study cohort | application | 8672 abdominal T1w MRIs (from 9408) | MRI | T1-weighted | Basel 2011-2023 | No | n/a |
| liver_segments_mr data | train (subtask) | 115 cases (Zenodo) / "120subj" (weights) | MRI | not reported | not reported | Zenodo 20272491 | not reported |
| liver_lesions_mr data | train (subtask) | not reported (weights "750subj", CT+MRI) | MRI (+CT?) | not reported | not reported | Zenodo 20272347 | not reported |
| v3 MRI dataset (v3.0.x models only) | train (v3) | 1296 MRI (adds 246 whole-body, 249 pediatric, 170 prior failures) | MRI | not reported | not reported | Zenodo 22688334, CC-BY-4.0 | "contains some images from IDC" |

### 8.2 IDC sources listed in P-v2 Supplement S1 (identical list in P-v1 S4)

Collection names and DOIs are quoted from the paper's supplemental references. The TCIA short names in parentheses come from the paper titles. Where the paper cites a journal article rather than a TCIA DOI, the TCIA collection mapping is marked [INFERENCE].

1. TCGA-LIHC (doi 10.7937/k9/tcia.2016.immqw8uq) [DOCUMENTED]
2. "A radiomics model from joint FDG-PET and MRI texture features ... soft-tissue sarcomas of the extremities" (Vallières et al., Phys Med Biol 2015, doi 10.1088/0031-9155/60/14/5471). The paper cites the article, not a TCIA DOI. Probable TCIA/IDC collection: "Soft-tissue-Sarcoma" [INFERENCE]
3. CPTAC-CCRCC (doi 10.7937/k9/tcia.2018.oblamn27) [DOCUMENTED]
4. TCGA-BLCA (doi 10.7937/k9/tcia.2016.8lng8xdr) [DOCUMENTED]
5. "The Cancer Genome Atlas Cervical Kidney renal papillary cell carcinoma [KIRP]" (doi 10.7937/k9/tcia.2016.acwogbef). The title is verbatim from the paper and appears garbled; the DOI corresponds to TCGA-KIRP [INFERENCE]
6. TCGA-KIRC (doi 10.7937/k9/tcia.2016.v6pbvtdr) [DOCUMENTED]
7. ACRIN 6668 / NSCLC-FDG-PET (doi 10.7937/tcia.2019.30ilqfcl) [DOCUMENTED]
8. CPTAC-SAR (doi 10.7937/tcia.2019.9bt23r95) [DOCUMENTED]
9. CPTAC-CCRCC-Tumor-Annotations (doi 10.7937/skq4-qx48), an annotation collection [DOCUMENTED]
10. CPTAC-PDA (doi 10.7937/k9/tcia.2018.sc20fo18) [DOCUMENTED]
11. CPTAC-PDA-Tumor-Annotations (doi 10.7937/bw9v-bx61) [DOCUMENTED]
12. TCGA-KICH (doi 10.7937/k9/tcia.2016.yu3rbczn) [DOCUMENTED]
13. TCGA-SARC (doi 10.7937/k9/tcia.2016.cx6ylsux) [DOCUMENTED]
14. CPTAC-LUAD (doi 10.7937/k9/tcia.2018.pat12tbs) [DOCUMENTED]
15. CPTAC-CM (doi 10.7937/k9/tcia.2018.odu24gze) [DOCUMENTED]
16. Stony Brook University COVID-19 Positive Cases (doi 10.7937/tcia.bbag-2923); TCIA short name COVID-19-NY-SBU [INFERENCE]
17. CMB-LCA (doi 10.7937/3cx3-s132) [DOCUMENTED]
18. CMB-MML (doi 10.7937/szkb-sw39) [DOCUMENTED]
19. CMB-CRC (doi 10.7937/djg7-gz87) [DOCUMENTED]
20. Pseudo-PHI-DICOM-Data (Rutherford et al., Sci Data 2021) [DOCUMENTED]
21. "Image segmentations produced by BAMF under the AIMI Annotations initiative" (Zenodo 10.5281/zenodo.10081112), an IDC analysis result, not an image collection [DOCUMENTED]
22. IDC paper itself (Fedorov et al. 2023) [DOCUMENTED]

- Per-collection counts, Patient/Study/Series UIDs, IDC release version and sequence types of the 116 IDC MRIs are **not reported** in the papers. The Zenodo `meta.csv` "source" column may identify them (not downloaded, so unverified). [UNKNOWN]
- Sex is "Unknown" for exactly 116 MRI in P-v2 (and 47 in P-v1, equal to the IDC count there). This suggests the unknown-sex rows are the IDC cases [INFERENCE]. If so, the age criteria (18-100) may not have been verifiable for IDC cases; the papers do not address this [INFERENCE/UNKNOWN].
- Implication for an IDC cohort: any IDC MR series from the 19 image collections above may be in the `total_mr` training set (or internal test set). Independent evaluation on IDC must exclude the exact training series. That requires the Zenodo meta.csv "source" identifiers or equivalent; it cannot be inferred from collection membership alone. [INFERENCE]
- MRSegmentator drafts were used in annotation (S3). This matters for any TotalSegmentator vs MRSegmentator agreement analysis because the reference labels are not independent of MRSegmentator for 12 structures. [DOCUMENTED + INFERENCE on implication]

---

## Discrepancies (recorded, not reconciled)

| ID | Topic | Value A (source) | Value B (source) |
|---|---|---|---|
| D1 | In-house MRI count | "576 MRI examinations were randomly sampled ... from the University Hospital Basel" (P-v2 Methods). 576 + 116 IDC = 692 | Total MRI = 616 (P-v2 Results, abstract, Zenodo title). Table 1 known-sex MRI = 258 + 242 = 500, unknown = 116 |
| D2 | Number of structures | P-v1: "59 anatomical structures" (56 classes + 3 tissue) | P-v2/RAD: 80 structures. 2.18.0 `total_mr`: 50 classes. CHANGELOG 2.5.0: "50 main classes instead of 56" |
| D3 | Number of models for the 1.5 mm structures | P-v2: "the anatomic structures were split into 6 models" | Code 2.18.0: `total_mr` = 2 models (850/851) + separate tasks 855/856/857/925. The 925 tissue model is "903subj", not 1088, and was "improved" in 2.8.0 |
| D4 | Tissue class names | P-v2 S2: "subcutaneous adipose tissue, skeletal muscle, visceral adipose tissue" | Code/README: subcutaneous_fat, torso_fat, skeletal_muscle (P-v1 also says "torso fat") |
| D5 | Per-class results URL | P-v2: `.../resources/results_all_anatomic structures_mr.json` | File existing at `c59be95`: `resources/results_all_classes_mr.json` (P-v1 URL). The P-v2 URL path does not exist in the tree |
| D6 | AMOS external subset | P-v2: "20 MRI examinations from the AMOS22 challenge **test** set" | P-v1: "the 20 MR **validation** images from the AMOS22 challenge" |
| D7 | Software requirements | README: Python >= 3.10, PyTorch >= 2.0.0 | setup.py: `python_requires='>=3.9'`, `torch>=2.1.2` |
| D8 | Input resampling order default | CHANGELOG 2.15.0: default "remains 3" | 2.16.0+ default 1 (code `-ro` default 1). v3.0.0 changes it back to 3 |
| D9 | Reference standard independence | P-v2: "This final model was independent of the intermediate models ... reduced bias in the test set to a minimum" | Same paper S3: MRSegmentator used to create first drafts for 12 structures, and the reference is model-initialised and then reviewed |
| D10 | liver_segments_mr | Zenodo 20272491: "9 couinaud liver segments in 115 cases" | README: 8 segments (liver_segment_1..8); weights "120subj" |
| D11 | Dataset licence | Zenodo MRI v2.0.0 (616, matches 2.18.0 model): `cc-by-nc-sa-2.0` | Zenodo MRI v3.0.0: `cc-by-4.0` |
| D12 | Pinned "2.18.0" | `c59be95` setup.py says 2.18.0 | Git tag v2.18.0 = `184fa47`; `c59be95` = tag + 33 commits (MR config identical; see 0.2) |
| D13 | Sites | P-v2: MRIs from "4 different sites" | Methods describe only Basel PACS + IDC; the other sites are not named |
| D14 | Aging-study median age | P-v2 abstract and Table 1B: median 59 (IQR 45-70) | P-v2 Results text: "median 56 years, IQR 45-70" |

---

## Unavailable / unresolved

- **RAD (Radiology journal full text and supplement)**: `https://pubs.rsna.org/doi/10.1148/radiol.241613` returned HTTP 403 (Cloudflare challenge). Europe PMC: not open access, not in PMC; only the abstract was retrieved. P-v2 (author-accepted version) was used instead; differences between P-v2 and the published supplement are unverified.
- **Figures 1, 2 and 4 of P-v2 / Figure 4 of P-v1** (training distributions: sequence, orientation, slice thickness, field strength, vendor, body region; inclusion flow with IDC counts): not readable. Text extraction only, with no PDF renderer (`pdftoppm` absent) in this environment.
- **Zenodo meta.csv** (per-image source/IDC identifiers, possibly sequence metadata): inside a 5.1 GB zip; not downloaded per task constraints.
- **nnU-Net plans.json / dataset.json for weights 850-853** (exact normalization scheme, use_mask_for_norm, patch size, target spacing per plans): inside the weights zips; not downloaded (no weights). The normalization statement relies on paper S4 plus the nnU-Net default-mapping inference.
- Training data descriptions for `vertebrae_mr` (1076subj), `body_mr` (139subj), shipped `tissue_types_mr` (903subj), `face_mr`, `appendicular_bones_mr`: not found.
- Per-sequence / per-orientation / per-vendor subgroup accuracy: not reported.
- MR-specific runtime and memory: not reported (CT table only).
- Which IDC series (UIDs) and IDC release were used; whether any IDC cases are in the 55-case internal test set: not reported.
- AMOS/CHAOS provenance (institutions, TCIA status): not described in the TotalSegmentator sources; the primary AMOS/CHAOS papers were not consulted.

---

## Sources consulted (all accessed 2026-12-11)

| # | URL | What | Version / commit | Access |
|---|---|---|---|---|
| 1 | https://raw.githubusercontent.com/wasserth/TotalSegmentator/c59be95b839252dd993e1e32ff3369168d9f4eab/{README.md, CHANGELOG.md, setup.py, LICENSE, AGENTS.md, resources/improvements_in_v2.md, resources/train_nnunet.md, resources/results_all_classes_mr.json, resources/imgs/runtime_table.png, totalsegmentator/{python_api,nnunet,libs,map_to_binary,map_tasks_config,config,resampling,alignment,cropping,registry,dicom_io,postprocessing,nnunet_runtime_patches}.py, totalsegmentator/bin/{TotalSegmentator,totalseg_download_weights}.py} | Official repo files | c59be95 | OK (saved `raw/totalsegmentator/c59be95_*`) |
| 2 | https://api.github.com/repos/wasserth/TotalSegmentator/git/trees/c59be95...?recursive=1 | Repo tree | c59be95 | OK (`gh_tree_c59be95.json`) |
| 3 | https://api.github.com/repos/wasserth/TotalSegmentator/{commits/master, releases, tags, branches, compare/...} | HEAD, releases, tags, diffs | master 88060518 (2026-11-17) | OK. `gh` CLI was unauthenticated, so the unauthenticated REST API was used. Saved compare + releases JSON |
| 4 | https://raw.githubusercontent.com/wasserth/TotalSegmentator/v3.0.1/{CHANGELOG.md, setup.py, totalsegmentator/map_tasks_config.py} | v3 branch tag | v3.0.1 (f3f68e2) | OK (saved CHANGELOG + map_tasks_config) |
| 5 | https://raw.githubusercontent.com/wasserth/TotalSegmentator/master/totalsegmentator/map_tasks_config.py | Master task config | master | OK (scratch only) |
| 6 | https://pypi.org/pypi/totalsegmentator/json | PyPI latest | 2.18.0 | OK |
| 7 | https://arxiv.org/abs/2405.19492 | arXiv landing (versions v1 2024-05-29, v2 2025-02-26) | | OK (`arxiv_2405.19492_abs.html`) |
| 8 | https://arxiv.org/pdf/2405.19492v1 | P-v1 PDF | v1 | OK (pdf + txt) |
| 9 | https://arxiv.org/pdf/2405.19492v2 | P-v2 PDF (accepted version of Radiology paper incl. supplement S1-S8) | v2 | OK (pdf + txt) |
| 10 | https://arxiv.org/e-print/2405.19492v2 | Source bundle | v2 | Returned the PDF only (no LaTeX/figures); deleted duplicate |
| 11 | https://pubs.rsna.org/doi/10.1148/radiol.241613 | Radiology journal version | Radiology 2025;314(2):e241613 | **FAILED: HTTP 403** (Cloudflare) |
| 12 | https://www.ebi.ac.uk/europepmc/webservices/rest/search?query=DOI:10.1148/radiol.241613 | Abstract metadata (PMID 39964271) | | OK (`europepmc_radiol.241613.json`) |
| 13 | https://zenodo.org/api/records/14710732, /11367004, /14710732/versions | TotalSegmentator MRI dataset v1.0.0 (11367005, 298), v2.0.0 (14710732, 616), v3.0.0 (22688334, 1296) | | OK (JSON saved) |
| 14 | https://zenodo.org/api/records/6802613 | TotalSegmentator CT dataset (now v3.0.0, 1939 CT) | v3.0.0 | OK |
| 15 | https://zenodo.org/api/records/{20272491, 20272347, 17894703} | liver_segments_mr, liver_lesions_mr data; brain aneurysm model | | OK |
| 16 | https://arxiv.org/pdf/2208.05868 | TotalSegmentator CT paper (data origin of CT part) | latest (v2) | OK (pdf + txt) |
| 17 | https://raw.githubusercontent.com/MIC-DKFZ/nnUNet/master/nnunetv2/preprocessing/normalization/{map_channel_name_to_normalization.py, default_normalization_schemes.py} | nnU-Net normalization mapping | nnUNet master 3a1662f (2026-12-11). Note: master, not the version pinned locally | OK |
| 18 | Web search "TotalSegmentator MRI 1296 ... version 3 paper 2026" | Search for newer TS-MRI paper | | No newer TotalSegmentator MRI paper found. Results also surfaced an unrelated IMPACT-Seg preprint (arXiv 2611.32903), which was not read for this file |
