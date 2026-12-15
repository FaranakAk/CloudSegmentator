# Integrated technical and acquisition characterization of IDC MRI (Step 3)

**Purpose:** describe the MRI in the working domain well enough to design a cohort for comparing TotalSegmentator MRI, MRSegmentator, VIBESegmentator and IMPACT-Seg.
**Inputs:** Step 2A population (IDC v25, 127,798 series), anatomical classification v0.3, Step 1 model report.
**Status:** for review. Nothing here sets eligibility, cohort size or allocation. No pixel data were downloaded.

## 1. Main findings

1. **Abdomen and non-prostate pelvis can support a cohort; chest cannot.** After technical screening, 213 abdominal and 188 pelvic patient ids have at least one conventional series that forms one regular volume. Chest has 4, and 96 of its 100 such series come from one sarcoma patient whose anatomy is unverified.
2. **Abdominal anatomy and training provenance are confounded.** 168 of the 213 usable abdominal patient ids (79%) are in collections that supplied TotalSegmentator MRI training data. In the pelvis it is 54 of 188 (29%). Of the 45 abdominal patient ids outside these collections, 28 are in eay131, which has the next problem.
3. **Many eay131 series appear to lack slices.** 516 of its 901 primary series (57%) have irregular spacing. In the inspected sample the gaps were mostly whole multiples of the slice spacing. Other collections rarely show this (50 of 6,472 series).
4. **Most geometry failures have a simple explanation.** Many failing series hold several separable volumes (echoes, b-values, dynamic phases), and others differ from a regular volume only by rounding in the stored orientation. "Failed" should not be read as "unusable".
5. **T1 and T2 in the axial plane are the only cells with good patient numbers in both regions.** Coronal is well covered in the abdomen; sagittal and oblique only in the pelvis.
6. **No model has a label for uterus, cervix, ovary or rectum.** Pelvic MRI here is mostly gynaecological, so the pelvic comparison concerns bladder, bowel, bones, muscles and iliac vessels, not the organ the exam was made for.
7. **Some exams are stored more than once.** Six exams of four CMB patients occur as 13 studies with nearly identical series.

## 2. Methods

**Working domain.** Human series without the cadaver collection. Regions come from classifier v0.3. "Non-prostate pelvis" means that prostate is neither the inferred nor a reported focus.

| Group | Series | Studies | Patient ids | Collections |
|---|---:|---:|---:|---:|
| Abdomen | 3,893 | 306 | 247 | 19 |
| Pelvis, non-prostate | 2,888 | 296 | 207 | 20 |
| Pelvis, prostate only reported (tcga_prad) | 129 | 9 | 9 | 1 |
| Chest | 108 | 6 | 5 | 4 |
| Unresolved, abdomen/pelvis/chest candidate | 368 | 31 | 31 | 10 |
| **Primary, without double counting** | **7,373** | **588** | **429** | **29** |
| *Unresolved, no region evidence* | 158 | 14 | 10 | 5 |
| *Secondary: prostate focus* | 22,536 | 1,634 | 1,421 | 11 |
| *Secondary: spine* | 760 | 105 | 54 | 10 |

Only 13 series belong to two primary regions, but 48 patient ids have both abdominal and pelvic series. **The patient, not the series, has to be the sampling unit.** Patient ids are collection-scoped and not verified individuals.

**Rules.** Image type, sequence, Dixon component, fat suppression and contrast come from SeriesDescription, SequenceName and acquisition parameters. All patterns are in [rules.toml](config/rules.toml). Each property has its own column and, where several sources exist, a source column. Unknown stays unknown. The rules run on all series but were reviewed only for the primary and unresolved groups.

**Geometry.** IDC's own checks are used unchanged (spacing within 1%, in-plane drift under 0.1 mm).

**Plane.** The nearest patient axis to the slice normal. Above 20° the series is called oblique and the nearest axis is kept separately. IDC gives orientation only for series that pass all checks. For the others the plane comes from the series name.

**"Conventional, one regular volume"** is the working subset used below. It means: not a localizer, map, projection, subtraction, reformat, diffusion, MRCP, MRA or other special technique; one regular volume, allowing for orientation rounding; at least 8 slices. It is a descriptive subset, not an eligibility rule.

**DICOMweb sample.** ImageType, ScanOptions and slice positions are not in the IDC index. I requested metadata for 270 primary series (cap 300): all slices of 140 failing series, and one slice of 130 others. This returned 13,514 instance records (22 MB) without errors. Eight responses were cut at 400 slices and judged on their complete parts. The sample is stratified, with at most one series per patient in each stratum, so its percentages do not estimate population rates.

### How far the rules can be trusted

| Check | Agreement |
|---|---|
| Plane word in the name equals the measured plane | 3,236 of 3,286 (98.5%) |
| T1 by name has TE ≤ 30 ms; T2 by name has TE ≥ 50 ms (sample) | 53 of 53; 22 of 22 |
| Dixon component equals ImageType, where ImageType names one (sample) | 12 of 12 |
| Fat suppression by name confirmed by ScanOptions (sample) | 38 of 40 |
| Parameter-based weighting equals the name, where both exist | 4,088 of 4,101 (99.7%) |
| **Fat suppression "unknown" although ScanOptions shows it (sample)** | **14 of 46** |

These are consistency checks within metadata, not validation on images. Most plane mismatches are oblique pelvic series close to the category limit.

## 3. Image type and volume organization

![Composition](figures/fig01_series_composition.png)

| Group | All series | Conventional | One regular volume | Several volumes suspected |
|---|---:|---:|---:|---:|
| Abdomen, series | 3,893 | 2,732 | 2,049 | 351 |
| Abdomen, patient ids | 247 | 240 | 213 | 175 |
| Pelvis non-prostate, series | 2,888 | 2,130 | 1,849 | 116 |
| Pelvis non-prostate, patient ids | 207 | 206 | 188 | 50 |

**What the failures are (140 inspected series):**

| IDC failure pattern (primary series) | Sample result | Reading |
|---|---|---|
| Orientation only (454) | 20 of 20 are one regular volume; angles differ by at most 0.0001° | Rounding. Usable with a small tolerance |
| Repeated slice positions (1,103) | 41 of 60 split into regular volumes; 14 more split but have uneven spacing or missing slices; 5 not resolved | Usually several volumes in one series |
| Irregular spacing (566; 516 in eay131) | 23 of 30 have gaps that are whole multiples of the spacing | Probably missing slices. Resampling would not restore them |
| Several orientations (275) | 20 of 20 are radial MRCP, three-plane or similar sets | Not a volume |
| Mixed grid (101) | 10 of 10 are mixed reformats, summaries or localizers | Not one volume |

- **Confirmed:** 4,693 primary series pass all IDC checks.
- **Supported by the sample only:** every other statement about reconstructability. The column `reconstructability` keeps this difference.
- **Dual-echo series:** 221 of the 496 conventional multi-volume series hold in-phase and opposed-phase images together. Splitting would add 19 abdominal and 3 pelvic patient ids who have no regular series, so it matters more for image type than for patient numbers.
- **ImageType DERIVED is not a reason to discard.** 22 of 98 sampled conventional series carry it, including ordinary post-contrast T1 in cptac_ucec.
- **No geometry record** meant a projection in all 12 sampled cases, which fits IDC's documented exclusion rule.

## 4. Acquisition characteristics

All numbers in this section refer to conventional series that form one regular volume.

### Weighting and plane

![Weighting and plane](figures/fig02_weighting_by_plane.png)

- **Abdomen:** T1 is almost always GRE. More than half of the T2 series are single-shot TSE.
- **Pelvis:** T2 is mostly TSE. T1 is a mix of GRE and TSE/SE.
- **Both axial T1 and axial T2:** 167 abdominal and 160 pelvic patient ids.
- **Axial, coronal and sagittal in the same patient:** 12 in the abdomen, 105 in the pelvis.
- **Reformats** are recognized only when named. Software reorientation of an acquisition cannot be seen in this metadata.

### Contrast, fat suppression and Dixon

- **Post-contrast axial T1**, by name: 127 abdominal and 64 pelvic patient ids. Pre- and post-contrast in the same patient: 53 and 7.
- **Contrast state is unknown** for 56% of abdominal and 64% of pelvic series. In a further 11% and 3% an agent is recorded but not whether the series was acquired before or after it.
- **Fat suppression is unknown** for 53% and 64%. The sample shows that "unknown" often hides real fat suppression.
- **Dixon water images:** 28 abdominal and 29 pelvic patient ids. The pelvic ones are nearly all from cptac_ucec. Unlabelled Philips mDIXON series were water images in the sampled cases.
- **Diffusion and ADC** are common but documented by none of the models as training data at scale.

### Resolution and extent

![Resolution](figures/fig04_resolution.png)

| Median (5th to 95th percentile) | Abdomen | Pelvis, non-prostate | Prostate focus | Spine |
|---|---|---|---|---|
| In-plane pixel, mm | 1.04 (0.68–1.64) | 0.78 (0.39–1.25) | 1.50 (0.56–1.50) | 0.55 (0.35–1.06) |
| Slice spacing, mm | 6.0 (2.0–10.4) | 5.0 (1.3–8.0) | 3.5 (1.5–4.5) | 4.8 (3.3–5.5) |
| Slices | 43 (20–120) | 35 (21–121) | 16 (15–60) | 18 (14–51) |

- **Slice spacing over 6 mm:** 43% of abdominal and 15% of pelvic series with known spacing.
- **Spacing depends on the sequence.** In the abdomen, the median is 3 mm for T1 and 7 mm for T2. A T1 versus T2 difference is therefore also a difference between thin 3D and thick 2D acquisition.
- **Axial extent in the head-to-foot direction:** median 240 mm in the abdomen and 194 mm in the pelvis. This is grid size, not proof of organ coverage.

### Scanner and patients

- **Field strength:** 1.5 T dominates: 189 abdominal patient ids against 22 at 3 T; in the pelvis 147 against 32. At 3 T, 24 of the pelvic ids are Philips scans of tcga_cesc. The value 15000 (306 primary series) was read as 1.5 T.
- **Manufacturer, patient ids:** abdomen GE 108, Siemens 78, Philips 25, Toshiba/Canon the rest. Pelvis Siemens 81, GE 70, Philips 37.
- **Sex:** the pelvis is mostly female (139 F, 20 M, 29 other or missing) because of the gynaecological collections. Abdomen: 67 F, 122 M, 24 other or missing.
- **Age** is missing for 23% of abdominal and 49% of pelvic series. No recorded age is below 23 years.

## 5. Sampling feasibility

![Collections](figures/fig03_collections_and_training_sources.png)

**Available patient ids if each collection may contribute at most k:**

| Group | k = 3 | k = 5 | k = 10 | k = 20 | No limit |
|---|---:|---:|---:|---:|---:|
| Abdomen, all | 48 | 67 | 105 | 151 | 213 |
| Abdomen, outside training-source collections | 16 | 20 | 27 | 37 | 45 |
| Pelvis non-prostate, all | 44 | 62 | 95 | 135 | 188 |
| Pelvis non-prostate, outside training-source collections | 19 | 29 | 51 | 81 | 134 |

**Confounding that sampling cannot remove:**

| Characteristic | Tied to |
|---|---|
| Abdomen outside training-source collections | eay131 (28 of 45 patient ids) |
| Pelvic 3 T | tcga_cesc on Philips |
| Pelvic Dixon and thin 3D T1 | cptac_ucec |
| Pelvic oblique T2 | Mainly tcga_cesc (37 of 63 patient ids) |
| Pelvic sex | Tumour type and collection |
| T2 weighting | Thick 2D slices |

**Can be balanced at the same time:** region, T1 versus T2 (axial), and a cap per collection. **Can be balanced within one region only:** coronal (abdomen), sagittal (pelvis), training-source status (pelvis). **Cannot be balanced, only described:** field strength, manufacturer, Dixon, contrast phase, sex and age.

**Duplicates.** Identical origin, orientation, grid, timing and imaging frequency identify:
- 13 studies for 6 exams of 4 patients in cmb_crc and cmb_lca;
- one tcga_kirc exam that appears twice in pseudo_phi_dicom_data under other ids;
- shared series between neck, chest and lumbar spine exams in cmb_mml.

The column `possible_duplicate_study` marks them. The method needs series that pass the geometry checks, so duplicates elsewhere could be missed. This is metadata evidence, not pixel comparison.

## 6. Model applicability

**Hard input requirements** (Step 1):

| Requirement | Consequence for IDC |
|---|---|
| One 3D scalar volume per input, all models | Multi-volume series must be split first. TotalSegmentator would silently use the first volume |
| More than one voxel in every dimension (VIBESegmentator); 2D rejected (TotalSegmentator) | Single images are not usable |
| Orthonormal orientation (MRSegmentator) | Met by all regular series |
| NIfTI input (VIBESegmentator) | Use one common DICOM conversion for all models |

Nothing else found here is a hard exclusion. Plane, sequence, field strength and slice thickness are **not** grounds for ineligibility.

**Shared labels** ([full table](tables/23_label_comparison.csv)):

| Region | All four models | Not shared by all |
|---|---|---|
| Abdomen | Liver, spleen, kidneys, gallbladder, stomach, pancreas, adrenals, duodenum, aorta, vena cava, portal/splenic vein; bowel after merging | – |
| Pelvis | Bladder, sacrum, hips, femurs, gluteal muscles, iliopsoas; iliac vessels (IMPACT-Seg: common iliac only) | Prostate: no MRSegmentator label. No model: uterus, cervix, ovary, rectum |
| Chest | Esophagus, aorta; lungs after merging lobes; heart approximately | – |
| Spine | Vertebrae only with different definitions | Discs: two models. Cord and canal differ |

**Fit with the training data:**

| Property | Frequent in IDC domain | Represented in training | Expected issue |
|---|---|---|---|
| Axial T1 GRE, abdomen | Yes | All four | Closest to training |
| Axial T2, slices over 6 mm | Yes, abdomen | Partly | Small structures; strong interpolation |
| Sagittal | Yes, pelvis | Part of TotalSegmentator and VIBESegmentator data | Known problem for MRSegmentator |
| Coronal and oblique | Yes | Not reported, except in general terms for TotalSegmentator | Open |
| Small field of view | Yes, pelvis | Little documented | Cut organs, missing context |
| Dixon fat images | Few | MRSegmentator | MRSegmentator reports under-segmentation |
| Diffusion, ADC | Yes | Not documented at scale | Robustness question, not a core comparison |
| Large tumours, surgery | Likely (cancer collections) | Less common | Not visible in metadata |

**Training overlap.** A source collection does not mean that a given series was used for training, and no series-level mapping exists. TotalSegmentator MRI and IMPACT-Seg may nevertheless have an advantage in these collections, and agreement between them may be higher. The models also share label lineage, so agreement is not accuracy.

**Prostate-focused MRI: limited value.** Patients are plentiful (1,414), but the axial T2 grid is typically 170 × 170 × 90 mm. Prostate is labelled by three models. Bladder, femurs and hips are shared by all four but are probably cut. 346 patient ids from prostatex supply 91% of the regular conventional series. A small subset could test behaviour under a narrow field of view.

**Spine MRI: limited value.** The vertebral labels differ in definition, discs have labels in two models only, and sagittal scans are a median of 77 mm wide. Usable patients are few (48). Vertebral bodies could be compared descriptively after harmonization.

## 7. Recommendations for cohort design

### Candidate target populations

| Population | Patient ids with a regular conventional series | Suggested role |
|---|---:|---|
| Abdomen | 213 | Core |
| Pelvis, non-prostate | 188 | Core |
| Unresolved, abdomen/pelvis/chest candidate | 24 | Reserve, after image check |
| Prostate focus | 1,414 | Optional small subset |
| Spine | 48 | Optional, descriptive |
| Chest | 4 | Case description only |

Groups overlap at patient level. Of the 24 unresolved patient ids, 13 are in neither core group.

### Suggested use of each characteristic

| Use | Characteristics |
|---|---|
| **Eligibility** | Human; conventional anatomical image; one regular volume, or one that can be split reproducibly; no missing slices; one copy per exam |
| **Stratification** | Region; T1 versus T2 |
| **Balancing** | Cap per collection; training-source status; plane within region; slice spacing |
| **Description** | Field strength, manufacturer, Dixon component, contrast, fat suppression, sex, age, evidence type of the region |

## 8. Decisions needed before cohort selection

| # | Question | Suggestion |
|---|---|---|
| 1 | Should chest remain a primary population? | No; report it as not represented in IDC human MRI |
| 2 | Is the pelvic comparison acceptable without labels for the gynaecological organs and rectum? | Yes, with the structures named in advance |
| 3 | How should training-source collections be handled? | Keep them, balance where possible and report results separately. Excluding them leaves 45 abdominal patient ids |
| 4 | May multi-volume series be split, and which volume is used? | Use regular series first; split only dual-echo GRE where needed |
| 5 | Are diffusion, ADC, subtraction, Dixon fat and MRCP in scope? | Not in the core cohort; a separate small robustness set if wanted |
| 6 | One series per patient, or paired T1 and T2? | Paired axial T1 and T2; it controls for the patient. Available for 167 abdominal and 160 pelvic patient ids, but only 22 abdominal ones are outside training-source collections |
| 7 | Include a prostate subset? | Optional and small |

**No decision needed, but a rule to fix:** keep one copy of each duplicated exam, and exclude series with gaps.

## 9. Uncertainties that can wait for quality control of selected cases

- Actual organ coverage and cut organs.
- Anatomy of qin_sarcoma, which supplies 96 of the 108 chest series.
- The 145 primary series whose region rests only on a constant tag. Without them the abdomen keeps 206 of 213 patient ids and the pelvis 187 of 188.
- Unresolved anatomy of selected cases.
- True contrast phase, fat suppression and Dixon component (ScanOptions and ImageType can be read for selected cases).
- Slices missing at the edges of eay131 volumes that pass the checks, which metadata cannot show.
- Unnamed reformats, artefacts, tumour burden and surgery.

## 10. Limitations

- Image content rests on free-text names. An unusual name can be misread, and an unnamed reformat or projection stays hidden.
- Rules and checks come from the same analyst and the same data.
- The explanation of geometry failures comes from 140 series. Only one series of the irregular-spacing sample is from outside eay131.
- Index parameters are one value per series.
- Secondary groups were characterized with rules that were not reviewed for them.
- Patient ids can hide the same person in two collections.

## 11. Files

| File | Content |
|---|---|
| [idc_mri_integrated_characterization.parquet](idc_mri_integrated_characterization.parquet) | One row per series, all 127,798, keyed by SeriesInstanceUID. `domain_tier` and the `dom_` columns select the groups |
| [tables/](tables/) | 24 summary tables and joint distributions, plus two lists of possible duplicates |
| [human_summary_tables/](human_summary_tables/) | The two human region and focus tables, identical to those in the review zip |
| [config/](config/) | Rule patterns and the label comparison |
| [dicomweb/](dicomweb/) | Request log, returned metadata and analysis of the sample |
| [figures/](figures/) | Four figures, PNG and SVG |
| [scripts/](scripts/) | 00 to 06, and the rule tests |

**Reproduce:** run `test_rules.py`, then scripts 00, 01, 04, 03, 05 and 06 with `.venvs/cohortchar-idc25/Scripts/python.exe -I -B`. Script 02 made the DICOMweb sample and refuses to run again. Two full runs gave byte-identical files.

**Parquet SHA-256:** `42ee48b9e3733293c25f574792c80584658c1d30ec9a9f2338ce2a7ec78537bd`
