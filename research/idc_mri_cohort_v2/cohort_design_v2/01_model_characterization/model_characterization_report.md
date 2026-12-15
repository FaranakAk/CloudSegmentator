# Step 1 — Characterization of four MRI segmentation models and their training data

**Models:** TotalSegmentator MRI, MRSegmentator, VIBESegmentator, IMPACT-Seg  
**Date:** 2026-12-11 · **Revision:** r2, post-review corrections (change log in §11) · **IDC release referenced:** v25 (collection-level only)  
**Companion files:** `model_characterization_matrix.csv` (side-by-side, 45 rows), `training_dataset_inventory.csv` (27 dataset rows), `sources.md` (source keys used below in brackets), `evidence/` (per-model evidence files with line-level citations and quotes), `scripts/` (reproduction).

Evidence categories are kept separate throughout:
- **[DOC]** documented training characteristic;
- **[REQ]** hard technical requirement enforced by code or configuration;
- **[REC]** author-recommended usage condition;
- **[EMP]** empirically supported generalization (a reported evaluation);
- **[INF]** inference by this investigation;
- **[UNK]** not reported in any source consulted.

An unreported training characteristic is reported as unknown. It is never treated as an exclusion criterion.

---

## 0. Key findings

1. **Training data from IDC exists, and it reaches two of the four models.** The counts below are dataset images linked by case ID (sNNNN); none is linked to a DICOM UID.
   - **TotalSegmentator MRI dataset v2:** its `meta.csv` marks **127 IDC-sourced dataset images**. Of these, **111 are in the training split** (the pinned weights' training data) and **16 are in the internal test split**, which is not training [TS-META2; E-PLANS]. The paper's text gives 116 IDC MRIs. That discrepancy is recorded (§6), not reconciled.
   - **IMPACT-Seg:** linking its released split files to `meta.csv` shows that **95 of its 374 TotalSegmentator-MRI training volumes are IDC-sourced**: 84 from the TotalSegmentator training split and 11 from its internal test split. Each is in the training partition of at least four of the five folds, so the default ensemble has seen all 95 [IS-SPLITS; `evidence/impactseg_tsmri_crosslink_summary.md`].
   - **Union:** **122 IDC-sourced dataset images were used in training by at least one of the two models** (111 + 95 − 84) [`evidence/idc_sourced_training_union_summary.md`].
   - **Collections:** all 18 named IDC image collections exist in IDC v25 [IDC-V25].
   - **No series-level mapping:** a targeted search of official supplements, dataset metadata and repositories found **no mapping to IDC SeriesInstanceUIDs** [`evidence/idc_training_series_uid_mapping_search.md`]. Exact training-series identification is therefore unavailable. Collection-level provenance is kept as descriptive information, not as an eligibility criterion.
2. **The four models are not independent.** Their reference labels share a lineage:
   - TotalSegmentator MRI used MRSegmentator drafts for 12 structures [TS-P2 S3].
   - MRSegmentator and VIBESegmentator both bootstrapped labels from TotalSegmentator CT [MRS-J; VB-J].
   - IMPACT-Seg kept TotalSegmentator-MRI labels and filled gaps with TotalSegmentator MRI and NV-Segment-CTMR predictions; NV-Segment-CTMR was itself trained on TotalSegmentatorMR and AMOS-MR [IS-P §3.3; IS-NV].
   - Training images also overlap: the TotalSegmentator-MRI dataset, TotalSegmentator CT, NAKO, UK Biobank and AMOS each feed two or more models.

   Shared lineage is a **potential source of correlated errors and of increased inter-model agreement** on IDC. It has not been demonstrated or quantified for these models. Agreement cannot be read as independent correctness.
3. **The pinned versions are not always the published ones.**
   - MRSegmentator: the repository explicitly states that the authors' preprint evaluated weights **v1.1** [DOC; MRS-REPO]. The journal article names no weights version. Its NAKO results numerically match the repository's v1.1 column, so v1.1 is the **inferred** journal checkpoint [INF]. The pinned v1.2 moved NAKO from external test into training [MRS-REL; MRS-REPO].
   - The VIBESegmentator paper never names the model ID it evaluated; ID 100 is the most plausible [INF] [VB-REPO history].
   - TotalSegmentator v3.0.x exists on GitHub (not on PyPI). Its MR model is retrained on 1,751 subjects, using a dataset that contains **381 IDC-sourced MRI** [TS-V3; TS-META3].
   - The pinned IMPACT-Seg weights are the ones the paper describes, and HF HEAD changes only app metadata.
4. **Training distributions are narrow along several axes that IDC MRI varies on:**
   - Acquisition plane:
     - TotalSegmentator documents non-axial acquisitions in training, qualitatively ("varying orientations"; proportion unreported).
     - VIBESegmentator documents NAKO **sagittal T2w TSE** acquisitions in training, computationally resampled to its axial training grid. Resampling does not change the acquisition plane or the through-plane resolution [VB-J; VB-P3].
     - MRSegmentator reports no non-axial training data, and its author calls sagittal "a known problem".
     - IMPACT-Seg does not report training acquisition orientation. Its external MRI test excluded coronal and sagittal slabs by design [IS-P S1].
   - Body region: MRSegmentator and VIBESegmentator cover torso only.
   - Sequence family: MRSegmentator, VIBESegmentator and part of IMPACT-Seg are Dixon/GRE-heavy. No model documents DWI/ADC, FLAIR, perfusion, MRA or cine at scale.
   - Population: training is almost all adult and European, plus US IDC cases.

   **No model reports accuracy by acquisition plane, field strength or vendor.**
5. **Inference preprocessing has a common core with consequential differences.** All four are single-channel 3D models with no modality flag. All reorient computationally (RAS or LPS) and normalize each image by a whole-image z-score; I confirmed this from the local nnU-Net plans for the three nnU-Net models [E-PLANS] and from the configuration for IMPACT-Seg [IS-APP]. They differ in:
   - target grid: 1.5 mm isotropic (TotalSegmentator, MRSegmentator); 1.406 × 1.406 × 3 mm axial (VIBESegmentator); 1.5 × 1.5 × 2 mm (IMPACT-Seg);
   - folds: 1, 5, 3 and 5;
   - input interpolation order;
   - pre-normalization casts: TotalSegmentator casts to **int32**, VIBESegmentator squashes images whose maximum exceeds 10,000;
   - DICOM handling;
   - uncertainty: only IMPACT-Seg outputs an uncertainty (fold-disagreement) map.

---

## 1. Scope and method

**Versions characterized** are those pinned in this project's existing environments [ENV-*]:

| Model | Code | Checkpoint |
|---|---|---|
| TotalSegmentator MRI | `totalsegmentator` 2.18.0; source commit `c59be95b8392…` (tag v2.18.0 + 33 commits, MR config identical) | `total_mr` = tasks 850 + 851 (1.5 mm), release `v2.5.0-weights`, "1088subj"; fold 0 |
| MRSegmentator | 2.0.0 = commit `96585773261c…` (= HEAD) | weights v1.2.0 (`Dataset050_ukbb_inhouse_nako`), 5 folds |
| VIBESegmentator | repo `d72826eddb5c…` (= HEAD) + TPTBox 1.1.0 (`72c00d7e0b35…`) | model ID 100 (`Dataset100`, ResEnc-L), 3 folds |
| IMPACT-Seg | konfai / konfai-apps / impact-seg-konfai 1.9.0 | HF `HCedric/IMPACTSeg@21c630b7987c…` `fine-3d`, 5 folds |

**Method:**
- I read the primary publications (all arXiv versions; journal versions where accessible), supplements, official repositories at the pinned commits, release notes, model cards, the training-dataset publications, and the relevant inference code. Every fact carries a source key, and line numbers are in `evidence/*_findings.md`.
- Three additional primary data sources were read directly, without downloading any image or weight:
  1. The **nnU-Net `plans.json`/`dataset.json`** of the checkpoints already stored locally. These give normalization, spacing, channel names, labels and training-case counts [E-PLANS].
  2. The **`meta.csv` files of the TotalSegmentator MRI datasets v1, v2 and v3**. I extracted them from the Zenodo ZIPs by HTTP range requests, reading only the ZIP directory and the single member, with CRC verified [TS-META1–3].
  3. **IMPACT-Seg's released fold split files** [IS-SPLITS].
- IDC was consulted at collection level only, to check whether named source collections exist in IDC.
- Per the task scope I did not query the IDC population, set eligibility, sample, or run inference.

---

## 2. Model summaries

### 2.1 TotalSegmentator MRI
- **Purpose:** "robust segmentation of major anatomic structures independently of MRI sequence" [REC; TS-P2].
- **Labels:** `total_mr` outputs 50 classes, including whole brain, a single vertebrae class, intervertebral discs and spinal cord [REQ; TS-REPO]. The paper describes 80 structures across six models; the remaining ones are now separate, partly licensed tasks [DOC; discrepancy D-TS2].
- **Training** [DOC; TS-P2; TS-META2]:
  - 1,088 cases: 561 MRI + 527 CT, one random series per examination. The internal test set is 55 MRI.
  - MRI sources: Basel PACS (2011–2023) plus IDC.
  - `meta.csv` breakdown: 488 Basel, 127 IDC (111 train, 16 internal test), 1 row with no metadata. Siemens 438 / GE 129 / Philips 33. 1.5 T 322 / 3 T 266 / 0.55 T 9 / 1 T 3.
  - Slice thickness median 3 mm, range 0.4–15 mm.
  - Study types are very broad (abdomen, knee, heart, spine, head, pelvis, breast, extremities).
  - Sequence families: spin echo 335, gradient echo 186, plus IR, EPI and research-mode entries.
  - Non-axial acquisitions are present (Fig 1 examples; P1 "varying orientations"), but their proportions are not reported.
- **Preprocessing** [REQ; TS-REPO]:
  - Inputs are NIfTI or DICOM (via dicom2nifti). 2D input is rejected; for 4D input only the first volume is used.
  - Images are reoriented to closest-canonical RAS, resampled to 1.5 mm with order-1 interpolation, and **cast to int32**.
  - nnU-Net then applies per-image z-score normalization [E-PLANS].
  - One fold, no TTA. No field-of-view or body-part check.
- **Evaluation** [EMP]:
  - Internal Dice 0.839 (80 structures) and 0.862 (50).
  - AMOS 20 MRI: 0.886. CHAOS 20 MRI: 0.890.
  - Reference provenance: the internal test uses the dataset's own labels (same annotation pipeline as training). The AMOS and CHAOS references are the challenge labels, completed for structures they lack by a board-certified radiologist who is an author, so they are partly author-created [DOC; TS-P2].
  - No subgroup results.
  - Reported weak structures: iliac veins, pancreas, adrenals, prostate. Thick sections (>6 mm) degrade small structures.

### 2.2 MRSegmentator
- **Purpose:** 40 classes in MRI and CT of thorax, abdomen and pelvis [REC]. Authors: "don't use the model for regions that it wasn't trained for"; sagittal sequences are "a known problem" [REC; MRS-REPO; MRS-ISSUE 23].
- **Training** [DOC; MRS-J; MRS-REL; E-PLANS]:
  - UK Biobank Dixon: 1,200 images from **only 50 participants** (6 stations × 4 contrasts), 1.5 T, axial 3D.
  - Charité kidney-tumour patients: 221 series (T1, T2 fat-sat, post-contrast T1 fat-sat; 1.5 and 3 T), axial.
  - TotalSegmentator CT: 1,228 scans.
  - v1.2 adds NAKO 3 T Dixon and T2 HASTE (900 station images, 50 participants).
  - `dataset.json` reports 3,749 training cases, against 3,549 from the documented counts.
  - No non-axial acquisitions are reported.
- **Preprocessing** [REQ; MRS-REPO]:
  - Single-channel 3D only (`ndim == 3` assertion). The header must have an orthonormal direction.
  - Images are reoriented to LPS. A spacing bug for some orientations existed before v1.3.2 and is fixed in the pinned 2.0.0.
  - nnU-Net 1.5 mm isotropic, per-image z-score. The channel is named "MR", although CT was in training.
  - 5-fold ensemble by default.
  - DICOM input: if a folder holds several series, the first is used with only a warning.
- **Evaluation** [EMP]:
  - Checkpoint: the preprint results are documented as v1.1 [DOC; MRS-REPO]. The journal results are inferred to be v1.1 from numeric agreement [INF].
  - Results: NAKO 0.85–0.91, AMOS MRI 0.79, TotalSegmentator-MRI v1 test 0.74.
  - Reference provenance:
    - NAKO: annotated by the same team that annotated the training data; the authors acknowledge possible annotation bias [DOC; MRS-J].
    - AMOS: the challenge's semi-automatic, radiologist-refined labels.
    - TotalSegmentator-MRI v1 test: 29 of 30 test-split images with the TotalSegmentator group's own labels. The split contains 9 IDC-sourced images [TS-META1]. Which image was omitted is not reported, so 8 or 9 IDC images were evaluated.
  - Failure modes: pelvic left–right confusion, edge-of-FOV errors, fat-only images under-segmented, post-nephrectomy anatomy.

### 2.3 VIBESegmentator
- **Purpose:** neck-to-knee torso segmentation for NAKO and UK Biobank Dixon. Labels extend to compartment boundaries, and the model "works also on CT" [REC; VB-J; VB-REPO].
- **Labels:** 71 in MRI. Includes body-composition classes, five lung lobes, supra-aortic vessels, and vertebra body vs posterior elements without instance numbering.
- **Training** [DOC; VB-J; E-PLANS]:
  - 2,897 series from 626 subjects: 2,359 MRI and 538 CT.
  - Sources: NAKO, UK Biobank, and TUM internal torso MRI (including contrast-enhanced) and CT. **No per-source or per-contrast breakdown.**
  - Inputs are single images: water, in-phase or opposed-phase. Other NAKO contrasts were added: HASTE, PD, multi-echo Dixon, and **sagittally acquired T2w TSE** (spine), computationally resampled to the axial training grid. Proportions are not reported. The acquisition orientation of the HASTE, PD, multi-echo Dixon, UK Biobank and internal MRI is not reported [UNK].
  - `dataset.json`: `numTraining` 8,623 (unit unexplained), channel "any", orientation RAS, spacing 3 × 1.40625 × 1.40625 mm, per-image z-score.
  - Population cohorts with "fewer anomalies", predominantly Caucasian.
- **Preprocessing** [REQ; VB-TPT]:
  - Inputs are NIfTI/NRRD/MHA; there is **no DICOM reader**.
  - Volumes with ≤ 1 voxel in any dimension are rejected.
  - Reoriented to RAS and resampled with cubic interpolation to the axial 3 mm grid. Intensities with a maximum above 10,000 are rescaled.
  - 3 folds, no TTA. Nearest-neighbour return to the input grid.
- **Evaluation** [EMP]:
  - In-distribution test 0.90. Its reference was manually corrected by the authors under the same annotation protocol as training, which the authors note favours their model.
  - Freiburg NAKO labels: liver 0.93, pancreas 0.81. This reference comes from an independent expert group, on NAKO, the cohort the model was trained on.
  - Kart et al. model outputs on 1,000 NAKO scans are an automatic reference. They measure model agreement, not accuracy.
  - AMOS MRI 60: 0.81, against the challenge's semi-automatic, radiologist-refined labels. The October 2024 preprint, before contrast-enhanced training data were added, reported 0.76.
  - No per-sequence metrics.
  - Failure modes: anatomical variants (horseshoe kidney), cysts, enlarged organs, PD/TSE signal drop, and undefined behaviour outside the torso FOV.

### 2.4 IMPACT-Seg
- **Purpose:** radiotherapy-oriented CT/CBCT/MRI segmentation from head-and-neck to pelvis, with **no modality flag**. Paediatric, limb/joint-only and brain-only scans are out of scope [REC; IS-HFM].
- **Labels:** 126 output labels, including vertebra and rib instances and head-and-neck organs at risk. There is no whole-brain label.
- **Training** [DOC; IS-P; IS-HFD]:
  - 8,290 volumes: 4,366 CT, 3,143 CBCT, 781 MRI.
  - MRI sources: TotalSegmentator-MRI 374; SynthRAD 2023/2025 229 (including about 27 volumes from a 0.35 T ViewRay MRIdian with 2D bSSFP [INF from case-ID prefixes]); MTBD 120 (60 healthy subjects × in/opposed-phase Dixon); AMOS-MR 58.
  - No spatial augmentation.
  - MRI test folds were resampled from the training pool.
  - The authors warn that every dataset case was used in training by some fold.
- **Preprocessing** [REQ; IS-APP]:
  - Canonical RAS → whole-volume z-score (including background, no HU window) → resample to 1.5 × 1.5 × 2 mm → 128³ patches.
  - Patches are fused by keeping the most-confident patch per voxel.
  - Five folds. The paper says fold outputs are averaged; the pinned code appears to take a label vote [INF; discrepancy].
  - A **fold-disagreement uncertainty map** is available.
- **Evaluation** [EMP]:
  - External TotalSegmentator v3 MRI (253 axial or isotropic cases; 137 from IDC): 0.778, ensemble 0.795. TotalSegmentator MRI 2.4.0 scored 0.843 and MRSegmentator 0.812 on the same set.
  - Reference provenance: the TotalSegmentator MRI dataset v3 labels, produced by the TotalSegmentator group. Their annotation procedure for the added cases is not described in the sources consulted. The authors state that TotalSegmentator training overlap "cannot be excluded" [IS-P S2].
  - Fold disagreement detects Dice < 0.7 failures with AUROC 0.92–0.93.
  - Non-axial MRI: the external MRI set excluded all coronal and sagittal slabs by design (S1). No non-axial result is reported in the sources consulted. Whether non-axial images occur in the internal MRI test folds is not reported; they are drawn from a pool that includes TotalSegmentator-MRI cases [UNK].

---

## 3. Similarities and differences

### 3.1 Commonalities
- **Architecture family:** three are nnU-Net 3D full-resolution models trained without mirroring, because their labels are lateralized. IMPACT-Seg is a residual-encoder U-Net in KonfAI, also trained without flips [REQ].
- **Input:** a single 3D scalar volume, with no sequence or modality conditioning. Every Dixon image, echo or contrast is a separate input [REQ].
- **Mixed-modality training:** all four include CT, and IMPACT-Seg also CBCT [DOC].
- **Normalization:** per-image z-score in all four [REQ; E-PLANS; IS-APP]. Consequence [INF]: what the image contains determines its intensity scaling. That includes background, field-of-view extent, fat fraction, coil shading and contrast agent.
- **Reorientation:** computational reorientation before inference, inverted afterwards [REQ]. This makes axis order consistent, but it **does not** turn a thick-slice sagittal or coronal acquisition into an axial one. The through-plane spacing stays in the acquired direction and is then interpolated to the model grid.
- **Annotation:** model-assisted labelling with expert review, in which the TotalSegmentator family appears as a bootstrap source in every model's lineage [DOC].

### 3.2 Key differences

| Axis | TotalSegmentator MRI | MRSegmentator | VIBESegmentator | IMPACT-Seg |
|---|---|---|---|---|
| Training MRI diversity | Highest: clinical routine, 2 sources (Basel + IDC), ~30 scanners, many body regions | Low: 2 cohorts plus 1 clinic; Dixon and abdominal; 50 UKBB participants | Low to moderate: cohort Dixon, extra NAKO contrasts, internal contrast-enhanced torso | Moderate: TS-MRI subset, RT MRI (incl. 0.35 T), healthy whole-body Dixon, AMOS |
| Non-axial acquisitions in training | Documented, qualitatively (proportion unknown) | Not reported | Documented: NAKO sagittal T2w TSE (spine), computationally resampled to the axial grid; proportion unknown. Other contrasts' orientation unreported | Not reported |
| Anatomical scope | Whole body including brain and limbs | Thorax to thigh | Neck to knee | Head-neck to pelvis, no brain |
| Model grid | 1.5 mm iso | 1.5 mm iso | 1.406 × 1.406 × 3 mm axial | 1.5 × 1.5 × 2 mm |
| Folds at inference | 1 | 5 | 3 | 5 |
| DICOM input | Yes (dicom2nifti) | Yes (SimpleITK; first series if several) | No | Yes (KonfAI; untested) |
| Pre-normalization cast | int32 | — | float16, squash if max > 10,000 | float32 |
| Uncertainty output | No | No | No (logits broken in 1.1.0) | Fold-disagreement map |
| IDC-sourced training (case-ID linkage, no UIDs) | 111 training images (of 127 IDC-sourced dataset images; 16 are internal test) | None documented | None documented | 95 volumes via TS-MRI (84 TS-train + 11 TS-test). Union with TS: 122 |

### 3.3 Label definitions affect agreement
These are documented definitional differences, not errors, so cross-model comparison must use harmonized, anatomically equivalent labels [DOC]:
- VIBESegmentator deliberately extends labels to compartment boundaries, so the aorta includes its wall.
- MRSegmentator's "spine" covers vertebral bodies only, excluding arches and discs.
- TotalSegmentator has a single "vertebrae" class; IMPACT-Seg numbers individual vertebrae.
- VIBESegmentator merges small bowel and colon into "intestine".
- IMPACT-Seg has no whole heart or lung; MRSegmentator and TotalSegmentator have no lung lobes.
- Only TotalSegmentator segments whole brain.

---

## 4. Shared lineage and non-independence

| Link | Evidence | Effect on an agreement study |
|---|---|---|
| TotalSegmentator MRI ← MRSegmentator drafts (12 structures: gallbladder, stomach, adrenals, small bowel, duodenum, colon, portal/splenic vein, iliac vessels) | TS-P2 S3 | Potential source of correlated errors and increased TS–MRSeg agreement on these structures [INF; not demonstrated] |
| MRSegmentator, VIBESegmentator ← TotalSegmentator CT model drafts | MRS-J; VB-J | Shared definitions and potentially shared biases for organs and vessels [INF; not demonstrated] |
| IMPACT-Seg ← 374 TS-MRI volumes with TS labels, TS-MRI predictions, NV-Segment-CTMR (trained on TotalSegmentatorMR and AMOS22MR) | IS-P §3.3; IS-NV | IMPACT–TS agreement is not independent. Correlated errors and increased agreement are possible, especially for vertebrae and other TS-sourced labels [INF; not demonstrated] |
| Shared training images: TS-CT (TS, MRSeg, IMPACT); NAKO and UKBB (MRSeg v1.2, VIBE); AMOS MRI (IMPACT train; others test); TS-MRI (TS, IMPACT train; MRSeg test) | inventory D03, D10–D14, D20 | Correlated errors are plausible on similar inputs [INF; not demonstrated] |

Shared lineage is a **potential** source of correlated errors and of increased agreement. No source consulted measures its effect for these four models, and this investigation did not either. Agreement among the four should therefore be read as **consistency within a partly shared model ecosystem**, not as correctness. It may overstate reliability on inputs close to the shared sources.

---

## 5. Overlap between training data and IDC

| Model | IDC-sourced data | Status |
|---|---|---|
| TotalSegmentator MRI (pinned v2 weights) | 127 IDC-sourced **dataset** images in TS-MRI v2 `meta.csv`: **111 training**, 16 internal test (not training). The paper text gives 116 (§6). Source collections are listed in TS-P2 S1, all present in IDC v25 | **Documented overlap, 111 training images; series not identifiable** |
| TotalSegmentator MRI v3 (not pinned) | 381 IDC-sourced dataset images (344 train), 254 of them whole-body | Relevant only if v3 is adopted (decision deferred) |
| IMPACT-Seg | 95 of 374 TS-MRI training volumes are IDC-sourced: 84 TS-train + 11 TS-test, each in ≥ 4 of 5 training folds | **Documented overlap (indirect); series not identifiable** |
| **Union, TS MRI ∪ IMPACT-Seg** | **122** IDC-sourced dataset images used in training by at least one model (111 + 95 − 84); 5 of the 127 are in neither | `evidence/idc_sourced_training_union.csv` |
| MRSegmentator | No IDC/TCIA training data documented. Its TS-MRI v1 test split contains 9 IDC-sourced images; 29 of the 30 split images were evaluated (evaluation only) | No training overlap documented |
| VIBESegmentator | No IDC/TCIA training data documented (NAKO, UKBB, TUM internal); role of VerSe/VSD/stump-rib CT unclear (CT only) | No training overlap documented |

Characteristics of the IDC-sourced TotalSegmentator training images [TS-META2]:
- mostly GE (94) and Philips (18), almost all 1.5 T;
- thick slices (median 5 mm, IQR 4.55–8);
- gradient-echo, spin-echo, research-mode and some EPI sequence types;
- study type and demographics unrecorded for most.

So they come from the older multi-institution TCIA cancer collections, not from the Basel distribution.

**Linkage caveat.** All case counts above come from dataset case IDs (`sNNNN`; IMPACT-Seg's `TotalSegV2_<src>__sNNNN`). They were not checked by file hash or DICOM UID.

**Training-overlap policy (post-review), applied:**
- **Direct UID mapping:** a brief, targeted search of official supplementary materials, dataset metadata (`meta.csv` v1–v3, ZIP directories, Zenodo records) and repositories (TotalSegmentator GitHub at pinned and HEAD; IMPACT-Seg GitHub and HF model and dataset) found **no mapping to IDC SeriesInstanceUIDs** [`evidence/idc_training_series_uid_mapping_search.md`].
- **Consequence:** exact training-series identification is **unavailable**. No IDC series can be listed as a confirmed training series for later exclusion.
- **Not done, per policy:** no contact with authors or collaborators, no image download, no geometry or content matching, and **no exclusion of whole collections**.
- **Collection-level provenance** (the 18 TS-P2 S1 collections) is kept as descriptive information. It is **not an eligibility criterion**.
- **Remaining implication** [INF]: an IDC evaluation of TotalSegmentator MRI or IMPACT-Seg may contain a small number of unidentified training series. This residual overlap has to be reported as a limitation.

---

## 6. Conflicting evidence and discrepancies

These are recorded, not reconciled. The full lists are in the evidence files: TotalSegmentator D1–D14, MRSegmentator 18 items, VIBESegmentator 18 items, IMPACT-Seg.

- **TotalSegmentator:**
  - **IDC count: paper 116 vs `meta.csv` 127. Unresolved; the cause is not determined.** Documented facts only:
    - The paper's text says 116 IDC MRIs were added. It does not split them into training and internal test.
    - The flow chart gives 576 PACS + 116 IDC − 55 test − 21 excluded = 616 dataset images (561 train + 55 test).
    - Table 1 reports 116 MRIs of unknown sex.
    - `meta.csv` v2 (616 rows) has 127 `source=idc` rows (111 train, 16 test) and 488 `source=usb` rows. One row (s0299) has no metadata.
    - 116 rows have blank `gender`: 115 of the IDC rows and the s0299 row. The other 12 IDC rows record sex (6 m, 6 f).
    - The numerical coincidence of the two 116 counts is noted, not used to reconcile the discrepancy.
  - Structure counts are 59 (P1), 80 (P2) and 50 (`total_mr`).
  - AMOS and CHAOS are called "test" sets in the text but "validation" sets in the flow chart.
  - PyPI 2.18.0 corresponds to tag `184fa47`, while the pinned commit is `c59be95`.
  - Input resampling-order defaults changed between releases (3 → 1 → 3 in v3).
- **MRSegmentator:**
  - Evaluated versus pinned weights: the preprint's evaluated checkpoint is documented as v1.1 by the repository. The journal's evaluated checkpoint is unstated and inferred as v1.1 from numeric agreement of NAKO per-class results. arXiv v1 predates v1.1 and probably reports v1.0 [INF]. The pinned weights are v1.2.
  - `numTraining` 3,749 (pinned `dataset.json`) vs 3,549 from documented counts. **Unresolved.**
  - UK Biobank data-field and cohort size differ between arXiv v1 and the journal.
  - Annotator descriptions differ across versions.
  - The DICOM SEG algorithm version is hard-coded as "1.2.3".
- **VIBESegmentator:**
  - The evaluated model ID is unstated.
  - `numTraining` 8,623 (pinned `dataset.json`) vs 2,897 series documented. Unit unexplained. **Unresolved.**
  - Label 20 is "unused" in the README and "rib (ct only)" in `dataset.json`.
  - Splits are described as "3-fold CV (20 % hold-out)" and as "3 of 5 folds".
  - AMOS 0.81 ± 0.14 vs ± 0.15; the abstract says "ties with the best model" while the discussion says "MRISegmenter yielded the best".
  - NAKO acquisition details appear only in the preprints.
- **IMPACT-Seg:**
  - Ensemble: averaging (paper) vs label vote (code reading, not executed). **Unresolved.** Investigation deferred to evaluation planning.
  - Fold sizes: 624/100/57 per modality in the paper vs 1,875/300/168 in the manifests.
  - **Apparent** patient-level split violation for MTBD [INF]. The paper and the HF dataset card both state that a patient's acquisitions, and in particular an MTBD subject's in- and opposed-phase MRI, stay in one partition.
    - Observation: in the released splits, volumes forming in/opposed-phase pairs fall in different partitions in 106 of 300 pair × fold instances.
    - File identity is well supported. Local case IDs map to HF paths through `hub_crosswalk.csv`, matched by SHA-256.
    - Subject identity is **not independently verified**. Pairing relies on naming only: matching local indices (`big_mac_in_NN` / `big_mac_out_NN`) and matching HF folder IDs (`sub-NNN_in` / `sub-NNN_out`). It was not checked against image headers, geometry or a released subject key.
    - The violation is therefore apparent, conditional on the naming reflecting subject identity.
    - Consequence, if real: MTBD-based internal test results for affected folds are not subject-independent. This does not affect the IDC overlap findings.
  - CBCT simulation count: 2,864 vs 2,865.
  - The AMOS licence is stated differently in different places.

---

## 7. Limitations of this investigation and access failures

- **Inaccessible publisher pages:**
  - RSNA (`pubs.rsna.org`) returned HTTP 403 for the TotalSegmentator MRI (*Radiology*) and MRSegmentator (*Radiology: AI*) journal pages and supplements. Substitutes: arXiv v2 (author-accepted, with supplement) for TotalSegmentator, and an institutional-repository copy of the publisher PDF for MRSegmentator. **The MRSegmentator journal supplement (Figs S1–S6) was not retrieved.**
  - The NAKO protocol paper was available at abstract level only.
  - The CHAOS dataset paper was not consulted.
- **TotalSegmentator MRI Fig 4** (training-set histograms) is vector graphics. With no PDF renderer available, it could not be read. The `meta.csv` distributions substitute for most of it, but not for acquisition orientation, which `meta.csv` does not record.
- **Not inspected:**
  - plans or config files for checkpoints not stored locally (TotalSegmentator v3, VIBESegmentator ID 99, MRSegmentator v1.1);
  - IMPACT-Seg's `fine-2.5d` and coarse apps, beyond their configuration files.
- **Not executed:** model code paths, including DICOM ingestion, IMPACT-Seg fold fusion and behaviour on single-slice or 4D inputs. Statements about these come from code reading.
- **Training-series UID search:** limited by policy to official supplements, dataset metadata and repositories. It did not include author contact, image matching, or IDC-side searches for redistributed TS-MRI annotations [`evidence/idc_training_series_uid_mapping_search.md`].
- **Case-ID linkage:** the TS-MRI ↔ IMPACT-Seg linkage (374/374 matched, also reproduced by the independent review) and the 122 union rest on dataset case IDs, not file hashes.
- **Untraceable sources:** several inventory facts (SynthRAD and MTBD subset composition) were inferred from case-ID prefixes and released file lists.
- **Subagents:** per-model primary-source reading was done by four parallel research agents. I spot-checked their key claims against the local plans files, the extracted `meta.csv` files, the IMPACT-Seg split files, and the pinned repo files available locally. The rest is cited at line level in the evidence files but was not independently re-read.

---

## 8. Unresolved questions

1. **Which IDC series are in the TotalSegmentator-MRI and IMPACT-Seg training data?** *Closed by policy (post-review): unavailable.* No official source maps them to UIDs (§5). Content matching and author contact are not to be pursued. Collection-level provenance is descriptive only. What remains open is how the residual, unidentified overlap is reported in later evaluation.
2. **Which TotalSegmentator version should be evaluated?** *Deferred to evaluation planning.* The pinned 2.18.0 is kept provisionally (v2 weights; 111 IDC-sourced training images). v3.0.x is on GitHub only, retrained, with 344 IDC-sourced training images in its dataset.
3. **IMPACT-Seg fold fusion:** softmax averaging (paper) or label voting (pinned code)? *Unresolved; investigation deferred to evaluation planning.*
4. **VIBESegmentator:** which model ID produced the published results? What is the unit of `numTraining` 8,623 against 2,897 documented series? *Unresolved.*
5. **MRSegmentator v1.2:** there is no external evaluation on NAKO-like data. The source of the 200-case difference in `numTraining` (3,749 vs 3,549) is unknown. *Unresolved.*
6. **Non-axial, thick-slice, low-field and non-anatomical sequences:** there is no quantitative evidence for any model. Should the IDC investigation measure these as variables rather than exclude them?
7. **Label harmonization:** a cross-model structure mapping with definition notes is needed before any agreement metric. This includes the vertebrae and spine definitions, lung vs lobes, intestine vs bowel, and VIBESegmentator's boundary-inclusive definitions.

---

## 9. Candidate MRI characteristics to investigate in IDC

These are **variables to measure** in the IDC MRI population in Step 2. They are not eligibility criteria. Each one plausibly modulates model behaviour, agreement or feasibility, according to the evidence cited. The DICOM attributes listed are where the information is expected; their completeness in IDC has not yet been checked.

| # | Characteristic | Expected DICOM / derived source | Why it may matter | Supporting evidence |
|---|---|---|---|---|
| C1 | **Collection-level training provenance** (collection is among the 18 TS-MRI v2 source collections), **descriptive only, not an eligibility criterion** | collection_id | Exact training series cannot be identified (no UID mapping). Residual training overlap (≤ 122 images across TS MRI ∪ IMPACT-Seg) may raise TotalSegmentator and IMPACT-Seg performance and agreement on these collections. Recording membership lets this be described. Whole collections are not excluded | TS-P2 S1; TS-META2; IS-SPLITS crosslink; `evidence/idc_training_series_uid_mapping_search.md` |
| C2 | **Anatomical region / field-of-view extent** (brain, H&N, thorax, abdomen, pelvis, extremity, whole body; partial vs full organ coverage) | BodyPartExamined (unreliable); StudyDescription / SeriesDescription; image extent in patient coordinates | Label scope differs (brain only in TS; torso only in MRSeg and VIBE; no brain in IMPACT). Authors report hallucinations outside the training FOV (MRSeg, VIBE) and FOV-edge errors | MRS-REPO notebook; VB-J; IS-HFM; MRS-A1 |
| C3 | **Acquisition plane** (axial / coronal / sagittal / oblique), as distinct from computational reorientation | ImageOrientationPatient | Non-axial training data documented for TS (qualitatively) and VIBE (NAKO sagittal T2w TSE, resampled to axial). Not reported for MRSeg or IMPACT. Sagittal is "a known problem" for MRSeg. IMPACT's external test excluded coronal and sagittal slabs by design. VIBE resamples every input to an axial 3 mm grid | TS-P1; VB-J; VB-P3; MRS-ISSUE 23; IS-P S1 |
| C4 | **Acquisition dimensionality and slice geometry** (2D multi-slice vs 3D; slice thickness, spacing between slices, gaps, anisotropy ratio) | MRAcquisitionType; SliceThickness; SpacingBetweenSlices; derived inter-slice distances | Thick slices (> 6 mm) degrade small structures (TS). All models interpolate to 1.5–3 mm grids. VIBE uses cubic upsampling | TS-P2 Failure cases; E-PLANS; VB-TPT |
| C5 | **In-plane resolution and matrix / FOV** | PixelSpacing; Rows/Columns | Small FOVs (joints, prostate, breast) undersample the model's training context. Patch-based models need cranio-caudal context for counting (IMPACT vertebra/rib shifts) | IS-HFM; E-PLANS |
| C6 | **Sequence family and weighting** (T1/T2/PD; GRE vs SE; IR/STIR/FLAIR; Dixon; bSSFP; EPI/DWI; TOF/MRA; perfusion/DCE; cine) | ScanningSequence; SequenceVariant; ScanOptions; SequenceName; EchoTime; RepetitionTime; InversionTime; FlipAngle; SeriesDescription | Training is Dixon/GRE-heavy for MRSeg/VIBE/IMPACT and broader for TS. DWI, FLAIR, perfusion and cine are essentially undocumented. VIBE reports PD/TSE signal-drop errors | MRS-J; VB-J Fig 4; TS-META2; DS-SR25 |
| C7 | **Dixon component and fat suppression** (in-phase, opposed-phase, water, fat; fat-sat) | ImageType values (e.g. W/F/IP/OP vendor tokens); ScanOptions (FS); SeriesDescription | MRSeg fat-only images under-segment. VIBE was trained on water/in/opp, not fat. TS recommends F/W images for tissue tasks. Each component is a separate input | MRS-J p.6; VB-J; TS-REPO README |
| C8 | **Contrast enhancement / phase** | ContrastBolusAgent; SeriesDescription | MRSeg trained on post-contrast T1fs. VIBE improved on AMOS after adding contrast-enhanced data. Z-score normalization is content-dependent | MRS-J; VB-J; IS-APP |
| C9 | **Derived and non-anatomical images** (ADC/parametric maps, subtractions, MIP/MPR, localizers/scouts, screen captures) | ImageType (DERIVED/SECONDARY, LOCALIZER); SOPClassUID; SeriesDescription | All models expect anatomical magnitude images. Localizers are often multi-plane, single-slice or 2D, and VIBE rejects 1-slice volumes | TS-REPO nnunet.py; VB-TPT L208–211 |
| C10 | **Multi-volume series** (multi-echo, multi-b-value, dynamic, multi-stack or multi-station in one SeriesInstanceUID) | NumberOfTemporalPositions; EchoNumbers; DiffusionBValue; StackID; position/orientation consistency within series | TS uses only the first volume of 4D input. MRSeg asserts 3D and its DICOM path reads one GDCM stack. Conversion of such series is ambiguous | TS-REPO L492–496; MRS-REPO; MRS-ISSUE 21 |
| C11 | **Geometric validity of the volume** (orthonormal direction, oblique/tilted stacks, irregular slice spacing, missing slices, mixed orientations) | ImageOrientationPatient / ImagePositionPatient consistency | MRSeg requires an orthonormal header. Wrong orientation metadata leads to failed segmentation. TS excluded studies with missing sections | MRS-J p.3; MRS-ISSUE 23; TS-P2 Fig 2 |
| C12 | **Field strength** | MagneticFieldStrength | Training is mostly 1.5–3 T. Low-field (< 1 T) data are minimal (TS 12 images; IMPACT ~27 MR-Linac volumes) | TS-META2; DS-SR25 |
| C13 | **Manufacturer / scanner model / software version** | Manufacturer; ManufacturerModelName; SoftwareVersions | Siemens-dominated training; GE MRI in TS training comes mainly from IDC. Vendor-specific Dixon/ImageType conventions | TS-META2; MRS-J; DS-MTBD |
| C14 | **Intensity representation** (stored bits, rescale slope/intercept, float vs integer range, very large maxima) | BitsStored; RescaleSlope/Intercept; pixel statistics | TS casts to int32 before normalization. VIBE squashes maxima > 10,000. Whole-image z-score depends on background and dynamic range | TS-REPO nnunet.py L546–552; VB-TPT L82–95 |
| C15 | **Population and pathology** (age including paediatric, sex, cancer type, large tumours, post-surgical anatomy, anatomical variants) | PatientAge; PatientSex; collection-level cancer type; clinical tables | IMPACT excludes paediatric. Pinned training is essentially adult. Documented failures: post-nephrectomy (MRSeg), horseshoe kidney/cysts/organomegaly (VIBE). IDC collections are cancer-focused | IS-HFM; MRS-J; VB-ESM |
| C16 | **Coil / station structure** (single station vs multi-station whole body; stitched vs per-station) | SeriesDescription; ImagePositionPatient ranges; series count per study | VIBE was trained on stitched neck-to-knee volumes. MRSeg trained on UKBB per-station images and says stitching is not required. IMPACT notes whole-body Dixon is under-represented | VB-J; MRS-J; IS-P §4.2.3 |
| C17 | **Artefacts** (motion, metal, fat–water swaps, signal drop, coil shading) | Not in DICOM; would need image QC | TS excluded major artefacts from training. VIBE was robust to swaps but sensitive to signal drop | TS-P2; VB-ESM; VB-J Fig 4 |
| C18 | **Computational size** (voxels after resampling to each model grid; slice count) | Rows × Columns × slices × spacing | Determines GPU/RAM need and splitting behaviour (TS splits above 512·512·900; MRSeg `--split_level`; VIBE RAM chunking). Feasibility differs by model grid and fold count | TS-REPO L568–590; MRS-REPO README; VB-TPT; IS-P Table 7 |

---

## 10. Reproducibility

All scripts use only the Python standard library and are run with the project's CPython 3.12.10 (`.tools/Python31210/python.exe -I`). They read metadata or small files only; none downloads images or weights.

| Script | Reproduces |
|---|---|
| `scripts/capture_source_versions.py <out.json>` | Pinned vs current versions (GitHub, PyPI, HF) → `evidence/source_versions.json` |
| `scripts/compare_hf_revisions.py HCedric/IMPACTSeg fine-3d <revA> <revB> <out.json>` | IMPACT-Seg pinned vs HEAD diff |
| `scripts/extract_nnunet_plans.py models <out.json>` | Normalization, spacing, labels and counts from local checkpoints → `evidence/nnunet_plans_summary.json` (records JSON SHA-256 as current identity) |
| `scripts/remote_zip_member.py list/extract <zenodo_url> …` | `meta.csv` extraction from TS-MRI Zenodo ZIPs (CRC-verified) |
| `scripts/summarize_totalseg_mri_meta.py <meta.csv> <out.md>` | TS-MRI dataset distributions by source and split |
| `scripts/crosslink_impactseg_tsmri.py <splits_dir> <meta.csv> <out.csv> <out.md>` | IMPACT-Seg × TS-MRI IDC-sourced case linkage |
| `scripts/extract_pdf_images.py <pdf> <out_dir>` | Raster figures from TS-P2 |
| `scripts/compute_idc_training_union.py <meta.csv v2> <crosslink.csv> <out.csv> <out.md>` | 127 / 111 / 16 / 95 / 84 / 11 / **122** IDC-sourced image counts → `evidence/idc_sourced_training_union*.{csv,md}` |

Remote sources change, so `source_versions.json` records the query time, and the evidence files record access dates and hashes. The UID-mapping search captures are in `evidence/raw/uid_mapping_search_20261211/`, with a SHA-256 manifest.

---

## 11. Revision log

**r2 (2026-12-11), after scientific review.** Original source evidence under `evidence/raw/` is unchanged. New evidence was added alongside it.
- Training-overlap policy applied (§0.1, §5, §8.1, C1). The targeted UID-mapping search found no mapping. Collection-level provenance is descriptive only, and no collection is excluded.
- IDC counts separated into dataset images (127), TS training (111) and TS internal test (16). Added the IMPACT-Seg breakdown (95 = 84 + 11) and the union of 122, with the case-ID caveat.
- The paper-vs-`meta.csv` IDC discrepancy is restated as documented facts only. The previous speculative reconciliation (unknown-sex rows) was removed.
- Non-axial training summary corrected: VIBESegmentator's sagittal T2w TSE is now acknowledged (§0.4, §2.3, §3.2, C3).
- Shared lineage reworded as a potential source of correlated errors and increased agreement, not demonstrated inflation (§0.2, §4).
- MRSegmentator: documented preprint checkpoint (v1.1) separated from the inferred journal checkpoint (§0.3, §2.2, §6).
- IMPACT-Seg: the external exclusion of non-axial slabs is restated without claiming non-axial MRI was never evaluated (§2.4).
- MTBD split violation qualified as apparent, by the evidence for file identity versus subject identity (§6).
- Reference-annotation provenance added for every reported external evaluation (§2).
- The `numTraining` and ensemble-fusion discrepancies are kept as unresolved. Pinned versions are kept provisionally. The TS v3 decision and the IMPACT fusion investigation are deferred to evaluation planning.
- Supersession notes added to the four preliminary `evidence/*_findings.md` files.
