# Cohort design proposal (Step 4)

**Purpose:** a patient-level design for comparing TotalSegmentator MRI, MRSegmentator, VIBESegmentator and IMPACT-Seg on IDC MRI.
**Inputs:** Step 1 model report, anatomical classifier v0.3, integrated characterization (Step 3), IDC v25.
**Status:** design C approved. Section 6 is replaced by the [frozen protocol](protocol/selection_and_qc_protocol.md). This proposal was written before any cohort was drawn.

## 1. Recommendation

**Design C, hybrid: 44 patients, 64 volumes, 256 model runs.**

| Region | Acquisition | Patients | Volumes | From training-source collections | From other collections |
|---|---|---:|---:|---:|---:|
| Abdomen | Axial T1 + T2, same study | 10 | 20 | 5 | 5 |
| Abdomen | Coronal T1 | 6 | 6 | 3 | 3 |
| Abdomen | Coronal T2 | 6 | 6 | 3 | 3 |
| Pelvis, non-prostate | Axial T1 + T2, same study | 10 | 20 | 5 | 5 |
| Pelvis, non-prostate | Sagittal T1 | 6 | 6 | 3 | 3 |
| Pelvis, non-prostate | Sagittal T2 | 6 | 6 | 3 | 3 |
| **Total** | | **44** | **64** | **22** | **22** |

Each patient appears in one row only. No collection contributes more than 5 patients.

**Why this design**
- It gives T1 versus T2 within the same patient (20 pairs) and still includes 24 independent non-axial cases.
- It keeps half of each region outside the TotalSegmentator training-source collections. This is the hardest requirement in the abdomen.
- It tolerates quality control losses: with 30% of patients failing, 98% of simulated selections still filled every row.

**Why this size.** It is a feasibility and workload choice, not a power calculation. At equal provenance, 48 patients with 72 volumes perform about as well (97%). At 56 patients the value drops to 67%, and at 64 to 16% ([table 13](tables/13_hybrid_size_and_provenance_tradeoffs.csv)).

## 2. Candidate sampling frame

| Step | Series | Studies | Patient ids | Collections |
|---|---:|---:|---:|---:|
| All IDC MRI | 127,798 | 16,858 | 8,264 | 72 |
| Human, no cadavers | 124,177 | 15,537 | 7,805 | 58 |
| Abdomen or non-prostate pelvis, classified or unresolved candidate | 7,105 | 577 | 420 | 27 |
| Not localizer, projection, subtraction, map, reformat, calibration | 5,669 | 570 | 417 | 27 |
| Not diffusion, MRCP, MRA, MRE, flow or single image | 5,085 | 562 | 417 | 27 |
| Not Dixon fat | 5,050 | 562 | 417 | 27 |
| One volume, presumed recoverable or presumed splittable | 4,512 | 547 | 406 | 27 |
| At least 8 slices | 4,470 | 546 | 405 | 27 |
| One copy per suspected duplicate examination | **4,382** | **536** | **403** | **26** |

The frame divides into three tiers:

| Tier | Series | Patient ids | Meaning |
|---|---:|---:|---|
| **Primary** | 3,362 | 356 | T1 or T2, known plane, one volume, region supported by evidence. 203 patient ids have abdominal and 175 pelvic series; 22 have both |
| of these, strict geometry pass | 3,099 | 340 | Passes all IDC checks |
| of these, presumed recoverable | 263 | 73 | Fails only exact orientation identity. 20 of 20 inspected examples were regular |
| **Conditional** | 564 | 147 | Usable only after a specific check. Adds 28 patients without a primary series |
| **Fallback** | 456 | 227 | Several volumes suspected; needs splitting. Adds 34 patients without a primary series |

**Suitability is presumed from metadata in all tiers.** Only quality control of selected cases can confirm it.

### Why a series is conditional

| Reason | Series | Patient ids |
|---|---:|---:|
| Weighting not T1 or T2, mostly bSSFP (T2/T1) | 214 | 115 |
| Region unresolved | 154 | 21 |
| Region rests on a constant collection tag only | 107 | 12 |
| Plane unknown | 75 | 20 |
| Hip or thigh focus | 34 | 9 |
| Pelvic examination in a prostate cancer collection (cmb_pca) | 11 | 1 |
| Series spans abdomen and pelvis | 7 | 2 |
| Several Dixon components named in one regular volume | 2 | 1 |

A series can have several reasons. Unknown contrast or fat suppression is not a reason.

### Duplicates

- **Rule:** two studies are treated as one examination when matching series cover at least half of the smaller study, and either 3 or more series match or both studies share patient id and date.
- **Effect:** 8 examinations were affected. One copy of each was kept; 88 series in 10 studies were removed.
- **Across collections:** two pseudo_phi_dicom_data ids match one tcga_kirc patient. The three ids count as one patient, and the tcga_kirc copy is kept.
- **Limits:** this is suspicion from identifiers and geometry, not proof of identical images. Overlap that leaves no such trace stays undetected. One study per patient prevents repeat counting within a patient id.

## 3. What is feasible

### Joint availability (primary tier, patients)

| Acquisition | Source collections | Other collections | Other, at most 5 per collection |
|---|---:|---:|---:|
| Abdomen axial T1 / T2 | 145 / 146 | 37 / 28 | 20 / 18 |
| Abdomen coronal T1 / T2 | 99 / 129 | 16 / 16 | 11 / 14 |
| Abdomen sagittal T1 / T2 | 3 / 7 | 0 / 2 | 0 / 2 |
| Pelvis axial T1 / T2 | 38 / 37 | 127 / 118 | 27 / 27 |
| Pelvis sagittal T1 / T2 | 20 / 28 | 59 / 125 | 22 / 27 |
| Pelvis coronal T1 / T2 | 10 / 12 | 32 / 84 | 11 / 22 |
| Pelvis oblique T1 / T2 | 3 / 4 | 14 / 59 | 14 / 20 |

Abdominal sagittal and oblique imaging cannot support a row. Pelvic coronal and oblique imaging could, but each extra plane would thin out the others. They are left out of the main design.

### Pairing

| Pair | Same patient | Same study | Same study and at least 80% shared head-to-foot extent | Of these, other collections |
|---|---:|---:|---:|---:|
| Abdomen axial T1 + T2 | 157 | 157 | **148** | 22 |
| Pelvis axial T1 + T2 | 150 | 149 | **115** | 86 |
| Abdomen coronal T1 + T2 | 88 | 87 | 83 | 6 |
| Pelvis sagittal T1 + T2 | 78 | 76 | 73 | 54 |

- A pair needs the same StudyInstanceUID and the 80% overlap. The overlap can be computed only when both series pass the strict geometry checks. Most of the pelvic loss comes from this.
- In cc_tumor_heterogeneity one examination is often split over several study identifiers. Such cases are not counted as same-study pairs.

### Collection cap (exact maximum, each patient used once)

| Cap per collection | Max. patients | Max. from other collections | Of these, abdomen alone | Max. with equal regions and equal provenance |
|---:|---:|---:|---:|---:|
| 3 | 62 | 25 | 16 | 48 |
| 4 | 78 | 31 | 18 | 60 |
| **5** | **92** | **37** | **20** | **72** |
| 8 | 131 | 54 | 25 | 100 |
| 10 | 153 | 62 | 27 | 108 |
| None | 356 | 170 | 45 | 168 |

Raising the cap mostly adds patients from a few large collections. In the abdomen it adds mainly eay131. Cap 3 is the lowest at which design C is feasible; cap 5 leaves room for replacements.

## 4. The three designs

| | A. Single series | B. Same-study pairs | **C. Hybrid** |
|---|---:|---:|---:|
| Patients | 48 | 32 | **44** |
| Volumes | 48 | 64 | **64** |
| Same-study T1/T2 pairs | 0 | 32 | **20** |
| Axial / non-axial volumes | 24 / 24 | 40 / 24 | **40 / 24** |
| Patients from source / other collections | 24 / 24 | 17 / 15 | **22 / 22** |
| Collections (simulated median) | 23 | 22 | **22** |
| Collection cap / largest contribution (median) | 5 / 3 | 5 / 3 | **5 / 4** |
| Model runs | 192 | 256 | **256** |
| All rows filled at 30% / 40% patient failure | 97% / 90% | 99% / 96% | **98% / 91%** |

**Allocation of A:** 6 patients in each of 8 rows: abdomen axial T1, axial T2, coronal T1, coronal T2; pelvis axial T1, axial T2, sagittal T1, sagittal T2. Each row has 3 from source and 3 from other collections.

**Allocation of B:** 10 axial pairs per region (5 source, 5 other), 6 abdominal coronal pairs (4 source, 2 other) and 6 pelvic sagittal pairs (3 and 3).

| | Supports | Weakness |
|---|---|---|
| **A** | Model comparison on the most independent patients; simple analysis | T1 versus T2 compares different patients, collections and slice thickness |
| **B** | T1 versus T2 within patients in every plane | Fewest patients. Coronal pairs outside source collections exist for 6 patients only |
| **C** | Model comparison; T1 versus T2 within patients (axial); axial versus non-axial between patients | Two components; volumes from one patient are not independent. Non-axial T1 versus T2 compares different patients |

**What none of them supports:** statistical claims about single rows of 6 patients, effects of vendor, field strength, contrast or Dixon component, a causal effect of training exposure, or accuracy estimates for all IDC MRI.

**Precision, not power.** The table gives the half-width of a 95% confidence interval for the mean difference between two models, in standard deviations of that difference. One value per patient is assumed.

| Patients | 6 | 10 | 20 | 22 | 32 | 44 | 48 |
|---|---:|---:|---:|---:|---:|---:|---:|
| Half-width (SD) | 1.05 | 0.72 | 0.47 | 0.44 | 0.36 | 0.30 | 0.29 |

A structure that is missing in many fields of view will have fewer patients and wider intervals.

### Expected acquisition mix in design C

These characteristics are not controlled. Values are expected shares of volumes over simulated selections.

| Characteristic | Abdomen | Pelvis |
|---|---|---|
| Field strength 1.5 T / 3 T | 84% / 15% | 74% / 20% |
| Slice spacing ≤4 / 4–6 / >6 mm (rest unknown) | 36 / 18 / 45% | 18 / 44 / 32% |
| Post-contrast / pre-contrast by name | 33% / 10% | 14% / 2% |
| Contrast state unknown | 53% | 80% |
| Fat-suppressed or water image by name | 43% | 29% |
| Dixon water, in-phase or opposed-phase by name | 11% | 2% |
| Strict geometry pass | 99% | 93% |

Pre- and post-contrast and fat-suppressed images are therefore expected without a quota. Dixon images will be few.

### Balanced, not proportional

| Share of patients | Frame | Design C |
|---|---:|---:|
| Abdomen, source collections | 78% | 50% |
| Pelvis, source collections | 24% | 50% |
| Abdomen, any coronal T1 / T2 | 57% / 71% | 27% / 27% |
| Pelvis, any sagittal T1 / T2 | 45% / 87% | 27% / 27% |

Frame patients usually have several acquisitions, so the last two rows are not like-for-like shares. Design means describe this designed cohort. They are not IDC averages.

## 5. Selection method

1. **Freeze.** Record the SHA-256 of the frame, configuration and scripts. Fix a new seed before the draw and run the draw once.
2. **Patient order.** Shuffle patients within each collection and number them. All patients numbered 1 come first, then all numbered 2, and so on. Collections are shuffled within each number.
3. **Accept patients in this order** if the collection is below its cap of 5 and all rows can still be filled. A patient who fits several rows takes a free one at random. Accepted patients may move to another row they fit, so that scarce rows are not blocked. Stop when all rows are full.
4. **Study.** Choose one study at random among those that fit the row.
5. **Series.** Group the suitable series by contrast state, fat suppression and Dixon component. Choose one group at random, then one series within it. This prevents long dynamic series lists from dominating. For pairs, choose the T1 first, then the T2 among the series in the same study with at least 80% overlap.

Trying [plain random order](tables/14_selection_order_comparison.csv) instead gave a median of 16 collections rather than 22, with more patients from eay131 and tcga_cesc.

**Provenance.** Documented and inferred source collections are treated alike and labelled separately. Provenance is a property of the collection. It shows neither that a case was used in training nor that other cases are independent, and it covers only TotalSegmentator MRI and, through it, IMPACT-Seg.

**Inclusion probabilities.** They are unequal by design. In 5,000 simulated draws of C they range from 0.02 to 1.00, with a median of 0.07 over 329 eligible patients. Nine patients from very small collections are selected almost always (0.95 or more). Probabilities are saved per patient. Weighted estimates are possible but would be unstable, so I do not recommend them as a main result.

**Reserves.** The same order continues after the cohort is full. Every unselected eligible patient is therefore a ranked reserve for the rows they fit. If a case fails, use in this order:
1. Another suitable series of the same study and row. A pair must remain a valid pair.
2. Another study of the same patient and row.
3. The next patient for the same row and provenance, within the cap.
4. A conditional candidate for the same row, after its specific check.
5. A patient from the other provenance group, reported as a deviation.
6. A split multi-volume series, with the splitting documented.
7. Leave the place empty and report it.

Every replacement is logged with its reason before any model result is seen.

## 6. Quality control of selected cases

Quality control uses DICOM headers and images only. **It is completed and locked before inference. Poor segmentation or model disagreement is never a reason to replace a case.**

| Check | Pass | If it fails |
|---|---|---|
| **Region** | Images show the assigned region | Move to the correct region if that row has a free place; otherwise replace |
| **Organ coverage, abdomen** | At least 4 of liver, spleen, kidneys, pancreas, stomach, gallbladder, aorta are visible, and the liver or a kidney is at least half covered | Replace. Organs removed by surgery count as covered |
| **Organ coverage, pelvis axial** | Bladder and sacrum visible; at least one hip bone at least half covered | Replace |
| **Organ coverage, pelvis sagittal** | Bladder and sacrum visible | Replace |
| **Prostate** | Not a dedicated prostate protocol | Replace |
| **Identity** | UIDs match the frame; one study per patient | Correct the download, then re-check |
| **Duplicates** | No identical pixel data between selected cases (hash after decoding) | Keep the first case, replace the other |
| **Geometry** | One volume after conversion; orientation differences at most 0.01°; slice spacing within 1%; the NIfTI matches DICOM position, spacing and orientation | One documented correction attempt; otherwise replace |
| **Missing slices** | No internal gap. Slice count equals the index. Instance numbers suggest no missing end slices | Internal gap: replace. Possible missing ends: keep if coverage passes, and record |
| **Acquisition** | Weighting and plane agree with headers and images. Not diffusion, subtraction, fat-only, MRCP or projection | Move to the correct row if free; otherwise replace |
| **Pair** | Same study, at least 80% overlap, no obvious patient shift | Choose another pair; otherwise replace |
| **Artefacts** | Organ borders readable in most of the region | Replace only if most core structures are unreadable to a human; otherwise keep and grade |
| **Model input** | 3D, one channel, more than one voxel in each direction, orthonormal orientation, finite values | One documented correction that is identical for all models; otherwise replace |

- **The numeric limits are proposals** and should be fixed before the draw.
- **Contrast, fat suppression and Dixon component** are read from headers and images and recorded. A changed value does not exclude a case.
- **Weak anatomy:** conditional candidates enter only as reserves and need a positive region check.
- **qin_sarcoma:** it has no abdominal or pelvic candidates, so its uncertainty does not affect this cohort.
- **Tumours, surgery and implants** are recorded, not excluded.

## 7. Structures for comparison

| Group | Abdomen | Pelvis |
|---|---|---|
| **Directly comparable** | Liver, spleen, kidneys, stomach, gallbladder, pancreas, duodenum, vena cava, adrenals, portal/splenic vein | Bladder, sacrum, hip bones, gluteal muscles, iliopsoas, femurs |
| **After a fixed rule** | Aorta; bowel | Iliac vessels; bowel |
| **Not comparable** | – | Uterus, cervix, ovary, rectum: no labels in any model |

**To resolve before evaluation:**
- **Bowel:** VIBESegmentator has one label. Merge small bowel and colon for the other three. Check which model counts the rectum as colon.
- **Aorta:** VIBESegmentator includes the wall, so a systematic boundary difference is expected.
- **Iliac vessels:** IMPACT-Seg names only the common iliac vessels. Compare only that part, or leave them out.
- **Partly visible structures:** femurs and gluteal muscles are usually cut. Sagittal pelvic volumes have a median width of about 145 mm, so bladder, sacrum and bowel are the realistic targets there.
- **Small structures:** adrenals, gallbladder, duodenum and portal/splenic vein are unreliable at spacing above 6 mm. Report them separately.

## 8. Limitations

- Nothing is confirmed on images. Region, plane, weighting and duplicates come from metadata.
- The cohort comes from cancer collections of adults, mostly at 1.5 T.
- Abdominal patients outside source collections come from 7 collections, with eay131 the largest. Provenance and collection cannot be separated.
- T1 versus T2 in the same patient still differs in slice thickness, 2D or 3D acquisition and contrast.
- The four models share label lineage. Agreement between them is not accuracy.
- The failure simulation assumes that patients fail independently. Failures grouped in one collection would cost more.

## 9. Decisions needed

| # | Question | Proposal |
|---|---|---|
| 1 | Approve design C with 44 patients and 64 volumes? | Yes |
| 2 | Accept equal provenance in both regions, although the abdomen is 78% source in the frame? | Yes; report both groups separately |
| 3 | Accept the spread over collections, which makes nine patients near-certain selections? | Yes; diversity is the aim |
| 4 | Accept the quality control limits in section 6? | Yes, or amend before the draw |
| 5 | **What will the segmentations be judged against?** IDC has no expert reference for these cases. Options are agreement only, blinded expert rating, or expert correction of a subset | Decide before the draw. Agreement alone cannot show which model is better |
| 6 | Who performs the anatomical check, and can it be blinded to model output? | One trained reader, before inference |

Question 5 does not change the frame, but it decides whether 64 volumes are affordable for readers.

## 10. Files

| File | Content |
|---|---|
| [candidate_sampling_frame.parquet](candidate_sampling_frame.parquet) | 4,382 candidate series with tier, reasons, geometry class, provenance and duplicate groups |
| [tables/](tables/) | 01–03 eligibility; 04–06 feasibility; 07–08 designs; 09–15 simulation and trade-offs; all valid T1/T2 pairs; inclusion probability per patient |
| [config/design.toml](config/design.toml) | Eligibility settings, quotas and cap |
| [scripts/](scripts/) | `01` frame, `02` feasibility, `03` designs, `04` trade-offs and checks; `flow.py` exact assignment; `selection.py` proposed algorithm |

**Reproduce:** run scripts 01 to 04 in order with `.venvs/cohortchar-idc25/Scripts/python.exe -I -B`. A second full run gave byte-identical files.

**Frame SHA-256:** `45c549a18516f9b2bed48fbdde0851359bf87822ffa9c030d4d2ca072d38f49c`
