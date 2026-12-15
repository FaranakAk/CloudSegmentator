# MRSegmentator: primary-source characterization

> **Supersession note (added 2026-12-11, report r2).** This is a preliminary evidence file. Its original text is kept unchanged below. Line numbers cited here are those of the original text, before this note was inserted. Later integrated analysis supersedes the following "unknown" or "not inspected" findings; where they differ, `../model_characterization_report.md` takes precedence.
> - Lines 117–119, on target spacing, intensity normalization and `plans.json` not inspected: read from the locally stored pinned v1.2 checkpoint (`Dataset050_ukbb_inhouse_nako`): channel "MR", ZScoreNormalization, 3d_fullres 1.5 mm isotropic, `numTraining` 3749. This leaves the discrepancy with the documented 3,549 unresolved [`nnunet_plans_summary.json`].
> - Lines 176 and 188, on IDC images in the TS-MRI v1 test split: the extracted v1 `meta.csv` shows 9 of the 30 test-split images are IDC-sourced [TS-META1]. MRSegmentator evaluated 29 of 30, and the omitted image is not identified, so 8 or 9 IDC-sourced images were evaluated.
> - Lines 32–34, on the evaluated checkpoint: unchanged. The report separates the documented preprint checkpoint (v1.1) from the inferred journal checkpoint (v1.1, by numeric match).


- Model: MRSegmentator (Häntze, Xu et al.; Charité Berlin / TUM)
- Pinned locally: `mrsegmentator==2.0.0`, GitHub `hhaentze/MRSegmentator` commit `96585773261ce149e743aff5ccf65ee29522e335`, `base` weights v1.2
- Access date for all sources: 2026-12-11 (unless stated otherwise)
- Investigator scope: independent primary-source review. I did not query IDC, run models, or download weights or images.
- Raw sources saved (untrusted, never executed) under `evidence/raw/mrsegmentator/`. Repo files are under `raw/mrsegmentator/repo_96585773261ce149e743aff5ccf65ee29522e335/`. Line numbers below refer to those files at the pinned commit.

Category tags: [DOCUMENTED-TRAINING] [HARD-REQUIREMENT] [AUTHOR-RECOMMENDATION] [EMPIRICAL-GENERALIZATION] [INFERENCE] [UNKNOWN]

Short source keys used below:
- **J** = journal article: Häntze H, Xu L, et al. "Segmenting Whole-Body MRI and CT for Multiorgan Anatomic Structure Delineation." *Radiology: Artificial Intelligence* 2025;7(6):e240777, doi:10.1148/ryai.240777, CC BY 4.0, PMID 40767616. The publisher site (pubs.rsna.org) returned HTTP 403. I read the publisher-typeset PDF that the MDC institutional repository hosts: https://edoc.mdc-berlin.de/id/eprint/25588/1/25588oa.pdf (SHA-256 `5fa6220b…2c2c`; full hash in Sources). Page numbers are those printed in the journal.
- **A1/A2/A3** = arXiv 2405.06463 v1 (10 May 2024), v2 (13 May 2024), v3 (14 Nov 2024; PDF dated 18 Nov 2024)
- **R** = repo at the pinned commit (`README.md`, `CHANGELOG.md`, `src/…`, `evaluation/…`, `utils/…`)
- **GH-REL** = GitHub releases API (`raw/.../releases.json`)
- **GH-ISSUE n** = GitHub issue or PR n in hhaentze/MRSegmentator (author replies come from account `hhaentze`)

---

## 1. Versions, weights, nnU-Net configuration, options, licence

| Fact | Tag | Source / quote |
|---|---|---|
| Package version 2.0.0. `python_requires >=3.10,<3.14`. Dependencies: `torch>=2.3,<=2.10,!=2.9`, `nnunetv2>=2.2.1,<=2.8.0`, `pydicom`, `highdicom` | DOCUMENTED (packaging) | R `setup.cfg` [metadata]/[options] |
| The pinned commit `9658577…` is the **current HEAD** of the default branch ("Update badges in Readme", 2026-09-11T12:19:21Z). The pinned code does not differ from HEAD. | — | GitHub commits API, `raw/.../commits_head.json` |
| PyPI latest = 2.0.0, uploaded 2026-07-06. Full PyPI history: 1.0.0 (2024-04-15) … 1.1.0 (2024-05-18), 1.2.0 (2024-08-22), 1.2.1–1.2.3, 1.3.0 (2025-08-09), 1.3.1, 1.3.2 (2026-05-26), 2.0.0 | — | https://pypi.org/pypi/mrsegmentator/json (`raw/.../pypi_mrsegmentator.json`) |
| Weight registry: `base` → version 1.2, URL `…/releases/download/v1.2.0/weights.zip`, sha256 `dd26c1b511908a1f2a752b7fe8f5ca9c5603fc3e69fa52f57bf3ccdd52ceb286`. `body_comp` → version 1.0, Zenodo record 21211879 `body_comp_weights.zip`, sha256 `3ec490f641dd1aebdd4d2f497e69f8c9f2e4060a45c7d0d69c3ea0e74daf1550` | DOCUMENTED (code) | R `src/mrsegmentator/config.py` L21–34 |
| Latest weight release on GitHub = **v1.2.0** (2024-08-22, asset `weights.zip`, 1,150,758,476 bytes). This matches the pinned registry, so no difference between pinned and latest weights. | — | GH-REL |
| **Weights v1.0.0**: not listed among GitHub releases or tags; only v1.1.0 and v1.2.0 exist there. CHANGELOG: "v1.0.0 (10/05/2024) – First release". | — | GH-REL, `tags.json`, R `CHANGELOG.md` |
| **Weights v1.1.0** (2024-05-18): "MRSegmentator v1.0.0 can sometimes mix left & right classes. Therefore, I retrained the model using the `nnUNetTrainerNoMirroring` trainer." The CHANGELOG also says the `remap_left_right(...)` post-processing was removed. | DOCUMENTED-TRAINING | GH-REL v1.1.0; GH-ISSUE 8; R `CHANGELOG.md` v1.1.0 |
| **Weights v1.2.0** (2024-08-22): "NAKO sequences (Dixon, T2-HASTE) were previously used for evaluation – We added the sequences to the training data and retrained the model". | DOCUMENTED-TRAINING | GH-REL v1.2.0; GH-ISSUE 14; R `evaluation/Readme.md` L42–44 |
| **Weights the paper evaluated:** the repo states the preprint evaluated v1.1: "In our [preprint] (version 1.1) we evaluate MRSegmentator on external data, which we excluded from the training pipeline." The repo also says users who want the model trained without NAKO can install 1.1 via pip. | DOCUMENTED | R `utils/Readme.md` L2–3; R `evaluation/Compare_Versions.ipynb` cell 0 |
| The journal and arXiv v3 report NAKO as an external test set. Their NAKO per-class DSCs match the repo's "v1.1" column (e.g. portal/splenic vein 0.64 vs csv 0.6366; spleen 0.91 vs 0.914). The journal text does not state a weights version. | INFERENCE (numeric match) | J Table 2 and Results; A3 Table A2; R `evaluation/csvs/classwise_results.csv` |
| arXiv v1 (10 May 2024) predates v1.1 weights (18 May 2024). It describes a left/right post-processing step, which matches the v1.0 code. So v1 most likely reports v1.0 weights. | INFERENCE | A1 §3.3 ("We implemented a postprocessing step…"); R `CHANGELOG.md` |
| **Consequence for the pinned weights (v1.2):** NAKO is training data for v1.2, so the published NAKO "external" results do not describe the v1.2 weights as an external test. For v1.2 the repo reports NAKO results only "in a 5-fold cross-validation setting". | DOCUMENTED + INFERENCE | R `evaluation/Compare_Versions.ipynb` cell 0 ("*We evaluated the NAKO scans in a 5-fold cross-validation setting.") |
| nnU-Net configuration (paper): "This final training was performed using the 3 d_fullres_no_flipping configuration of nnU-Net version 2 … with an increased batch size of eight. Other training parameters were kept at default values." 5-fold cross-validation. | DOCUMENTED-TRAINING | J p.4 "Model training"; A3 §2.2 item 3 |
| nnU-Net trainer (release notes): `nnUNetTrainerNoMirroring`. In nnU-Net v2.6.0 source, this trainer sets `mirror_axes = None` and `self.inference_allowed_mirroring_axes = None`. | DOCUMENTED (release) + code | GH-REL v1.1.0; nnU-Net v2.6.0 `nnUNetTrainerNoMirroring.py` L29–35 |
| Inference default: 5-fold ensemble `(0,1,2,3,4)`, `checkpoint_final.pth`, `tile_step_size=0.5`, `use_gaussian=True`, `use_mirroring=True` | HARD-REQUIREMENT (code default) | R `src/mrsegmentator/inference.py` L21, L57–72; `main.py` L61–66 |
| `use_mirroring=True` probably has no effect: nnU-Net uses `allowed_mirroring_axes` from the checkpoint, and that is None for NoMirroring-trained models. I cannot confirm this without inspecting the checkpoint. | INFERENCE | nnU-Net v2.6.0 `predict_from_raw_data.py` L91–92, L127, L552 |
| `--fast`: one fold (fold 0), `tile_step_size=0.8`, no mirroring. README: "accelerate segmentation by disabling ensembling, mirroring, and by using a larget step size". In the **Python API**, `fast=True` changes only the step size and mirroring. It keeps the default 5 folds unless `folds` is passed. | HARD-REQUIREMENT (code) | R `main.py` L61–66; `inference.py` L58–60 |
| `--fold <0-4>`: single fold. `--cpu_only`. The tool automatically falls back to CPU if no GPU, with this warning: "Running inference with multiple folds on CPU will be slow. We recommend setting --fold 0 … or setting the --fast flag." | AUTHOR-RECOMMENDATION | R `main.py` L68–76; `parser.py` L84–95, L129 |
| Ensemble vs single fold: NAKO GRE DSC 0.88 vs 0.87; NAKO T2-HASTE 0.85 vs 0.83; 33 s vs 23 s per scan on an A100. "Most of the computation time is needed for resampling the images on the CPU". | EMPIRICAL | R `evaluation/Readme.md` L4–14 |
| Body-composition model (`--body_comp`): separate weights v1.0 with 10 MRI-only classes. Its own paper (Communications Medicine, doi 10.1038/s43856-026-01888-w) is **not** reviewed here. Zenodo 21211879 describes application to NAKO (n=26,877) and UKB (n=18,974). | DOCUMENTED (README/Zenodo) | R `README.md`; Zenodo 21211879 description |
| Licence: Apache-2.0 (code) | DOCUMENTED | R `License.txt`; `setup.cfg` classifier; README badge |
| Weights licence: no separate licence statement found for `weights.zip` in the README, release notes or code. The journal article is CC BY 4.0. | UNKNOWN | GH-REL bodies, R `README.md` (checked) |
| Docker: README points to the MHub image `mhubai/mrsegmentator` described as "(v1.2)". This is third-party packaging and was not reviewed. | — | R `README.md` "Docker Image" |

## 2. Intended application, supported regions, label list

| Fact | Tag | Source / quote |
|---|---|---|
| Intended use: "Detect and segment 40 classes in MRI and CT of the abdominal / pelvic / thorax region." Also: "The segmentation works well on different sequence types, including T1- and T2-weighted, Dixon sequences and even CT images." | AUTHOR-RECOMMENDATION | R `README.md` header and intro |
| "Our datasets comprise MR images spanning from the shoulders to the knees." Structures were chosen "based on their inclusion in the TotalSegmentator CT target classes, visibility and delineability in MRI, clinical relevance, and consistent presence across the dataset." | DOCUMENTED-TRAINING | J p.4 "Target Anatomic Structures" |
| Five regions: chest (heart, lungs, esophagus); GI tract (liver, spleen, pancreas, gallbladder, stomach, duodenum, small bowel, colon); retroperitoneum (kidneys, adrenals, urinary bladder); musculoskeletal (spine, sacrum, hips, femurs, gluteus max/med/min, autochthonous, iliopsoas); vessels (aorta, IVC, portal/splenic vein, iliac arteries, iliac veins). | DOCUMENTED | J p.4; A3 Table A1; A1 Table 2 |
| Label map (index:class): 1 spleen, 2 right_kidney, 3 left_kidney, 4 gallbladder, 5 liver, 6 stomach, 7 pancreas, 8 right_adrenal_gland, 9 left_adrenal_gland, 10 left_lung, 11 right_lung, 12 heart, 13 aorta, 14 inferior_vena_cava, 15 portal_vein_and_splenic_vein, 16 left_iliac_artery, 17 right_iliac_artery, 18 left_iliac_vena, 19 right_iliac_vena, 20 esophagus, 21 small_bowel, 22 duodenum, 23 colon, 24 urinary_bladder, 25 spine, 26 sacrum, 27 left_hip, 28 right_hip, 29 left_femur, 30 right_femur, 31 left_autochthonous_muscle, 32 right_autochthonous_muscle, 33 left_iliopsoas_muscle, 34 right_iliopsoas_muscle, 35 left_gluteus_maximus, 36 right_gluteus_maximus, 37 left_gluteus_medius, 38 right_gluteus_medius, 39 left_gluteus_minimus, 40 right_gluteus_minimus | DOCUMENTED | R `README.md` "Class details" |
| Label definitions: "vertebrae were grouped into a single spine class, and lung lobes were merged due to poor tissue contrast and anisotropic voxel spacing". Author on GH: spine is "a single class that covers all vertebral bodies, exluding archs and intervertebral disks". | DOCUMENTED-TRAINING | J p.4; GH-ISSUE 23 (hhaentze, 2026-02-06) |
| Body-comp labels (separate model, MRI only): subcutaneous_fat, visceral_fat, L/R rectus abdominis, L/R oblique, L/R quadratus lumborum, abdominal_subcutaneous_fat, gluteofemoral_fat | DOCUMENTED | R `README.md` |
| Out-of-scope regions: on 5 TotalSegmentator-MRI test scans from other regions (hand, breast, brain, shoulder, lower limb) "small halucinations" occurred (fibula/tibia labelled femur, shoulder labelled spine, voxels labelled heart). Authors: "**don't use the model for regions that it wasn't trained for.**" | AUTHOR-RECOMMENDATION / EMPIRICAL | R `evaluation/Evaluate_on_TotalSegmentator-MRI.ipynb` cell 7 |
| TotalSegmentator MRI covers more structures, especially femoral muscles; "For studies focused on musculoskeletal anatomy, it thus provides valuable additional segmentations." | AUTHOR-RECOMMENDATION | J p.8 Discussion; R `evaluation/Readme.md` L40 |

## 3. Training data

### 3a. Datasets used to train the paper's model (v1.1). Additions for v1.2 follow.

| Fact | Tag | Source / quote |
|---|---|---|
| **UK Biobank (UKBB)**: "We accessed the MRI subset (Data-Field 20201-2, October 2023), which contains whole-body MRI scans from 69571 participants. For our study, we selected 1200 sequences from 50 randomly selected participants. Each participant's MRI data are divided into six 3D sections from the shoulders to the knees, with in-phase, opposed-phase, fat-only, and water-only images obtained using the Dixon technique for each segment." | DOCUMENTED-TRAINING | J p.2 "UK Biobank Dataset"; A3 §2.1.1 |
| Count unit: 1200 = 50 participants × 6 stations × 4 Dixon images. Each image counts as one "sequence"/"scan". Table 1: IN/OPP/W/F n=300 each. Sex M:19/F:31 participants (M:456/F:744 sequences). Age "40–69*" with footnote: "We did not have the social-demographics metadata of the UK Biobank data. Generally, the UK Biobank targets healthy individuals between the ages of 40 and 69". Scanner "1.5-T MRI". Application no. 105529. | DOCUMENTED-TRAINING | J Table 1A; A3 Table 1 and footnote |
| UKBB resolution: "Each sequence consists of 44–72 axial sections spaced 3–4.5 mm along the z-axis." In-plane spacing not reported. | DOCUMENTED-TRAINING | J p.2; A3 §2.1.1 |
| **In-house (Charité Berlin, Germany; the institution is inferred from the ethics committee and affiliation)**: "We screened our in-house data for participants with kidney tumors or cysts. From the resulting 690 participants, we randomly selected 180. We also excluded scans from three participants due to poor image quality… final dataset of 221 axial abdominal MRI sequences from 177 participants. Tumors were less than 7 cm in size in 213 scans and up to 13 cm in the remaining eight scans." | DOCUMENTED-TRAINING (institution = INFERENCE) | J p.2 "In-House Dataset"; ethics EA4/062/20 |
| In-house sequences: "approximately equal distribution of T1, T2-weighted fat-saturated, and postcontrast T1-weighted fat-saturated sequences". Table 1: T1 n=90, T2fs n=64, T1fs n=67. Scanners: "Siemens Magnetom Avanto 1.5-T and Vida 3-T". Age 37–83 (median 62). Sex M:121/F:56 participants, M:150/F:71 scans. Acquisition years not reported. | DOCUMENTED-TRAINING | J p.2, Table 1A |
| In-house resampling: "After acquisition, the sequences were exported and resized to a uniform voxel spacing of 1 × 1 × 1 mm, resulting in sequences consisting of 100 to 450 sections along the z-axis." Native spacing not reported. | DOCUMENTED-TRAINING | J p.2; A3 §2.1.2 |
| **TotalSegmentator CT dataset**: "publicly available dataset of 1228 CT examinations with a wide range of different pathologies, scanners, and acquisition protocols… From the 117 segmented structures, we selected a subset of 40 classes". Zenodo record 10047292 (v2.0.1). Table 1: 1228 participants/scans (M:716/F:510), age 15–98 (median 65), "20 different models". | DOCUMENTED-TRAINING | J p.2; Table 1A; Zenodo 10047292 |
| TotalSegmentator CT origin: Zenodo: "This dataset was created by the department of Research and Analysis at University Hospital Basel." TotalSegmentator paper: "CT images were randomly sampled from the years 2012, 2016, and 2020 from the University Hospital Basel picture archiving and communication system". The paper describes dataset v1 (1204 series); Zenodo v2 = 1228. | DOCUMENTED (dataset source) | Zenodo 10047292; arXiv 2208.05868 §Training dataset |
| How CT and MRI were combined: all three datasets were pooled into a single nnU-Net training set ("trained the final nnU-Net with fivefold cross-validation on the fully annotated images"). Ablation: "A second model, which we trained without CT scans, showed equal performance for NAKO MRI but reduced DSC scores in the AMOS22 CT set (0.59 vs 0.84)." Not reported: how input channels or normalization were set for mixed CT/MRI (see §5), sampling weights, and fold composition. | DOCUMENTED-TRAINING / UNKNOWN | J p.4, p.6 |
| Annotation selection: "We created our own annotations for the in-house, UKBB, and NAKO datasets, selecting as many participants as we could annotate within a 2-month time frame each." | DOCUMENTED-TRAINING | J p.2 |
| **Annotation procedure** (human-in-the-loop): (1) pre-segmentation by TotalSegmentator CT applied to MRI after "intensity inversion and histogram equalization"; "For UKBB data, we segmented water-only sequences and propagated labels to the remaining Dixon sequences"; "kidneys required only minor corrections, others such as muscles and bones needed complete reannotation". (2) "one radiology resident (L.X.) with 1 and two radiologists (K.K.B., L.C.A.) with 8 years of experience… refined and reviewed the presegmentations using MONAI Label and 3D Slicer". (3) nnU-Net retrained "each time 50 new MRI sequences were annotated… until the full training dataset of 1200 UKBB sequences and 221 in-house sequences was annotated". | DOCUMENTED-TRAINING | J p.4 "Annotation Strategy" |
| Not reported: which labels were manually corrected per case, per-label correction effort, inter-rater agreement for training labels, and whether every training label was reviewed. TotalSegmentator CT labels are the dataset's own (J: "both TotalSegmentator datasets included their own annotations"). | UNKNOWN | J p.2, p.4 (checked) |
| Population and disease: UKBB = population cohort (no individual demographics available to the authors). In-house = patients with kidney tumours/cysts. TotalSegmentator CT = clinical routine with various pathologies. | DOCUMENTED-TRAINING | J Table 1 and text |
| Ages <18: the TotalSegmentator CT range starts at 15 years. No other paediatric data reported. | DOCUMENTED-TRAINING | J Table 1A |
| Splits: 5-fold CV over the pooled training data. The fold assignment is not reported. A1 Table 3 reports 5-fold CV results by sequence (v1.0-era model): DSC T1 0.84, T2 0.77, T1fs 0.85, IN 0.76, OPP 0.79, W 0.82, F 0.78, CT 0.91. | DOCUMENTED-TRAINING (A1 only) | A1 Table 3 |

### 3b. v1.2 additions (pinned weights)

| Fact | Tag | Source |
|---|---|---|
| NAKO (Dixon IN/OPP/W/F + T2-HASTE) added to training for v1.2. NAKO = 50 participants, 25 F / 25 M, age 26–69, 3-T, "900 MRI sequences". German population-based cohort. The NAKO MRI covers 5 sites (Bamberg et al. 2015, ref 14 in J; that paper was not retrieved). | DOCUMENTED-TRAINING | GH-REL v1.2.0; J Table 1B, p.2 |
| Whether v1.2 also added the TotalSegmentator-MRI or AMOS data: not stated. The repo continues to use both as evaluation sets for v1.2, which implies they were not added (INFERENCE). | INFERENCE | R `evaluation/Readme.md` L42–52 |
| Exact NAKO form used for v1.2 training (per-station vs stitched; whether annotations for all 900 were used): not reported. | UNKNOWN | GH-REL v1.2.0, R evaluation readmes (checked) |

## 4. MRI sequences, orientation, resolution, coverage

| Fact | Tag | Source / quote |
|---|---|---|
| Training MRI contrasts: UKBB Dixon IN, OPP, W, F (1.5 T). In-house T1, T2fs, post-contrast T1fs (1.5 T Avanto + 3 T Vida). v1.2 adds NAKO T1 3D VIBE two-point Dixon IN/OPP/W/F and T2 HASTE (3 T). | DOCUMENTED-TRAINING | J Table 1, p.2 |
| **Acquisition orientation:** abstract (A3): "trained on 1,200 manually annotated 3D axial MRI scans from the UK Biobank". UKBB "44–72 axial sections". In-house "221 axial abdominal MRI sequences". Sagittal or coronal **acquisitions** are not reported in the training data. | DOCUMENTED-TRAINING | A3 Abstract; J p.2 |
| 2D vs 3D acquisition: UKBB "six 3D sections"; NAKO Dixon "T1-weighted 3D volumetric interpolated breath-hold examination". In-house acquisition type (2D multislice vs 3D) is not reported. T2 HASTE is a single-shot 2D technique by nature (INFERENCE, general MR physics, not stated by the authors). J says "Six datasets of three-dimensional (3D) MR or CT images" (meaning 3D volumes). | DOCUMENTED / INFERENCE | J p.2 |
| Spacing: UKBB z 3–4.5 mm. In-house resampled to 1 mm isotropic before training. NAKO stitched Dixon 1.4×1.4×3.0 mm (matrix 320×260×316), stitched HASTE 1.4×1.4×6.0 mm (320×260×80). | DOCUMENTED-TRAINING / test | J p.2 |
| Coverage: UKBB & NAKO Dixon shoulders→knees (UKBB 6 stations; NAKO Dixon 4 stations). NAKO HASTE shoulder→sacrum (2 stations). In-house abdominal. TotalSegmentator CT whole-body variety. | DOCUMENTED | J p.2 |
| Station stitching: NAKO stations were stitched for evaluation only. "Note that stitching is only done to increase the interpretability of results and is not required for inference (see also Fig S1)." Whether UKBB stations were stitched for training is not stated (the "six 3D sections" are counted individually: 1200 = 50×6×4). | DOCUMENTED / INFERENCE | J p.2 |
| Distribution tables: J Table 1 (counts by sequence type above). No table of TR/TE, field-of-view or slice-thickness distributions for training data. | DOCUMENTED / UNKNOWN | J Table 1 |
| Author comment on UKBB channels: "We do not use channel information; in your case you can just use any of the channels. Personally, I found that in-phase worked best but the differences were marginal." | AUTHOR-RECOMMENDATION | GH-ISSUE 21 (hhaentze, 2025-05-27) |
| Author: "A known problem are sagital sequences but even then it should work". | AUTHOR-RECOMMENDATION / limitation | GH-ISSUE 23 (hhaentze, 2026-02-06) |

## 5. Input requirements and inference preprocessing (code at pinned commit)

| Fact | Tag | Source |
|---|---|---|
| Accepted file types: `.nii`, `.nii.gz`, `.mha`, `.nrrd` | HARD-REQUIREMENT | R `src/mrsegmentator/utils.py` L11–35 |
| **Single-channel 3D scalar volume required**: `assert npy_image.ndim == 3`. 4D (time/multi-echo) and multi-component images fail this assertion. Author: "The input needs to be a single-channel 3d volume." | HARD-REQUIREMENT | R `simpleitk_reader_writer.py` L74–77; GH-ISSUE 21 |
| A 2D image file (ndim 2) fails the same assertion. A single-slice 3D volume would pass the assertion, but model behaviour on it is untested or not reported. | HARD-REQUIREMENT / UNKNOWN | same lines |
| **Header geometry requirement**: one TotalSegmentator-MRI test image was excluded "because it lacks orthonormal definition in the file header, a requirement for MRSegmentator". J: "due to incomplete header information". | HARD-REQUIREMENT (author-stated) | R `Evaluate_on_TotalSegmentator-MRI.ipynb` cell 3; J p.3 |
| **Computational reorientation**: every image is reoriented to LPS with `sitk.DICOMOrient(itk_image, "LPS")` before conversion to numpy. The spacing passed to nnU-Net is taken *after* reorientation (`spacing_itk`, reversed to z,y,x). Output is reoriented back to the original orientation, and the original spacing/origin/direction are restored. This is a computational step only. It does not make sagittal or coronal **acquisitions** equivalent to axial ones (through-plane resolution stays where it was acquired). | HARD-REQUIREMENT (code) | R `simpleitk_reader_writer.py` L65–96, L101–126 |
| `get_orientation_string` (used to restore the output orientation) carries the in-code comment "TODO evaluate if this is actually correct". | DOCUMENTED (code) | R `simpleitk_reader_writer.py` L30 |
| **Orientation bug history**: in versions before 1.3.2, the spacing given to nnU-Net was the *original* spacing, not the reoriented-image spacing. PR 24: "This worked correctly for LSP and RAS images, as they s[h]are the same z-axes. However, for orientations with other z-axes this caused serious missalignment". Fixed in v1.3.2 (2026-05-26), which the pinned 2.0.0 includes. | DOCUMENTED | GH-ISSUE/PR 24 diff; R `CHANGELOG.md` v1.3.2 |
| The published TotalSegmentator-MRI evaluation (16 axial, 5 sagittal, 3 coronal images) predates the fix. Results on non-axial images therefore may have been affected by this bug; the authors do not discuss this. | INFERENCE | R `Evaluate_on_TotalSegmentator-MRI.ipynb` cell 3; PR 24 |
| Resampling / target spacing: handled inside `nnUNetPredictor` according to the plans in the weights. The **target spacing is not reported** in the paper, README or code. | UNKNOWN | R `inference.py` L57–97 (no custom resampling) |
| **Intensity normalization: not determinable without the weights' `plans.json` / `dataset.json`.** MRSegmentator adds no normalization of its own. nnU-Net applies `CTNormalization` (global percentile clip + dataset mean/std) if the channel name is "CT", otherwise per-image z-score. The CT/MRI mix makes the channel name decisive. The paper does not report it. | UNKNOWN (critical) | nnU-Net v2.6.0 `map_channel_name_to_normalization.py` L6–24; `default_normalization_schemes.py` L27–66 |
| nnU-Net plans inspection: **not inspected.** No separately published `plans.json` was found (repo tree, release assets, Zenodo). It exists only inside the 1.15 GB `weights.zip`, which I did not download per the brief. | UNKNOWN | repo tree `tree_pinned.json`; GH-REL assets |
| Legacy mode: `MRSEG_WEIGHTS_PATH` pointing to a directory containing `plans.json` loads any nnU-Net v2 model with MRSegmentator's preprocessing. Version or checksum checks are skipped in that case. | DOCUMENTED (code) | R `config.py` L52–87, L253–268; README "Manage Weights" |
| Weights download is SHA-256-verified against the registry hash. The installed version is read from `version.json` inside the zip. | DOCUMENTED (code) | R `config.py` L157–247 |
| Splitting: `--split_level x` splits the volume recursively along the first array axis (z after LPS) into 2^x parts with overlap `2×split_margin` (default margin 3 voxels) and stitches them by concatenation. With splitting, images run sequentially. | DOCUMENTED (code) | R `utils.py` L53–74; `inference.py` L107–141; `parser.py` L116–127 |
| Memory: "MRSegmentator requires a lot of memory and can run into OutOfMemory exceptions when used on very large images. You can reduce memory usage by setting `--split_level` to 1 or 2." No numeric GPU or RAM requirement is stated. On AMOS MRI, split_level 1 gave DSC 0.87 vs 0.88, with time per scan 50 s vs 24 s. | AUTHOR-RECOMMENDATION / EMPIRICAL | R `README.md` Inference; `evaluation/Readme.md` L17–29 |
| `--batchsize` default: CLI 8, Python API `infer()` 3 | DOCUMENTED (code) | R `parser.py` L97–103; `inference.py` L32 |
| **DICOM input**: used only if no supported image files are found in the input directory. The directory is converted to NIfTI with `sitk.ImageSeriesReader`/`GetGDCMSeriesIDs`. If several series are present: "Multiple series found; using the first one" (warning only). README: "Make sure that there is only a single series UID in the directory". | HARD-REQUIREMENT / AUTHOR-RECOMMENDATION | R `main.py` L36–58; `src/dicom_helper/dicom_conversion.py` L48–85; README |
| DICOM detection walks subdirectories recursively (`os.walk`), but `GetGDCMSeriesIDs(dicom_dir)` reads only the given directory. Nested DICOM layouts may therefore be detected and then fail conversion. Multiple 3D volumes sharing one SeriesInstanceUID (e.g. multi-echo, multi-b, multi-phase stored in one series) would be read by GDCM as a single stack. This behaviour is untested. | INFERENCE (code reading) | R `dicom_helper/utils.py` L88–99; `dicom_conversion.py` L56–77 |
| DICOM SEG output (highdicom, BINARY, one segment per present label): `algorithm_identification` version is **hard-coded "1.2.3"** regardless of package or weights version. SNOMED codes do not encode laterality (Right/Left kidney share code 64033007; laterality appears only in `meaning`). Class codes exist only for the 40 base labels, so `--body_comp` with DICOM input would get base-model label names. | DOCUMENTED (code) + INFERENCE (body_comp) | R `dicom_conversion.py` L219–347 (L306 version); `class_codes.py` |
| Output geometry checks in DICOM SEG conversion: size mismatch raises an error. Spacing and origin mismatches only log a **warning**. The seg image takes the reference geometry via `CopyInformation`. | DOCUMENTED (code) | R `dicom_helper/utils.py` L61–74; `dicom_conversion.py` L233–235 |
| Running raw `nnUNetv2_predict` with these weights gave very different results. Author: "The only large difference should be that MRSegmentator automatically forces all images to be in the LPS coordinate system." | AUTHOR-RECOMMENDATION | GH-ISSUE 15 (2024-08-30) |
| Tested environments: CI matrix of Python 3.10–3.13, torch 2.3–2.10 (2.9 "known-incompatible"), nnunetv2 2.4.0–2.8.0 | DOCUMENTED | R `tests/compatibility/matrix.yaml` |

## 6. Documented limitations and author-recommended conditions

| Limitation / recommendation | Tag | Source |
|---|---|---|
| "the human in the loop may have introduced annotation bias" | DOCUMENTED | J p.9 |
| "the UKBB training data, while numerous in sequences (1200), represents only 50 unique participants, potentially limiting anatomic variety" | DOCUMENTED | J p.9 |
| Sex differences: higher DSC in males (0.89 vs 0.87, P=.009); "highlight the need for more balanced training datasets"; DSC correlated positively with age (r=0.37) | EMPIRICAL | J p.6, p.8–9 |
| Left-right confusion "occasionally in the pelvic region" (femur HD L 37.8 mm, R 18.9 mm), "likely due to nnU-Net's patch-wise design, limiting global context" | EMPIRICAL | J p.6, p.8 |
| Post-nephrectomy: "occasionally misclassifying colon as kidney in test data". Kidneys with tumours >7 cm segmented, "though some oversegmentation occurred with irregular tumor borders". | EMPIRICAL | J p.6 |
| Small structures: portal/splenic vein DSC 0.64 with vessel consistency 0.40 (fragmented); adrenals 0.56 (AMOS) | EMPIRICAL | J p.5–7, Table 3 |
| Failure types by sequence (NAKO): undersegmentation dominates; water-only tends to oversegment; fat-only "often failed to capture structures completely"; T2 HASTE most variable | EMPIRICAL | J p.6, Table 4, Fig 5 |
| Edge-of-FOV: "the model sometimes misses or incorrectly adds structures at the edge of an examination, resulting in a DSC of zero" (A1 only) | EMPIRICAL | A1 §3.3 |
| Do not use outside trained regions (hallucinations in hand/breast/brain/shoulder/lower-limb scans) | AUTHOR-RECOMMENDATION | R TotalSeg-MRI notebook cell 7 |
| Sagittal sequences are "a known problem" | AUTHOR-RECOMMENDATION | GH-ISSUE 23 |
| Wrong image orientation metadata leads to failed segmentation (user's issue resolved: "it was the orientation of the image that was wrong") | EMPIRICAL (user report) | GH-ISSUE 23 |
| Header must have an orthonormal direction definition | HARD-REQUIREMENT | R TotalSeg-MRI notebook cell 3 |
| Memory: use `--split_level`. On CPU use `--fold 0` or `--fast`. | AUTHOR-RECOMMENDATION | README; `main.py` L72–75 |
| No evidence that multimodality training improves single-modality MR inference: "Incorporating CT scans… did not demonstrably affect the quality of MR image segmentation." | EMPIRICAL | J p.8 |

## 7. External validation and generalization

Weights: the J and A3 results are for **v1.1** (see §1). Repo-reported v1.2 results are separate.

| Dataset | Result | Tag | Source |
|---|---|---|---|
| NAKO (50 participants; stitched: 200 GRE volumes = 4 contrasts × 50, plus HASTE), 3 T, external for v1.1 | Mean DSC IN 0.91±0.05, OPP 0.88±0.05, W 0.87±0.05, F 0.88±0.06 (40 classes); T2 HASTE 0.85±0.08 (24 classes). HD95 7.5–8.5 mm. | EMPIRICAL-GENERALIZATION | J Table 2 |
| NAKO test annotation: "manually annotated by the radiology resident and quality checked and refined by one of two board-certified radiologists" (the same team that annotated training data). Authors note "annotation bias may contribute to this advantage, as the same radiologists annotated both the training and test data." | DOCUMENTED | J p.4, p.8 |
| AMOS22 MRI (60 public train+val MRI; 13 classes, bladder and prostate excluded) | DSC 0.79±0.11; HD 8.4±7.0 | EMPIRICAL-GENERALIZATION | J Table 2 |
| AMOS22 CT (300) | DSC 0.84±0.12 (J) / 0.84±0.11 (A3) | EMPIRICAL | J Table 2; A3 Table 3 |
| TotalSegmentator-MRI test split (29 of 30; 16 axial, 5 sagittal, 3 coronal among the 24 with MRSeg-relevant labels; "13 different models") | DSC 0.74±0.21 vs TotalSegmentator MRI 0.75±0.22 (FDR=0.017, favouring TS-MRI). MRSeg better for 17 structures (J) / 18 (repo). TS-MRI better on musculoskeletal. | EMPIRICAL-GENERALIZATION | J Table 2, p.8; R `evaluation/Readme.md` L38; notebook cell 3 |
| Comparison with TotalSegmentator MRI (version not stated in J) | NAKO IN 0.91 vs 0.83; AMOS MRI 0.79 vs 0.75 (FDR<0.001). AMOS CT vs TotalSegmentator CT: 0.84 vs 0.84. | EMPIRICAL | J Table 2 |
| Repo v1.1 → v1.2 | NAKO GRE 0.88→0.91, NAKO T2 0.85→0.89 (5-fold CV, no longer external); AMOS MRI 0.79→0.79; AMOS CT 0.84→0.84; TotalSeg-MRI 0.74→0.74 (evaluation/Readme) or 0.72→0.74 (utils/Readme) | EMPIRICAL | R `evaluation/Readme.md` L46–52; `utils/Readme.md` L16–20; `classwise_results.csv` |
| Evaluation method (repo): MONAI Dice and 95th-percentile Hausdorff. **Both prediction and label are resampled with nearest-neighbour** (`Spacingd`, mode="nearest") to a fixed spacing before scoring (AMOS: 1.5×1.5×3.0 mm; TotalSeg-MRI: the eval_data default). | DOCUMENTED (code) | R `evaluation/eval_data.py` L35–79; AMOS notebook cell 4 |
| Generalization beyond the training distribution. Evidence: (a) AMOS MRI from Chinese hospitals, sequences undisclosed; (b) TotalSegmentator-MRI clinical-routine mix including sagittal and coronal images; (c) CT. What is not reported: per-sequence or per-plane breakdown for AMOS or TotalSeg-MRI, pediatric data, contrast-phase breakdown, low-field or very thick-slice data, diffusion or other non-anatomical contrasts. | EMPIRICAL / UNKNOWN | J; R notebooks |

## 8. Overlap with IDC / TCIA

| Dataset | Role | TCIA/IDC status | Tag | Source |
|---|---|---|---|---|
| UK Biobank | Train | Not TCIA/IDC; controlled access via UKBB (application 105529) | DOCUMENTED (access) | J p.2, Acknowledgments |
| Charité in-house | Train | Not public (author: data protection laws make sharing "very challenging") | DOCUMENTED | GH-ISSUE 9 |
| TotalSegmentator CT v2 (1228) | Train | University Hospital Basel PACS; Zenodo. No TCIA/IDC origin documented. | DOCUMENTED (origin) | Zenodo 10047292; arXiv 2208.05868 |
| NAKO | Test (v1.1); Train (v1.2) | Not TCIA/IDC; licensed access | DOCUMENTED | GH-ISSUE 9; J |
| AMOS22 | Test | Longgang District hospitals, Shenzhen, China; Zenodo 7262581. Not documented as TCIA/IDC. | DOCUMENTED (origin) | arXiv 2206.08023 §3.1; Zenodo 7262581 |
| **TotalSegmentator-MRI dataset v1.0.0** (Zenodo 11367005) | Test (29 test-split images) | **Partially from IDC**: Zenodo description: "it contains some images from IDC for further data diversity (see column 'source' in meta.csv)". The TS-MRI paper: "we added MRI examinations from Imaging Data Commons… (Supplemental Material S1)". **Whether any of the 29 test images MRSegmentator used are IDC-derived, and which collections, was not determined** (requires `meta.csv` inside the 2.4 GB zip or TS-MRI Supplement S1; neither retrieved). | DOCUMENTED (dataset) / UNKNOWN (test subset) | Zenodo 11367005; arXiv 2405.19492 "Training and internal test dataset" |
| Implication | No MRSegmentator *training* dataset is documented as TCIA/IDC-derived. IDC MRI would therefore be outside the training distribution for v1.1 and v1.2, as far as documented. Two caveats: the TotalSegmentator-CT pre-segmentation model and the TS-MRI evaluation set have their own provenance. Also, TotalSegmentator CT (a training dataset) is Basel-only per its documentation. | INFERENCE | — |

### Datasets table

| Dataset | Role (weights) | n + count unit | Modality | Sequences / contrasts | Origin | Public? | TCIA/IDC link documented |
|---|---|---|---|---|---|---|---|
| UK Biobank (DF 20201-2) | Train (all versions) | 1200 Dixon images ("sequences") from 50 participants (6 stations × 4 contrasts) | MRI 1.5 T | Dixon IN/OPP/W/F, axial 3D, z 3–4.5 mm | UK population cohort | Controlled access | No |
| Charité in-house | Train (all) | 221 sequences / 177 participants | MRI 1.5 T Avanto, 3 T Vida | T1 90, T2fs 64, post-contrast T1fs 67; axial abdominal; resampled 1 mm iso | Berlin, Germany (inferred); kidney tumour/cyst patients | No | No |
| TotalSegmentator CT v2 | Train (all) | 1228 CT exams / 1228 participants | CT | — | University Hospital Basel, Switzerland | Yes (Zenodo, CC BY 4.0) | No |
| NAKO | Test (v1.0/v1.1), Train (v1.2) | 900 "sequences" (station-level) / 50 participants. Stitched: 250 volumes (200 GRE + 50 HASTE; HASTE n=100 at station level per Table 1) | MRI 3 T | 3D VIBE 2-point Dixon IN/OPP/W/F; T2 HASTE | Germany, population cohort | Licensed | No |
| AMOS22 (train+val public) | Test | 60 MRI + 300 CT scans (1 scan per patient per dataset paper) | MRI, CT | MRI sequences not disclosed | Longgang hospitals, Shenzhen, China | Yes (Zenodo, CC BY 4.0) | Not documented |
| TotalSegmentator-MRI v1.0.0 test split | Test | 29 of 30 images (one excluded, header) | MRI, 13 scanner models | Mixed; 16 axial / 5 sagittal / 3 coronal (of 24 with relevant labels) | University Hospital Basel + some IDC images | Yes (Zenodo, CC BY-NC-SA 2.0) | Dataset includes some IDC images; test-subset overlap UNKNOWN |

---

## Discrepancies (recorded, not reconciled)

1. **In-house participant count:** A1, A3 and J text give 177 participants. A1/A3 Table 1 gives "171 (M:121, F:56)" (121+56=177). J Table 1A gives "177 (M: 121, F: 56)".
2. **UKBB data field / cohort size:** A1: "pancreatic MRI subset (data-field 20202, October 2023), which includes full-body MRI scans of 66,050 participants". A3/J: "MRI subset (Data-Field 20201-2…) … 69571 participants".
3. **Annotators:** A1: training labels by "A radiologist (LX)", and NAKO test "two board-certified radiologists manually refined segmentations". A3: "Three radiologists with one (LX) and eight (LA, KB) years"; test data "manually annotated by the three radiologists". J: "one radiology resident (L.X.) … and two radiologists (K.K.B., L.C.A.)"; test data "annotated by the radiology resident and quality checked and refined by one of two board-certified radiologists".
4. **NAKO test set:** A1 has 600 scans (OPP, W, F only). A3/J have 900 (IN, OPP, W, F, T2 HASTE). Table 1 lists HASTE n=100 (station-level) while the text says 250 stitched volumes in total.
5. **In-house sequence names:** A1: "T1, T2, and T1fs". A3/J: "T1, T2-weighted fat-saturated, and postcontrast T1-weighted fat-saturated". A3 says "different scanners", while A1 and J name the Avanto 1.5 T and Vida 3 T.
6. **Training data availability:** A1 Introduction says the training data was made publicly available. The author later stated (GH-ISSUE 9) this sentence "is regrettably incorrect".
7. **Training configuration wording:** paper "3d_fullres_no_flipping configuration" vs release note "`nnUNetTrainerNoMirroring` trainer". The plans/config name was not verified.
8. **TotalSegmentator-MRI comparison:** A3 0.74±0.21 vs 0.76±0.21. J 0.74±0.21 vs 0.75±0.22 with FDR. Structures where MRSeg is better: repo 18, J 17. TS-MRI sex: A3 M10/F10, J M9/F11.
9. **AMOS CT:** A3 0.84±0.11, HD 7.9±11.3. J 0.84±0.12, HD 8.6±11.7. AMOS MRI HD: A3 8.4±7.1, J 8.4±7.0. AMOS CT age range: Table 1 14–94 vs text 14–95.
10. **AMOS demographics in Table 1** (MRI "60 (M:55, F:45)", CT "300 (M:314, F:186)") are whole-dataset (600-image) figures, per the footnote and J text. They are not the 360 public images.
11. **TotalSeg-MRI v1.1 mean DSC:** `evaluation/Readme.md` 0.74 vs `utils/Readme.md` 0.72.
12. **split_level semantics:** README/parser: "2^x smaller images". `evaluation/Readme.md`: "splits the image into n^2 sections". Code: 2^x. evaluation/Readme also says split_level is "mutually exclusive with --batchsize and will set batchsize to 1". The code does not set batchsize; it runs images sequentially.
13. **Dates:** CHANGELOG "v2.0.0 (06/07/2027)" vs PyPI upload 2026-07-06. CHANGELOG "v1.0.0 (10/05/2024)" vs PyPI 1.0.0 upload 2024-04-15.
14. **DICOM SEG algorithm version** hard-coded "1.2.3" vs package 2.0.0 / weights 1.2.
15. **Batchsize default:** CLI 8 vs Python API 3.
16. **Spleen/liver DSC in Discussion** ("0.95 and 0.96") vs NAKO spleen 0.91 (Table A2/J Results). The 0.95 matches AMOS MRI. The text does not specify which dataset.
17. **TotalSegmentator-MRI class count:** Zenodo dataset "56 anatomical regions". MRSeg paper: "annotations for 59 anatomic structures". The repo mapping lists 56.
18. **Title:** A1/A2 "Robust Multi-Modality Segmentation of 40 Classes in MRI and CT Sequences". A3 "Multi-Modality Segmentation of 40 Classes in MRI and CT". J "Segmenting Whole-Body MRI and CT for Multiorgan Anatomic Structure Delineation". README: "40+10 Classes".

## Unavailable / unresolved

- nnU-Net `plans.json`/`dataset.json` (target spacing, patch size, **normalization scheme / channel name**, label ordering): not inspected. Not published separately; inside the 1.15 GB `weights.zip`. Resolving this needs approval to download the weights, or a ranged read of that single file from the zip.
- Journal supplement (Figs S1–S6, incl. Fig S1 on stitching): pubs.rsna.org returned HTTP 403. Not retrieved.
- Weights v1.0.0 release notes: no GitHub release or tag exists.
- Which TotalSegmentator-MRI test images are IDC-derived, and their collections: needs `meta.csv` (inside the 2.4 GB Zenodo zip) or TS-MRI Supplemental S1. Not retrieved.
- Training acquisition years, TR/TE, in-plane spacing (UKBB, in-house native), in-house acquisition type (2D/3D), CV fold assignment, per-label manual-correction records, inter-rater agreement: not reported in J, A1–A3, README or repo (all checked).
- Weights licence: not stated.
- Body-composition paper (Communications Medicine 2026): not reviewed (outside base-model scope).
- NAKO MRI protocol paper (Bamberg et al., Radiology 2015) and UK Biobank imaging paper (Littlejohns 2020): not retrieved. Sequence details above come from the MRSegmentator paper only.

## Sources consulted (accessed 2026-12-11)

| URL | What | Version / hash | Notes |
|---|---|---|---|
| https://api.github.com/repos/hhaentze/MRSegmentator/git/trees/96585773261ce149e743aff5ccf65ee29522e335?recursive=1 | Repo file tree | pinned commit | `raw/.../tree_pinned.json` |
| https://raw.githubusercontent.com/hhaentze/MRSegmentator/96585773…/{README.md, CHANGELOG.md, setup.cfg, pyproject.toml, License.txt, DCM_Helper_README.md, src/mrsegmentator/*.py, src/dicom_helper/*.py, evaluation/*, utils/*, tests/compatibility/matrix.yaml} | Code and docs | pinned commit; SHA-256: README `314e996a0436eed153b660c6669147e2c2b724ab7859b59087a4e4ce90d4e27f`, simpleitk_reader_writer.py `4a9cd8fa24e0b643934f9b03d3d5f15f793ba56283f35b82b52ae9f6613d2032`, inference.py `4ab0185c77746bd124dc69ee1101018f16e9e15ce30a3cef86a73b4b9dd779bb`, config.py `3f7280a5771e16f0b93505dd5db7b438883ee79c71fab82a51d80a416a23de55`, dicom_conversion.py `57ab8952ee67d06b299b054b3fca3ef5bcfa6046a2b8174323fd865fbd7ae914` | `raw/.../repo_9658…/` |
| https://api.github.com/repos/hhaentze/MRSegmentator/{releases,tags,commits} | Releases, tags, HEAD | releases.json SHA-256 `1dbd9f194cccd5dde2aac46b2e8e7067b320e522e4866a4459bc4cadfa7ee2c3` | `gh` CLI unauthenticated, so I used the REST API via curl |
| https://api.github.com/repos/hhaentze/MRSegmentator/issues/{8,9,14,15,21,23,24} (+comments, PR 24 files) | Author statements, orientation fix | — | `raw/.../github_issues/` |
| https://pypi.org/pypi/mrsegmentator/json | Version history | SHA-256 `f69a3c612ebd8f9fe2bbefd0f41e254557698783076edd055bc59adbbdcd83e4` | |
| https://arxiv.org/abs/2405.06463 ; /pdf/2405.06463v1, v2, v3 | Preprint versions | v1 `b8db1bbf620562030aeb29fa299dc2964952ad6a9c70db59bd15f927204aeab1`; v2 `ad6c80f549e02b0f4d343ba2fe656aa8ee284c9f14ecdcef1bc55edf5c820794`; v3 `af39a8c171463b369e1ee90bdc425d176ed14e74ae9102011560378686ac9fd1` | `raw/.../arxiv/` |
| https://doi.org/10.1148/ryai.240777 (pubs.rsna.org full/pdf/suppl) | Journal | — | **HTTP 403** (curl and WebFetch) |
| https://edoc.mdc-berlin.de/id/eprint/25588/1/25588oa.pdf | Journal article PDF (publisher typeset, CC BY 4.0) hosted by the MDC institutional repository | SHA-256 `5fa6220b7600bf010a0483113623aaf7c7c23d9120a096e58cfa112a13954c2c` | Repository copy of the primary article. Supplement not included. |
| https://opus.bibliothek.uni-augsburg.de/opus4/files/124631/124631.pdf | Alternative repository copy | — | **Connection failed** (timeout) |
| https://api.crossref.org/works/10.1148/ryai.240777 ; Europe PMC REST search | Journal metadata and abstract | — | Not in PMC |
| https://zenodo.org/api/records/10047292, 11367005, 7262581, 21211879 | Dataset/weights records | — | `raw/.../training_dataset_sources/` |
| https://arxiv.org/pdf/2208.05868 | TotalSegmentator CT paper (dataset origin) | `fecb11c06fe64d15e08195d321bfa22fc44a1c42192a6ceac2254c4f8cf91b1e` | |
| https://arxiv.org/pdf/2206.08023 | AMOS paper (origin) | `e86b5959e6d42a057c69c8c4696a9a6a7e9a378f186b9423209463c423f8c4dd` | |
| https://arxiv.org/pdf/2405.19492 | TotalSegmentator MRI paper (IDC inclusion) | `1ab031b60fc5047ae468f354a614409ea63751250660ec2e586f54f174940878` | Supplement S1 not retrieved |
| https://arxiv.org/pdf/2405.03713 | Same authors' inverted-CT pre-segmentation preprint | `3594c201a9708b435d2c6b4a8056a1ac2233d102641523fde80cd4859ffd3531` | No normalization details for MRSegmentator |
| https://raw.githubusercontent.com/MIC-DKFZ/nnUNet/v2.6.0/nnunetv2/… (NoMirroring trainer, predictor, normalization) | nnU-Net behaviour | tag v2.6.0 | The nnU-Net version that produced the weights is unknown, so v2.6.0 (CI baseline) was used for reference |
| WebSearch (title query) | Located repository copies of J | — | Secondary discovery only; no facts taken from search snippets |

Secondary sources: none used for facts. The MHub Docker image and the GitHub issue reporters (non-author users) are flagged where cited. Only author (`hhaentze`) replies are used as author statements.
