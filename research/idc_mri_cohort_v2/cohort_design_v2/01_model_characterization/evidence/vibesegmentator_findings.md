# VIBESegmentator: primary-source characterization

> **Supersession note (added 2026-12-11, report r2).** This is a preliminary evidence file. Its original text is kept unchanged below. Line numbers cited here are those of the original text, before this note was inserted. Later integrated analysis supersedes the following "unknown" or "not read" findings; where they differ, `../model_characterization_report.md` takes precedence.
> - Items 1.11, 5.4, 5.5 and 5.6 and line 196, on model-100 `dataset.json` / `plans.json` being unknown: read from the locally stored pinned `Dataset100` checkpoint (100.zip SHA-256 matches the project's download manifest). Values: orientation RAS, spacing [3, 1.40625, 1.40625], channel "any", ZScoreNormalization, `numTraining` 8623 (unit unexplained; discrepancy with 2,897 series unresolved), label 20 "rib (ct only)" [`nnunet_plans_summary.json`]. Which model ID the paper evaluated (item 1.3) remains unknown.
> - Item 4.5, sagittal T2w TSE: the report now cites this as documented non-axial training data, computationally resampled to the axial grid.


- Prepared: 2026-12-11 (all sources accessed 2026-12-11 unless stated otherwise)
- Scope: one model (VIBESegmentator) for the four-model comparison. No cohort design, IDC queries, model runs or weight downloads were done.
- Pinned code: `robert-graf/VIBESegmentator` @ `d72826eddb5cc4ce3cd84195aeb5fd708941a3ce` (2026-08-28). This is also current `main` HEAD on 2026-12-11. Inference code: `Hendrik-code/TPTBox` tag `v1.1.0` = `72c00d7e0b35afac619839acae8878dc9ea9457e` (commit date 2026-10-19).
- Local pinned copies (`environment/vibeseg-tpt110-cu128/vibe_source_d72826e/`): `run_VIBESegmentator.py` (SHA-256 `8cd1f1d38d55114706dac2348370fc64b7464089458f0c916538cb0cb11cfcf9`) and `README.md` (`10bd9633af7c65aebca508cba740fbae36e7d6268760a5a62d28ffd4a8d421de`) are byte-identical to `raw.githubusercontent.com/.../d72826e.../` downloaded on 2026-12-11. That makes them a verification against upstream at the pinned commit. `pyproject.toml` (`8a6e994a4be755f9076b78c91a3fb8a0a63d0828d26688bf290ea207d2bc3855`) and `LICENSE` (`c71d239df91726fc519c6eb72d318ec65820627232b2f796219e87dcf35d0ab4`) were not compared with upstream, so these hashes are current identity only.
- Raw evidence: `cohort_design_v2/01_model_characterization/evidence/raw/vibesegmentator/`. Current-identity SHA-256 for each file is at the end. Raw files were not executed. PDFs were converted to text with `pdftotext` in a scratch folder, and only that derived text was read.
- Tags used: [DOCUMENTED-TRAINING] [HARD-REQUIREMENT] [AUTHOR-RECOMMENDATION] [EMPIRICAL-GENERALIZATION] [INFERENCE] [UNKNOWN]
- Source abbreviations:
  - **J** = Graf R et al. "VIBESegmentator: full body MRI segmentation for the NAKO and UK Biobank", *Eur Radiol* 36:2548–2562 (2026), doi:10.1007/s00330-025-12035-9. Received 2025-07-01, accepted 2025-09-08, published online 2025-10-09, CC BY 4.0. Read as the Springer HTML, the PDF (`eurrad_s00330-025-12035-9.pdf`) and the table pages `/tables/1..4`.
  - **ESM** = journal electronic supplementary material, `330_2025_12035_MOESM1_ESM.pdf` (1 page).
  - **P1–P4** = arXiv:2406.00125 v1 (2024-05-31), v2 (2024-10-14), v3 (2024-10-18), v4 (2025-09-08). P1–P3 are titled "TotalVibeSegmentator…". P4 is essentially the journal text.
  - **README@d72826e**, **TPTBox v1.1.0** `TPTBox/segmentation/...` (line numbers refer to the downloaded files in `raw/vibesegmentator/tptbox_v110/`), **REL** = GitHub Releases API for robert-graf/VIBESegmentator (`vibeseg_releases.json`).

---

## 1. Versions, model IDs, weights, licence

| # | Fact | Tag | Source / quote |
|---|---|---|---|
| 1.1 | `run_VIBESegmentator.py` defaults to **dataset_id 100**. | HARD-REQUIREMENT (default) | run_VIBESegmentator.py@d72826e L51–56: `"--dataset-id", "--dataset_id", type=int, default=100`. TPTBox v1.1.0 `VibeSeg/vibeseg.py` L99 `dataset_id: int = 100`. |
| 1.2 | README model table at the pinned commit: 100 = "VIBESegmentator, current, MRI/CT, axial 1.41 mm, S=3mm, [Paper]". 99 = "current (sagittal resolution), MRI/CT, sagittal 1.41 mm, R=3mm". 12 = VIBESeg-CT-iso-0.8mm (CT). 278 = 11-region body split (NAKO VIBE-only, iso 4 mm). 282 = torso water-fat-swap detection (multi-echo VIBE). 538 = feet bone CT. 540 = pancreas (VIBE, iso 1.0 mm, "crop to Torso"). Deprecated: 98 ("spinal channel bugged in CT", MRI), 80 ("preprint (deprecated)", MRI), 85–87 ("early preprint (deprecated)", MRI), 520, 511, 512. | DOCUMENTED (README) | README@d72826e L9–34. |
| 1.3 | **The paper (J/P4) never states which dataset ID produced its results.** No ID appears in J, ESM or P1–P4. | UNKNOWN | Searched J HTML/PDF and P1–P4 text for "dataset", "model 9x/100", "version". Only "Earlier versions of our model have already been integrated into studies using the UK Biobank" (J Introduction). |
| 1.4 | README version history: on 2025-05-09 (commit `d762bcd67d`), README listed **ID 99 as "publication version (current)", MRI/CT, axial 1.41 mm, S=3mm, linked to the preprint**. 98 was "preprint (deprecated-spinal channel bugged in CT), MRI/CT". On 2025-06-13 (commit `e7bd6d75bc`, "add version 100"), README added **100 as "current", axial** and relabelled **99 as "current (sagittal resolution)", sagittal 1.41 mm, R=3mm**. 98 was relabelled "MRI". On 2025-10-11 (`0d56ee461e`, release tag v1.1.0 "Publication"), 100/99 still linked to the preprint. At d72826e they link to the journal DOI. | DOCUMENTED (repo history) | `raw/vibesegmentator/vibeseg_README_at_d762bcd67d.md`, `..._at_e7bd6d75bc.md`, `vibeseg_v110_README.md`, README@d72826e. |
| 1.5 | Timing: weight archives `100.zip`, `100_1.zip`, `100_2.zip` were created 2025-06-13 11:19–11:21Z. The journal manuscript was received 2025-07-01 and P4 posted 2025-09-08. `099*.zip` were created 2025-05-09 and have not been modified since. Inference: model 100 is the most plausible match for the journal results (MRI+CT training, current at submission), but the paper does not confirm this. P1 (2024-05-31) is contemporaneous with 085.zip (2024-05-31). P2/P3 (Oct 2024) postdate 080.zip (2024-07-10, README "preprint"). | INFERENCE | REL asset `created_at` values. J "Received 01 July 2025". |
| 1.6 | Weights source: TPTBox v1.1.0 downloads `https://github.com/robert-graf/VibeSegmentator/releases/download/v1.0.0/{idx:03}{addendum}.zip`. The first zip carries `other_downloads.json`, which lists additional fold zips (`_1`, `_2`). Extraction goes to `<TPTBox pkg>/segmentation/nnUNet/nnUNet_results/Dataset{idx:03}` unless env `VIBESEG_WEIGHTS_PATH` or `model_path` is set. | HARD-REQUIREMENT (code) | `VibeSeg/auto_download.py` L28–29 (URL, env var), L32–60, L83–132. Packing logic: `_pack_zip.py`@d72826e (first zip = top-level JSONs + `other_downloads.json` + fold_0 `checkpoint_final.pth`; later zips = one fold each). |
| 1.7 | **The release tag "v1.0.0" does not version the weights.** The tag was published 2024-05-31, but assets were added up to 2026-11-05 (`508.zip`). There is no weight version, checksum or hash check in the download code: weights download only `if not weights_dir.exists()`. `read_config()` returns `dataset_release` but nothing compares it. | HARD-REQUIREMENT (code behaviour) / INFERENCE (mutability) | auto_download.py L63–80, L135–151. REL JSON. |
| 1.8 | GitHub-computed asset digests for model 100 (from the REL API, 2026-12-11; not verified by download): `100.zip` 767,635,241 B sha256:`97483c90952bd988c58e8a040a59e685183a259d903c42e25f1b78224082f4fe`. `100_1.zip` 767,634,617 B sha256:`529e033aeb9fb1fa8b6eca9399686cbb73820dfb5a6390bf62d313be1c58c219`. `100_2.zip` 767,276,323 B sha256:`f1a72029371d99823ed2dfafaa1c97a7b1ca6e20a7e78aece100025af8143102`. The 099*.zip, 098*.zip, 080, 085–087 and 278 assets have `digest: null` (uploaded before GitHub computed digests). | DOCUMENTED (API metadata) | `vibeseg_releases.json`. |
| 1.9 | Folds: three archives for model 100, so three folds are inferred. J: "We use 3 folds out of the standard 5-fold cross-validation of the nnUNet framework." Inference uses all folds present unless `--max-folds` is set. | INFERENCE (3 folds in the zips) / DOCUMENTED (J) | J Methods. `inference_nnunet.py` L238–240, L271. |
| 1.10 | Architecture: "For the later stages of model training, we switched to a larger UNet (Residual Encoder UNet-L)". The code first looks for `*__nnUNet*ResEnc*` folders, then `*__nnUNetPlans*`. The exact plans/trainer for model 100 cannot be confirmed without the weights' `plans.json`. | DOCUMENTED (J) / UNKNOWN (model-100 config) | J "Ground truth generation". `inference_nnunet.py` L227–234. |
| 1.11 | `plans.json` / `dataset.json` / `inference_config.json` for model 100 are **only inside `100.zip`** and are not published separately. The repo tree at d72826e has no JSON configs. **Not read** (a weight download would be needed). | UNKNOWN | `vibeseg_d72826e_tree.json`. |
| 1.12 | Licence: Apache-2.0 for code (LICENSE at d72826e; GitHub API `spdx_id: Apache-2.0`). J: "The pretrained models are available on GitHub … under the Apache-2.0 license." pyproject at d72826e: `license = "Apache-2.0 license"`, package name still `TotalVibeSegmentator`, version `1.3.0`. TPTBox is Apache-2.0 (GitHub API). | DOCUMENTED | J Acknowledgements. pyproject.toml L5–12. |
| 1.13 | Naming: P1–P3 and the original repo used "TotalVibeSegmentator" (`robert-graf/TotalVibeSegmentator`). Renamed in README commit `732465d23f` "new name" (2025-07-28). The download URL in TPTBox uses `robert-graf/VibeSegmentator` and relies on GitHub's case-insensitive or renamed-repo redirect. | DOCUMENTED / INFERENCE (redirect) | P3 "Data Availability". auto_download.py L28. |
| 1.14 | HEAD differences: VIBESegmentator HEAD = pinned d72826e (no difference). TPTBox `main` HEAD (`e6555819…`, 2026-12-07) is 92 commits ahead of v1.1.0. In `segmentation/` it changes `VibeSeg/inference_nnunet.py` (+24/−4), `nnUnet_utils/inference_api.py` (+19/−8), `predictor.py`, `export_prediction.py`, `rib/_rib_assign.py` and `spineps.py`. The substantive change is that `logits=True` now returns softmax probabilities. **In v1.1.0, `run_inference(logits=True)` raises `NotImplementedError`**, so `--logits` in run_VIBESegmentator.py fails at the pinned version. The diffs in `predictor.py` and `export_prediction.py` were not reviewed line by line. | DOCUMENTED (diff) | `tptbox_compare_v110_main.json`. TPTBox v1.1.0 `inference_api.py` L317–318. |
| 1.15 | Release v1.2.0 "Before Refactor" (published 2026-06-02): "We will remove the nnUnet inference script from the repo and use the maintained script from TPTBox." The in-repo inference (v1.1.0 repo tag `0d56ee4`) was replaced by TPTBox in commit `8b3465db96` (2026-06-02). | DOCUMENTED | REL body. README commit list. |

## 2. Intended application, anatomy, label set, "works on CT"

| # | Fact | Tag | Source / quote |
|---|---|---|---|
| 2.1 | Intended use: large epidemiological whole-body MRI cohorts (NAKO, UKBB), "full torso" segmentation with full voxel coverage up to compartment boundaries. J Objectives: "To present a publicly available deep learning-based torso segmentation model that provides comprehensive voxel-wise coverage, including delineations that extend to the boundaries of anatomical compartments." | AUTHOR-RECOMMENDATION | J Abstract. Title "…for the NAKO and UK Biobank". |
| 2.2 | Design choice: masks deliberately touch boundaries and include vessel walls, organ capsules and so on, unlike TS-MRI and MRSegmentator, which "do not segment every voxel… and often lack the ability to extend to the border of structures". This affects Dice against references that use different definitions. | DOCUMENTED (definition) | J Introduction. J Results (aorta includes ascending aorta and wall; prostate keeps the CT capsule definition). |
| 2.3 | Label count: "71 structures in torso MR and 72 in CT images: 20 organs, 10 muscles, 19 vessels, 16 bones, ribs in CT, intervertebral discs, spinal cord, spinal canal and body composition (subcutaneous fat, unclassified muscles and visceral fat)." | DOCUMENTED | J Abstract. |
| 2.4 | Model-100 label map (IDs 1–72) per README: 1 spleen, 2/3 kidney R/L, 4 gallbladder, 5 liver, 6 stomach, 7 pancreas, 8/9 adrenal R/L, 10–14 five lung lobes, 15 esophagus, 16 trachea, 17 thyroid, 18 intestine (colon + small bowel merged), 19 duodenum, **20 unused**, 21 urinary bladder, 22 prostate, 23 sacrum, 24 heart, 25 aorta, 26 pulmonary vein, 27 brachiocephalic trunk, 28/29 subclavian artery R/L, 30/31 common carotid R/L, 32/33 brachiocephalic vein L/R, 34 left atrial appendage, 35 SVC, 36 IVC, 37 portal + splenic vein, 38/39 iliac artery L/R, 40/41 iliac vein L/R, 42/43 humerus, 44/45 scapula, 46/47 clavicle, 48/49 femur, 50/51 hip, 52 spinal cord, 53–58 gluteus max/med/min L/R, 59/60 autochthon, 61/62 iliopsoas, 63 sternum, 64 costal cartilages, 65 subcutaneous fat, 66 muscle (other), 67 inner (visceral) fat, 68 IVD, 69 vertebra body, 70 vertebra posterior elements, 71 spinal channel, 72 bone_other. | DOCUMENTED | README@d72826e L128–204. TPTBox `vibeseg.py` L12–85 (same list, but label 20 = `"unused/rib (ct only)"`). |
| 2.5 | Not segmented in MRI: ribs ("Due to challenges in annotation, we did not segment ribs in MRI"), colon vs small bowel (merged into "intestine"), skull/brain (outside the FOV), cysts ("out of scope"). Patella, fibula, tibia, ulna and radius fall into "bone (other)". Vertebrae have no instance labels (body vs posterior elements only, "as instance segmentations often cause off-by-one errors"). | DOCUMENTED | J Methods. |
| 2.6 | Coverage: neck to knee, torso-centred. "Arms, legs, and head are only partially visible in all MR datasets, leading to undefined segmentation behavior in these regions." | DOCUMENTED / AUTHOR-RECOMMENDATION | J Methods ("covering a field of view (FOV) from neck to knee"). J Discussion. |
| 2.7 | CT: README title "Full Body MRI* Segmentation… *works also on CT!". Model table lists 100/99 as "MRI/CT". J: CT added "in the final development phase". It was trained on 538 CT series. Evaluated on AMOS CT (mean Dice 0.74 ± 0.16 vs TotalSegmentator CT 0.81 ± 0.13). | DOCUMENTED-TRAINING + EMPIRICAL-GENERALIZATION | README@d72826e L1–2, L11. J Methods, Results, Table 4. |
| 2.8 | Label set aligned with CT TotalSegmentator ("Our label set is consistent with that of the CT-based TotalSegmentator, but we refined the anatomical definitions to better suit MRI data"). | DOCUMENTED | J Methods. |

## 3. Training data

### 3.1 Final model (journal / P4)

| # | Fact | Tag | Source / quote |
|---|---|---|---|
| 3.1.1 | Sources: "a random retrospective subset of German National Cohort (NAKO), UK Biobank, internal MR and computed tomography (CT) data". | DOCUMENTED-TRAINING | J Abstract. |
| 3.1.2 | Counts: "Training: 2897 series from 626 subjects, 290 female; mean age 53 ± 16; 3-fold-cross validation (20% hold-out)". Final training: "2359 MRI and 538 CT series for a total of 608,809 resampled 3 mm 2D slices". **Units:** series (each Dixon contrast counts as a separate series), subjects, and 2D slices at 3 mm spacing used as a size measure. The model is a 3D nnU-Net (INFERENCE from "ResEnc-L"; the `_pack_zip.py` example path uses `3d_fullres`, but that example is for Dataset540). **No breakdown by dataset (NAKO / UKBB / internal MR / internal CT), by sequence, by sex per source or by age range.** | DOCUMENTED-TRAINING (totals) / UNKNOWN (breakdown) | J Abstract, Methods, Results. |
| 3.1.3 | Internal MRI and CT: "an internal dataset consisting of torso MRI, including contrast-enhanced images not present in NAKO, as well as full-body CT scans". Ethics "593/21 S-NP" (TUM University clinic ethics committee). "Internal data were from existing collection, but without exiting [sic] Segmentations." Methodology: "Retrospective… Performed at one institution". Institution, scanners, field strengths, sequences, contrast phases, population and counts for the internal data are **not reported**. | DOCUMENTED-TRAINING / UNKNOWN (details) | J Methods. J PDF "Compliance with ethical standards", "Study subjects or cohorts overlap", "Methodology". |
| 3.1.4 | NAKO sites: "acquired at Augsburg and Neubrandenburg" (P1, P2, P3). **This sentence was removed in J/P4.** J does not name the NAKO sites. | DOCUMENTED-TRAINING (preprint only) | P3 L150–151. |
| 3.1.5 | Selection: random subset. "Data selection was random and only images with motion artifacts were removed" (P3). Training was later enriched with disagreement or failure cases: "We compared 2000 of our automated segmentations of inner organs to Kreit [sic; Kart] et al … (45 subjects with up to 13 different sequences each). This approach identified cases with pathologies in the liver, kidney and spleen." | DOCUMENTED-TRAINING | P3 L160–161. J Methods. |
| 3.1.6 | Population: NAKO and UKBB "predominantly consist of a Caucasian population… fewer anomalies". Health status: population cohorts. Internal clinical data are unspecified. Per-source age, sex or BMI are not reported. Internal test set "selected to cover a wide range of body weights per sex and dataset". | DOCUMENTED (qualitative) / UNKNOWN (quantitative) | J Discussion, Methods. |
| 3.1.7 | Splits: "3-fold-cross validation (20% hold-out)" (Abstract) and "We use 3 folds out of the standard 5-fold cross-validation" (Methods). Internal test set: 36 series = 12 subjects × 3 aligned gradient-echo images, 6 male, mean age 60 ± 11, half NAKO / half UKBB. "Subjects used for training and validation were never used during evaluation." | DOCUMENTED-TRAINING | J Abstract, Methods, Fig. 2 legend. |
| 3.1.8 | Annotation: iterative, semi-automatic. Initial proposals came from (a) CT TotalSegmentator (public v2) run on "manipulated water images" (muscle signal reduced by 20 %, and background and lung masks subtracted with value 600; P3 suppl.), (b) SPINEPS on aligned sagittal T2w TSE for the spine, resampled to VIBE, and (c) the Jung et al. body-composition model for subcutaneous fat, muscle (other) and visceral fat. Bone, colon, portal/splenic vein, thyroid, spinal cord and costal cartilage "were manually segmented". Correction: four radiologists in ITK-SNAP 3.8.0. Three radiologists (P.P., E.O.R., C.R.; 2–3 years of experience) corrected labels under a senior radiologist (J.S.K., 22 years). The process started from 4 NAKO subjects, then 10, then 79 (P1). "Repeat until diminishing returns." Interfaces were harmonized and holes filled. Later stages: "improved the bone segmentations with rib [34], spine [30], and lower extremity segmentation [35], as well as by threshold-based inclusion of other bones and template registration to add IVDs". Ref 34 = Möller et al. 2025 stump-rib CT (arXiv:2505.05004). Ref 30 = VerSe (Sekuboyina et al. 2021). Ref 35 = Fischer 2023 lower-body cadaver CT bone database. **J does not say whether these supplied images, labels or only models/definitions for training.** | DOCUMENTED-TRAINING / UNKNOWN (role of refs 30/34/35) | J "Ground truth generation". P3 Supplement "Segmentation Process – Initial Torso Segmentation". P1 L191–193. |
| 3.1.9 | Labels transferred from TotalSegmentator CT: organs, vessels and specific muscles ("TotalSegmentator (public version 2) is used to generate organs, vessels, and specific muscle segmentations on manipulated water images"). Not reproduced: ribs (MRI), brain, skull, kidney cysts (P1/P3: "we only miss 4 class types… ribs, brain, skull, and kidney cysts"). Expert review covered the corrected training labels. The extent of review per series (all 2897 vs sampled) is **not reported**. | DOCUMENTED-TRAINING / UNKNOWN | P3 Supplement, P3 L180–181. |
| 3.1.10 | Other-contrast labels: "We used resampled ground truth segmentation to train on other sequence types". Labels from the aligned VIBE were resampled onto other NAKO sequences of the same subject. P3: "For the final training we looked at all other sequences and removed images with delineation errors or repaired small issues." | DOCUMENTED-TRAINING | J Fig. 4 legend. P3 Supplement. |
| 3.1.11 | Training details: single input image ("trained with random initialization on a single input image, where we had three aligned gradient echo images 'water', 'in-phase', or 'out-of-phase'"). Random flipping off ("to prevent issues predicting left and right labels"). Elastic deformation "to increase the dataset size by a factor of 2 to 500". | DOCUMENTED-TRAINING | J "Ground truth generation". |
| 3.1.12 | Training of earlier (P1) model: a second input channel with an "eleven quadrants" ROI segmentation from model 278 (4 mm isotropic). In-plane patch 224 px (315 mm), 64 px (192 mm) through-plane. Whether model 100 still uses an ROI channel or these patch sizes is **not reported**. In TPTBox v1.1.0, `run_vibeseg` passes only the image, and `inference_nnunet.py` L331–336 asserts `len(channel_names) == len(input_nii)`. If the default CLI works with one image, model 100 is single-channel (INFERENCE). | DOCUMENTED (P1) / INFERENCE (model 100) | P1 L195–202, L364–366. v1.0.0 README "you need the ROI model (278)". |

### 3.2 Earlier preprint training sets (for version mapping)
- P1 (2024-05-31): "subsets of NAKO (85 subjects) and UK Biobank (16 subjects)". Holdout 12 subjects. [DOCUMENTED-TRAINING, P1 abstract L50–51]
- P2/P3 (2024-10): "Training: 1704 series from 158 subjects, 72 female; mean age 55±12". "13 different contrast types… across 1703 series" (Key Points). P3 states 1703 and 1704 in different places. NAKO + UKBB only, no CT, no internal data. [P2 L103, P3 L70–71, L94, L202]

### 3.3 Acquisition properties of training cohorts (from VIBESeg sources unless marked)
- NAKO VIBE: "acquired in four stacks in axial orientation, with an in-plane resolution of 1.4 mm and a through-plane resolution of 3 mm". Stitched with the TPTBox stitching tool. [DOCUMENTED-TRAINING, P1 L118–126, P3 L155–160; removed from J]
- UKBB VIBE/Dixon: "lower in-plane resolution of 2.2 mm and 3 mm slice thickness". Stitched with the Glocker et al. tool and "upscaled to match" NAKO resolution. [DOCUMENTED-TRAINING, P1/P3]
- Scanner vendor, model and field strength: **not reported in J/P1–P4.** Cohort design papers (training-dataset publications, read at abstract or summary level only):
  - NAKO: "five dedicated imaging sites… identical 3.0-T imager technology and use uniform MR protocols", about 30,000 participants, 12 native series (Bamberg et al. 2015, Radiology 277:206, abstract via MDC repository edoc.mdc-berlin.de/14809). The full text was not accessible, so the scanner model and per-sequence parameters were not verified here. [DOCUMENTED (cohort publication, abstract)]
  - UKBB: "The abdominal MRI protocol follows the cardiac examination on the 1.5 T scanner". Cardiac uses "a Siemens 1.5 Tesla MAGNETOM Aera". First Dixon stage 2.232 × 2.232 × 3 mm, six stations. UK imaging centres Stockport, Newcastle, Reading, Bristol. Recruited at age 40–69 (Littlejohns et al. 2020, Nat Commun, PMC7250878). [DOCUMENTED (cohort publication)]
  - Which UKBB centres or NAKO sites contributed to VIBESeg training is not reported, apart from the P1–P3 NAKO site names.
- Institutions/countries: NAKO (Germany), UKBB (UK), internal (TUM, Munich, Germany; inferred from the ethics committee "593/21 S-NP" and the "tum university clinic ethics committee" in the J PDF). Freiburg (Germany) for external labels. [DOCUMENTED]

## 4. MRI sequences/contrasts, orientation, resolution, coverage

| # | Fact | Tag | Source |
|---|---|---|---|
| 4.1 | Primary: "stitched gradient echo sequences for water-fat separation from the UKBB and NAKO cohorts, covering a field of view (FOV) from neck to knee". VIBE "employs a two-point Dixon sequence" (P1/P3). Contrasts used for training: water, in-phase and out-of-phase. "Each VIBE consists of four images: in-phase, out-of-phase, water, and fat" (P3 suppl.), but **fat images are not listed as training inputs**. | DOCUMENTED-TRAINING | J Methods. P3 L114–115, Supplement. |
| 4.2 | Additional NAKO contrasts: "T2-weighted HASTE sequences (torso), proton density images (hip region), six-point Dixon T1-weighted gradient echo scans (abdomen), and sagittal T2-weighted turbo spin echo sequences (spine)". P1/P3 describe the six-point Dixon (MEVIBE) as "(lower torso)". MEVIBE echo images such as "eco0 opp1" are shown (P1/P3 Fig. 6). | DOCUMENTED-TRAINING | J Methods. P1 L223–227. |
| 4.3 | Internal MRI: "torso MRI, including contrast-enhanced images not present in NAKO". Sequence types and orientation are not reported. | DOCUMENTED-TRAINING / UNKNOWN | J Methods. |
| 4.4 | Number of distinct contrasts: "13 different contrast types" (P2/P3), "up to 13 different sequences each" (J). **The 13 contrasts are not listed.** The distribution of series per contrast is **not reported** (no table in J, ESM or P1–P4). | UNKNOWN (distribution) | P3 L70, J Methods. |
| 4.5 | **Acquisition orientation vs computational reorientation:** NAKO VIBE acquired axial in 4 stacks (P1/P3). Spine T2w TSE acquired sagittal. Acquisition orientation of HASTE, PD, MEVIBE, UKBB Dixon and internal MRI is **not reported** in VIBESeg sources. Separately, **all training images were computationally resampled**: "All images were resampled to an axial in-plane resolution of 1.4 mm and a through-plane resolution of 3 mm" (J). Other NAKO sequences were resampled "to the spacing of the VIBE images" (P1/P3). So non-axial acquisitions (e.g. sagittal TSE) were represented on an axial 1.4 × 1.4 × 3 mm grid in training. | DOCUMENTED-TRAINING (acquisition: VIBE axial, TSE sagittal; resampling) / UNKNOWN (other acquisition planes) | J Methods. P1 L223–226. |
| 4.6 | 2D vs 3D acquisition: not stated explicitly for any sequence. VIBE is a volumetric (3D) gradient-echo technique by name ("Volume interpolated breath-hold examination"), and HASTE is a single-shot (typically 2D) technique. Both are **INFERENCE** from sequence names, not documented in VIBESeg sources. | INFERENCE | J Abbreviations. |
| 4.7 | Coverage: NAKO and UKBB whole-body Dixon were stitched from stations/stacks into neck-to-knee volumes. The other NAKO sequences have a "limited field of view (FOV)" (P3) (torso, hip, abdomen, spine). Internal CT is "full-body". | DOCUMENTED-TRAINING | J Methods. P3 L161–163. |
| 4.8 | Author statements on sequence behaviour (qualitative, NAKO): "T2w Haste … worked best, even with the breathing and heart movement of the images. MEVIBE (multi-echo vibe) has out-of-phase images with clear organ boundaries. The proton density and T2w TSE (turbo spin echo) have signal drops in the NAKO, producing errors where the signal drop is too strong." | EMPIRICAL-GENERALIZATION (qualitative, figure only; no metrics) | J Fig. 4 legend. |

## 5. Input requirements and inference preprocessing (pinned code)

Call path: `run_VIBESegmentator.py` → `TPTBox.segmentation.run_vibeseg` (`VibeSeg/vibeseg.py` L93–141) → `run_inference_on_file` (`VibeSeg/inference_nnunet.py` L98–476) → `load_inf_model` / `run_inference` (`nnUnet_utils/inference_api.py`). Note that `run_VibeSeg` (inference_nnunet.py L482–591), with its RAS default orientation and identity-affine warning, is **not** on the CLI path.

| # | Fact | Tag | Source (file:line) |
|---|---|---|---|
| 5.1 | Input format: CLI help says "Input NIfTI image (.nii.gz)". `to_nii` also accepts NRRD/MHA/NII/BIDS_FILE. **No DICOM reader in this path**, so IDC DICOM must be converted beforehand. | HARD-REQUIREMENT | run_VIBESegmentator.py L17–22. TPTBox `core/nii_wrapper.py` L3286–3313. |
| 5.2 | Single image per call. `run_vibeseg` wraps a single input as `[to_nii(i)]`, and a list is treated as multiple channels. There is an assertion that the number of images equals the model's `channel_names` count. **Multiple Dixon images are not required.** The paper's model takes one of water / in-phase / out-of-phase. The old multi-contrast fusion script (`run_VIBEVibeSegmentator_multi.py`, models 99/86/85; it ran each contrast separately and merged by label priority and connected components) is **not present** at d72826e. | HARD-REQUIREMENT (one image per channel; channel count from model 100's dataset.json is UNKNOWN, presumed 1) | vibeseg.py L129–131. inference_nnunet.py L331–336. v1.1.0 repo `run_VIBEVibeSegmentator_multi.py` L18, L85–157. |
| 5.3 | Minimum shape: if any dimension has ≤ 1 voxel, inference aborts ("has only 1 slice in a dimension") and returns `None`. Single-slice 2D images are therefore rejected. | HARD-REQUIREMENT | inference_nnunet.py L208–211. |
| 5.4 | Reorientation: to `ds_info["orientation"]` (or `inference_config.json:model_expected_orientation`) if present, otherwise **no reorientation**. The model-100 value is in the weights' JSON and is **UNKNOWN**. README: "axial 1.41 mm, S=3mm" (and for model 99: sagittal, R=3 mm). This is a computational reorientation and says nothing about acquisition plane. | HARD-REQUIREMENT (code) / UNKNOWN (value) | inference_nnunet.py L250–259, L305–306, L338–340. |
| 5.5 | Resampling target: `zoom = ds_info["spacing"][::-1]`, overridden by `resolution_range` if present, else derived from `plans.json` 3d_fullres spacing with `transpose_backward`. The value for model 100 is UNKNOWN from code. README and J give 1.41 (1.4) mm in-plane and 3 mm S-I. The code comment on identity affines says "For NAKO VIBE it should be 1.40625 mm for R/L and A/P and 3 mm S/I". Inference: target ≈ 1.40625 × 1.40625 × 3 mm, axial. Image interpolation: `rescale_` with default `order=None` gives **cubic spline (order 3)** for non-seg images. `mode="nearest"` here is the scipy **boundary mode**, not nearest-neighbour interpolation. Output dtype is float16. | HARD-REQUIREMENT (code) / INFERENCE (exact spacing) | inference_nnunet.py L311–330, L345–350. nii_wrapper.py L1134–1196 (L1173–1174 `order = 0 if self.seg else 3`). README L11. inference_nnunet.py L574 (message text). |
| 5.6 | Intensity handling before nnU-Net: if image max > 10000, divide so that max = 1000 ("squash_so_it_fits_in_float16"), then cast to float16. nnU-Net's own per-channel normalization scheme from `plans.json` (`normalization_schemes`) follows. The **model-100 scheme is UNKNOWN** (it could be ZScore or CT-style; not inferable without plans). | HARD-REQUIREMENT (code) / UNKNOWN (scheme) | inference_nnunet.py L82–95, L341–343. default_preprocessor.py L95–98, L162–184. |
| 5.7 | Cropping/padding: optional `--crop` (off by default) crops to foreground with `compute_crop(minimum=20)`. Default `padd=5` voxels on all sides with reflect padding after resampling, removed after inference. nnU-Net preprocessing also does `crop_to_nonzero`. | HARD-REQUIREMENT (defaults) | run_VIBESegmentator.py L59–64, L79–83. inference_nnunet.py L352–357, L422–423. default_preprocessor.py L77–84. |
| 5.8 | Sliding window: step size 0.5, Gaussian weighting, **no mirroring TTA** (`inference_augmentation=False` default, not overridden). `checkpoint_final.pth`, falling back to `checkpoint_best.pth`. On CUDA: cuDNN benchmark and TF32 enabled. | HARD-REQUIREMENT (defaults) | inference_api.py L86–213 (L93, L183, L196–211, L164–173). run_VIBESegmentator.py L104–109. |
| 5.9 | Resampling back: unless `--keep-size`, the segmentation is resampled to the original input grid with `resample_from_to_(og_nii, mode=mode)`. The output NII is `seg=True`, so **order 0 (nearest-neighbour)**. Output is saved as smallest uint. `--fill-holes` is off by default. No connected-component postprocessing in the pinned path. | HARD-REQUIREMENT | inference_nnunet.py L427–430, L469–470. inference_api.py L347–348. nii_wrapper.py L1265–1266. |
| 5.10 | Optional label remap from `inference_config.json` (`labels`) or `mapping`. Whether model 100 ships such a mapping is UNKNOWN. | UNKNOWN | inference_nnunet.py L258–259, L431–468. |
| 5.11 | Hardware: README "Nvidia-GPU with 8 GB of RAM or more", "A mps device", "A strong CPU; This is usually very slow." Earlier README v1.1.0 said 4 GB. Model-100 defaults: `memory_base 5500` MB, `memory_factor 25`. GPU memory cap `--memory-max` default 990000 MB (effectively the GPU size). CPU RAM: if the estimated peak exceeds 50 % of system RAM, inference is chunked along the largest axis. Waits until 10 % of the GPU is free. Install time "less than 30 minutes". Python ≥ 3.10 recommended. | AUTHOR-RECOMMENDATION / HARD-REQUIREMENT (code defaults) | README@d72826e L40–46, L73. vibeseg.py L87–90. inference_nnunet.py L392–420. run_VIBESegmentator.py L125–137. |
| 5.12 | Non-axial or 2D acquisitions: no dedicated handling. Any 3D-defined NIfTI is reoriented and resampled to the model grid (inferred axial 1.4 × 1.4 × 3 mm), so thick-slice 2D stacks (e.g. 6–8 mm) are interpolated (cubic) to 3 mm, and sagittal or coronal stacks are resliced. A volume with one slice in any dimension is rejected. The authors offer model 99 ("sagittal 1.41 mm, R=3mm") as an alternative, with no documented guidance on when to use it. 4D inputs (multi-echo stacked) are not handled explicitly (UNKNOWN behaviour). | HARD-REQUIREMENT (code) / INFERENCE (consequences) / UNKNOWN (4D) | inference_nnunet.py L208–211, L338–350. README L12. |
| 5.13 | Identity-affine warning (only on the non-CLI `run_VibeSeg` path): "Your affine matrix is the identity. Make sure that the spacing and orientation is correct. For NAKO VIBE it should be 1.40625 mm for R/L and A/P and 3 mm S/I. For UKBB R/L and A/P should be around 2.2 mm". | AUTHOR-RECOMMENDATION | inference_nnunet.py L572–575. |

## 6. Documented limitations and author-recommended usage

- Population and pathology: "predominantly … Caucasian population… fewer anomalies, potentially limiting the diversity of pathological cases" (J Discussion). Cysts and pathologies are out of scope. [AUTHOR-RECOMMENDATION / DOCUMENTED]
- FOV: "the arms, legs, and head are only partially visible in all MR datasets, leading to undefined segmentation behavior in these regions". ESM: "Similar issues occur with the head, feet, hands, and forearms, as these are outside the field of view of our training data." [DOCUMENTED]
- Known failure cases (ESM): "subjects with additional or displaced organs, such as with kidneys, or unseen pathologies". Errors for "horseshoe kidneys, liver and kidney cysts, and abnormally large kidneys and spleens". It was robust to water/fat swaps ("only minor inaccuracies at the inversion lines"). P3: "One subject had a splenectomy and gastric reduction, which our model failed to recognize" (AMOS). [EMPIRICAL / DOCUMENTED]
- Digestive organs are harder in gradient-echo images. In UKBB, "very small structures … such as the adrenal gland, are difficult to segment due to being nearly lost in image noise" (J). P1/P3 named the thyroid instead of the adrenal gland. [DOCUMENTED]
- PD and T2w TSE "have signal drops in the NAKO, producing errors where the signal drop is too strong" (J Fig. 4). [EMPIRICAL (qualitative)]
- P1/P3 additionally: "our sacrum includes non-bone tissue", and the thyroid delineation differs from CT in 3D. P1: "Our model sometimes predicts a prostate in female subjects" (earlier model). These statements are not repeated in J. [DOCUMENTED (preprint)]
- README: model 540 "crop to Torso" and 538 "crop to feet required". There are no usage constraints for model 100 beyond hardware. Deprecated models "are still available, we just no longer recommend them". [AUTHOR-RECOMMENDATION]
- Intended use is research/epidemiology. No regulatory or clinical-use claims were found. The Key Points' "Clinical relevance" claims "clinical and research applications". [DOCUMENTED]

## 7. External validation and generalization

| Test set | n / unit | Modality / sequences | Result (VIBESeg) | Comparators | Tag / source |
|---|---|---|---|---|---|
| Kart et al. abdominal model outputs (automatic reference, not ground truth) on NAKO | 1000 (subjects/images; J "n = 1000") | NAKO VIBE | Liver 0.94, kidney L/R 0.93/0.94, spleen 0.93, pancreas 0.73 Dice | — | Model agreement, not accuracy. J Results, Fig. 5A. |
| Freiburg independent expert labels on NAKO gradient echo | Organs 50 subjects, body composition 40 subjects; ×3 aligned images ("effectively tripling") | NAKO VIBE (water/in/opp) | Liver 0.93, pancreas 0.81, prostate 0.79 (1-px erosion), aorta 0.89 (1-px erosion), SAT 0.94, muscle 0.91, visceral fat 0.78 | TS-MRI liver 0.93 / pancreas 0.77 / prostate 0.80 / aorta 0.88. MRSeg 0.94 / 0.74 / N/A / 0.87. MRISegmenter 0.88 / 0.43 / N/A / 0.68. MedSAM2 0.80 / 0.73 / 0.48 / 0.68 | EMPIRICAL (in-distribution, independent annotators; label-definition differences acknowledged). J Table 1, Results. |
| Internal manually corrected test set | 12 subjects, 36 series (NAKO + UKBB, 3 contrasts) | VIBE/Dixon | Mean Dice 0.90 ± 0.06 over 71 labels. Shared structures: 0.91 ± 0.05 vs TS-MRI v2.5.0 0.68 ± 0.15 (44 shared). 0.92 ± 0.05 vs MRSegmentator 0.73 ± 0.13 (36 shared). MRISegmenter 0.39 ± 0.31 (32 shared). MedSAM2 0.42 ± 0.24 | as stated | In-distribution, same annotation protocol: "Due to the close alignment … higher performance values are expected." J Table 2. |
| **AMOS MRI** | n = 60 ("training and test set combined") | Mixed abdominal MRI incl. contrast-enhanced and coronal | Mean 0.81 ± 0.14 (Abstract) / 0.81 ± 0.15 (Results). Spleen 0.96, kidney R/L 0.95/0.95, gallbladder 0.86, esophagus 0.64, liver 0.96, stomach 0.90, aorta 0.84, IVC 0.83, pancreas 0.84, adrenal R/L 0.57/0.58, duodenum 0.71 | MRSegmentator 0.78 ± 0.16, MRISegmenter 0.81 ± 0.14, TS-MRI v2.5.0 0.76 ± 0.15, MedSAM2 0.59 ± 0.28 | EMPIRICAL-GENERALIZATION (sequence/site shift). J Table 3 (verified on the Springer HTML table page; the PDF text layer misaligns rows). |
| AMOS CT | n not reported ("training and test set combined") | CT | Mean 0.74 ± 0.16 (15 labels; e.g. liver 0.93, spleen 0.90, adrenal R/L 0.49/0.54, prostate 0.45) | TotalSegmentator CT v2.5.0 0.81 ± 0.13, MedSAM2 | EMPIRICAL. J Table 4. Footnote: "Our model kept the delineation definition from MR". |
| Qualitative: NAKO HASTE, PD, MEVIBE, T2w TSE, internal CT | Figure only | — | No metrics | — | J Fig. 4. |

- **Per-sequence subgroup metrics: not reported** (no per-contrast Dice for water / in-phase / out-of-phase or for other sequences, and no AMOS per-sequence breakdown beyond Fig. 5C/D "varying resolution and MR sequences", which is graphical only). [UNKNOWN]
- Generalization history: in P3 (Oct 2024, model trained only on NAKO/UKBB), AMOS was out of distribution: Dice 0.76 ± 0.19, "despite not training our model on some of the MR sequences". "To make our approach fully complementary to other existing segmentation approaches, we did not include Amos in our training." J attributes the improvement to adding contrast-enhanced internal MRI: "After incorporating contrast-enhanced images into our training set, our method achieved performance comparable to MRSegmentator… and MRISegmenter". **J does not repeat the explicit "AMOS not in training" statement.** It states only "All evaluations were performed on subjects not previously included in training and validation datasets." [EMPIRICAL-GENERALIZATION / DOCUMENTED]
- Comparisons are by the VIBESeg authors with their own label harmonization (e.g. lung lobes merged, crop of MRISegmenter to 50 mm around the GT, MedSAM2 given GT bounding boxes). These are not independent benchmarks. [DOCUMENTED]
- Evidence beyond the training distribution: AMOS MRI/CT only. No evaluation on other non-NAKO/UKBB whole-body Dixon cohorts (e.g. SHIP is mentioned only as a cohort), on brain/extremity MRI, or on pathology-rich clinical MRI with expert labels, apart from AMOS. [DOCUMENTED (absence)]

## 8. Overlap with TCIA/IDC

Training images in IDC would compromise independent evaluation on IDC. Unreported is not the same as absent: every "not documented" entry below is an unknown and is not used as an exclusion criterion.

| Dataset | Role | TCIA/IDC link documented? | Assessment |
|---|---|---|---|
| NAKO (German National Cohort) | Training, internal test, Freiburg test, Kart comparison | No | INFERENCE: NAKO is an access-controlled German cohort (J: "restricted but can be requested if access to NAKO or UKBB exists"). No VIBESeg source mentions TCIA/IDC. Overlap with IDC is unlikely, but not verified by IDC query (out of scope). |
| UK Biobank | Training, internal test | No | INFERENCE: access-controlled (application 87802). Overlap with IDC is unlikely (not verified). |
| Internal TUM MRI (incl. contrast-enhanced) and full-body CT | Training | No | UNKNOWN: "existing collection" at one institution. Not described as public. No TCIA link. |
| AMOS (Ji et al. 2022; 500 CT + 100 MRI, per arXiv:2206.08023 abstract) | External test (MRI n = 60; CT n not reported) | No | UNKNOWN in VIBESeg sources. The AMOS abstract describes multi-center data. Institution names were not verified in this pass. No TCIA provenance found in the sources read. |
| VerSe (ref 30) | Bone/spine "improvement" in final iterations (role ambiguous) | No | UNKNOWN whether VerSe images entered training. VerSe CT provenance was not checked here. |
| Fischer 2023 lower-body bone DB (ref 35) | Bone "improvement" (role ambiguous) | No | Source CT = Virtual Skeleton Database (SMIR/Zenodo VSDFullBody), postmortem whole-body CT, CC BY-NC-SA (Fischer 2023, PMC10624917). Not TCIA per that paper. Whether images were used for training is UNKNOWN. |
| Möller 2025 stump-rib CT cohort (ref 34) | Rib "improvement" (role ambiguous) | No | UNKNOWN (cohort source not stated on the arXiv abstract page). |
| CT TotalSegmentator v2 (model, not data) | Label bootstrapping on manipulated water images | n/a | Only model predictions were used, so there is no direct image overlap. Indirect influence: TS-CT training data shaped the initial labels (INFERENCE). TotalSegmentator CT *dataset* use is not reported. |
| SPINEPS, Jung et al. body-composition, Kart et al. models | Label bootstrapping / reference | n/a | Applied to NAKO/UKBB images. No IDC link. |
| README example images s0284, s0286, s0287, s0288 from Zenodo 11367005 (TotalSegmentator MRI dataset v1.0.0) | Demo only ("examples that were never seen during training") | **Yes, indirectly.** The Zenodo record states the dataset "contains some images from IDC … (see column 'source' in meta.csv)". | Whether these four cases are IDC-sourced is UNKNOWN (meta.csv sits inside the 2.4 GB zip and was not downloaded). Not a training dataset per README. |

## Datasets table

| Dataset | Role | n + count unit | Modality | Sequences | Origin | Public? | TCIA/IDC link documented |
|---|---|---|---|---|---|---|---|
| NAKO | Train / internal test / external test (Freiburg, Kart) | Training share not broken out (total training 626 subjects / 2897 series incl. UKBB+internal). Test: 6 subjects × 3 series (internal). Freiburg 50 (organs) / 40 (body comp.) subjects × 3 images. Kart comparison 1000 | MRI 3 T (cohort paper) | VIBE 2-pt Dixon (water, in, opp); HASTE T2w; PD (hip); 6-pt Dixon/MEVIBE; sagittal T2w TSE | Germany (sites Augsburg, Neubrandenburg per P1–P3) | Restricted (application) | No |
| UK Biobank | Train / internal test | Not broken out. Internal test 6 subjects × 3 series | MRI 1.5 T (cohort paper) | Dixon neck-to-knee (2.2 mm in-plane, 3 mm) | UK | Restricted (application 87802) | No |
| Internal TUM MRI | Train | Not reported | MRI | Torso MRI incl. contrast-enhanced; otherwise not reported | Germany (single institution) | No | No |
| Internal TUM CT | Train | 538 CT series (subjects not reported) | CT | Full-body CT | Germany | No | No |
| AMOS MRI | External test | 60 scans ("training and test set combined") | MRI | Mixed incl. contrast-enhanced, coronal | Per AMOS paper (not verified here) | Yes | Not documented |
| AMOS CT | External test | Not reported | CT | — | Per AMOS paper | Yes | Not documented |
| VerSe | Bone/spine improvement (ambiguous) | Not reported | CT | — | Not checked | Yes | Not documented |
| VSD / Fischer 2023 | Lower-extremity bone improvement (ambiguous) | Not reported (Fischer DB: 20 subjects) | Postmortem CT | — | SMIR VSD | Yes (CC BY-NC-SA) | Not TCIA (per Fischer 2023) |
| Stump-rib CT cohort (Möller 2025) | Rib improvement (ambiguous) | Not reported | CT | — | Not reported | Model/masks published; data not checked | Not documented |

## Discrepancies

1. **Model ID vs paper:** the paper does not name a dataset ID. README called 99 the "publication version (current)" (2025-05-09), then made 100 "current" (2025-06-13), before journal submission (2025-07-01). Today both 100 and 99 link to the journal DOI.
2. **Model 99 description changed** from "axial 1.41 mm, S=3mm" (2025-05-09) to "sagittal 1.41 mm, R=3mm" (2025-06-13), while the 099*.zip assets kept their 2025-05-09 upload time. Model 98 changed from "MRI/CT" to "MRI".
3. Training size across versions: P1 101 subjects (85 NAKO + 16 UKBB). P2/P3 158 subjects / 1704 series (1703 in Key Points), 72 female, age 55 ± 12. J 626 subjects / 2897 series (2359 MRI + 538 CT), 290 female, age 53 ± 16.
4. Internal test mean Dice: P1 0.89 ± 0.07, P3 0.92 ± 0.04, J 0.90 ± 0.06.
5. AMOS MRI mean Dice: J Abstract 0.81 ± 0.14 vs J Results 0.81 ± 0.15. P3 0.76 ± 0.19. The J Abstract says the model "ties with the best model", while J Discussion says "MRISegmenter yielded the best results on AMOS" (0.81 ± 0.14).
6. Splits: "3-fold-cross validation (20% hold-out)" (Abstract) vs "3 folds out of the standard 5-fold cross-validation" (Methods).
7. Disagreement mining: J "Kreit et al" (reference is Kart et al.) and "45 subjects with up to 13 different sequences each". P3 "selected 40 images". ESM "40 outliers".
8. Freiburg test: J Methods "organ segmentations in 50 subjects and body-composition segmentations in 40 subjects" vs Table 1 footnote "Each label contains 50 Segmentation with 3 aligned images each".
9. The six-point Dixon region is "abdomen" (J) vs "lower torso" (P1/P3).
10. Label 20: README "unused" vs TPTBox map "unused/rib (ct only)". J: 72 labels in CT (ribs). README label table title "Label Model 100 overview" lists 72 IDs including the unused one.
11. NAKO acquisition details (sites, 4 axial stacks, 1.4/3 mm) appear in P1–P3 but were dropped from J. UKBB 2.2 mm in-plane also dropped from J (it remains in the code warning text).
12. AMOS "training and test set combined", n = 60. Which AMOS release splits were used is not specified (INFERENCE: the labelled public MRI subset).
13. Name: "TotalVibeSegmentator" (P1–P3, pyproject `name`, older URLs) vs "VIBESegmentator" (J, README).
14. Default `memory_max`: run_VIBESegmentator.py 990000 MB vs `run_vibeseg` signature 9900000 MB (CLI value wins).
15. README install line "pip install TPTBox # use ==0.8.0 or ==0.7.6 if you encounter issues" conflicts with the pinned script's import of `TPTBox.segmentation.run_vibeseg` (present in TPTBox v1.1.0; not verified for 0.7.6/0.8.0).
16. TPTBox segmentation README example calls `run_vibeseg(image=..., out_path=...)`, but the v1.1.0 signature is `run_vibeseg(i, out_seg, ...)`. This documentation inconsistency was not executed.
17. `--logits` is exposed by the CLI but raises `NotImplementedError` in TPTBox v1.1.0 (fixed after v1.1.0).
18. GPU requirement: README v1.1.0 "4 GB" vs current "8 GB".

## Unavailable / unresolved

- Model-100 `dataset.json`, `plans.json`, `inference_config.json` (orientation, target spacing, channel names and count, normalization scheme, patch size, trainer, label mapping, memory keys). They exist only inside `100.zip`, which was not downloaded per instructions. If authorized, an HTTP range read of the zip's central directory and JSON members could recover these without the checkpoints. That has not been attempted.
- Which dataset ID produced the J/P4 results: not stated anywhere checked (J, ESM, P1–P4, README history, release notes).
- Per-source and per-contrast training counts, the list of 13 contrasts, scanner models and field strengths per training source, internal-data details, age/sex per source.
- Whether VerSe, VSD and stump-rib CT images entered training (vs. used to improve labels).
- Acquisition plane and 2D/3D for HASTE, PD, MEVIBE, UKBB Dixon and internal MRI.
- NAKO protocol full text (Bamberg 2015): RSNA returned 403 and the Augsburg OPUS mirror refused the connection. Only abstract-level facts via the MDC repository were used.
- AMOS institutions/scanners: only the arXiv abstract was read.
- Whether README demo cases s0284/s0286/s0287/s0288 are IDC-sourced.

## Sources consulted (accessed 2026-12-11)

| Source | What | Version / commit | Notes |
|---|---|---|---|
| https://doi.org/10.1007/s00330-025-12035-9 (link.springer.com HTML, `/content/pdf/...pdf`, `/tables/1-4`) | Journal article | Version of record 2025-10-09; Eur Radiol 36:2548–2562 (2026) | OK |
| https://static-content.springer.com/esm/art%3A10.1007%2Fs00330-025-12035-9/MediaObjects/330_2025_12035_MOESM1_ESM.pdf | ESM | — | OK (1 page, failure analysis) |
| https://arxiv.org/abs/2406.00125 ; /pdf/2406.00125v1–v4 | Preprint, all versions | v1 2024-05-31, v2 2024-10-14, v3 2024-10-18, v4 2025-09-08 | OK |
| github.com/robert-graf/VIBESegmentator (API: commits, tags, releases, trees; raw files) | Code, README history, release assets | d72826e (HEAD); tags v1.0.0 `57a6bd2`, v1.1.0 `0d56ee4`, v1.2.0 `514377c`, example `eea3497`; README commits `d762bcd67d`, `e7bd6d75bc`, `52e0e1cbfe` | OK |
| github.com/Hendrik-code/TPTBox @ 72c00d7 (v1.1.0) `TPTBox/segmentation/**`, `TPTBox/core/nii_wrapper.py`; compare v1.1.0...main | Inference code | v1.1.0; main `e6555819` (2026-12-07) | OK |
| Local `environment/vibeseg-tpt110-cu128/vibe_source_d72826e/` (run_VIBESegmentator.py, README.md, pyproject.toml, LICENSE) | Pinned copies | d72826e | Two files byte-verified against upstream |
| https://zenodo.org/api/records/11367005 | README example source (TotalSegmentator MRI dataset) | v1.0.0, 2024-05-28 | Metadata only |
| https://edoc.mdc-berlin.de/14809 | Bamberg 2015 NAKO WB-MRI (abstract summary) | — | Full text: pubs.rsna.org 403; opus.bibliothek.uni-augsburg.de connection refused |
| https://pmc.ncbi.nlm.nih.gov/articles/PMC7250878/ | Littlejohns 2020 UKBB imaging | — | First 100k chars read |
| https://arxiv.org/abs/2206.08023 | AMOS abstract | v3 | Abstract only |
| https://pmc.ncbi.nlm.nih.gov/articles/PMC10624917/ | Fischer 2023 lower-body bone DB | — | OK |
| https://arxiv.org/abs/2505.05004 | Möller 2025 stump ribs | v1 | Abstract only |
| WebSearch (Bamberg 2015; Fischer 2023) | Locating sources | — | **Secondary (search-engine summaries)**: used only to find URLs. Facts cited above come from the fetched pages. |

Access failures: pubs.rsna.org (HTTP 403); opus.bibliothek.uni-augsburg.de (connect refused/timeout); nature.com (303 to login: s41467-020-15948-9, and a mistyped DOI for Fischer). The Nature articles were read via PMC instead.

## Raw evidence files (SHA-256, current identity at download 2026-12-11)

```
f4f76ec2960f8635d797ec25dcc2ba9559f0478c43f2c905eaf3ad795909541e  arxiv_2406.00125_abs.html
e1d69df34c6f4b70595bd55a1f579a5552c4d12e77b6cf32fd06a6c6885bb64e  arxiv_2406.00125v1.pdf
b7c27946665c6c3a61f793c357483bf4cd2f84941bff79146635041cd7dee1de  arxiv_2406.00125v2.pdf
b442714acba01086250a509f7f238ed66b35e88efbc2e10f174cda4eafe7eb69  arxiv_2406.00125v3.pdf
8bbdd171f0c171e1e73f90ba9738c9efca5b449e26dabfef13fb4674c0407301  arxiv_2406.00125v4.pdf
4b629aaef13d0152fee7e3ff8849c0a76f5d7fa8538f9f9ca36ca931c9ce7185  eurrad_330_2025_12035_MOESM1_ESM.pdf
b70f65645841c6531648b12bd08b9744fbe5bbd1cff5b4bef1ee1482fc323409  eurrad_s00330-025-12035-9.html
44152a87da91259365bc9f4be6cbb37972ede5341bdde9875d515c1026865719  eurrad_s00330-025-12035-9.pdf
6868d5348f94428df852cedd0f884e06ae31f7c9dffee6cb6ef5fdfcc9b80c93  eurrad_table1.html
0672d6e367f329918fb291ba397277edda660defbc0c2bfb39b945d0d9200d47  eurrad_table2.html
818dc186618927505eb359ce48f5edaf5af299bd0b4454c41d9e6b8d30e2653d  eurrad_table3.html
c0ef58a21b32d8abeb133818b6213874df657e3b89d6c9abdd64e0cb300ef5dc  eurrad_table4.html
b4bd9e58c3144a0fbb292390b9e1fd92809509d0856a86c6baeae1b4d2d88c38  tptbox_compare_v110_main.json
baf672af5099f18bf895b373ffac605c1b14a07cb11e5f3f8ed93d5c3f437849  tptbox_v110/README.md
9664d8f643193e54cb3209b7f4c6c972cf2cc698f01318c46abf28f333a0770e  tptbox_v110/VibeSeg___init__.py
633e61edca72638e123e5658d174ecb553438759095563e3b88b3192d50817e6  tptbox_v110/VibeSeg_auto_download.py
e17dfa3348531f78252dea67519da43a8f72e9dfc7497be551281eca0dea0aac  tptbox_v110/VibeSeg_inference_nnunet.py
c50e5ae90566e5bc3e9420d4857c76f8403cb17f8b9529088b73a4211688f739  tptbox_v110/VibeSeg_vibeseg.py
2743db00d6fba667f30d6c5620a60facc5be33a844d652e36e2d65ab7e735d4a  tptbox_v110/__init__.py
301582273c1e22e3ecc278a4e24c439eb96701a1ba1728477e26bea71b5fe165  tptbox_v110/core_nii_wrapper.py
770104f69b96d3d1d12a9267ffa3874b446e795ea2541765e7e6cd543f71f0f2  tptbox_v110/nnUnet_utils_default_preprocessor.py
1bb1de3dbc9c886d7fe74b2e98f88ce05214f80ea2abbcc3c8baf1ae44de4527  tptbox_v110/nnUnet_utils_estimate_nnunet_memory.py
92f851c06a1371e96e57f21b404dacf1ff00de16e7b55bd9e96e4187c6b63f7c  tptbox_v110/nnUnet_utils_export_prediction.py
ed157d622619eee2368250e3affabc6bc4b9a4d7f550f083faef3a8415b95255  tptbox_v110/nnUnet_utils_inference_api.py
b63e30769d2a742358ba0cda0504cd8bf32abdcd4ea8e5306536b66642334478  tptbox_v110/nnUnet_utils_predictor.py
cccbc66453641cc36810a9d672a2a0a1312d9fd602ffa73ebf8533bf00e81c83  tptbox_v110_tree.json
ea3829901c6c386fc6eb02d29ffa088ee34dc3edc80336edc15a00ac3c61c38b  vibeseg_README_at_52e0e1cbfe.md
0287954f35570a32960ed850450355fe6d8c8416a857646cb7edbcd59d3126b1  vibeseg_README_at_d762bcd67d.md
f0c3e024635be8c3899b4da4d024100cc404c3e7f5463e9dd86c9c69957892d2  vibeseg_README_at_e7bd6d75bc.md
1d71a74ee6dc38019bec4401a979b36b5664688096af9bc114875b9a2913f015  vibeseg_commits.json
7859261d9351ae111c8828aed8ba6604795e54db12ea3113004f4555f9bed477  vibeseg_d72826e__pack_zip.py
e51b1f9a437b6cceea136b10d0e55dc86c3e13a823dd93e9800168c53bcb8471  vibeseg_d72826e__test.py
bf15c6ffd23aede66b11d528b490f23bbdcbe1d136e6e9ec68a4b1d6230af3ac  vibeseg_d72826e_tree.json
06f035568c5377f9ae8e6268422f03ef8a6f72c2989a995a161ee5111f727b03  vibeseg_readme_commits.json
c05934c9634e2fc19c4fad7af8c900bad48c5ac89532cfc52487451be4242a79  vibeseg_releases.json
e50208a07df2d9628d62ca45d7dbee09de39083085e32acdbb6436246f9157ae  vibeseg_tags.json
7b3e134f1c1a69d857609873f96f628ee3ddb6581eef377add8ad187a185f82c  vibeseg_v100_README.md
43d16c0e74339867a43f5b18f86067ef7ec508d8248b9b9be56bb8a62a7d713e  vibeseg_v110_README.md
3c7d318057a572e4a04ed8f5871e1a68ad642e81f90539baffd2566b8a51251f  vibeseg_v110_auto_download.py
8ba76d6cd14ec1b970f54eba008aed7fc9ab2f6dc5fd0b98bf81236f63a6cc05  vibeseg_v110_inference_nnunet.py
9933640a05cf491b5444572dfd67dcb3ce708efabdd265af6910e43180f8ed8e  vibeseg_v110_run_VIBESegmentator.py
969862868e4abbf30f7ca3b08b367a8363eda6a62c1d04d263da3f3faa4d94db  vibeseg_v110_run_VIBEVibeSegmentator_multi.py
d616db90f5885ff68d83c02f73ad66c50a66ce600632f484639a237da4038b8c  vibeseg_v110_tree.json
33ef0fac25cb67fbc432bf09f93c1aa89152670c8e9cbdd93058520cce271247  zenodo_11367005_record.json
```
