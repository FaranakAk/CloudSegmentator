# Metadata interpretation audit: results (Step 2B.1c)

ChatGPT-6.2 interpreted 150 metadata combinations without seeing our classification. This report compares both interpretations and checks every region disagreement against the full metadata.

**This is not an accuracy estimate.** No image was viewed. The cases were chosen to be difficult, so no percentage here applies to IDC as a whole. The classifier has not been changed.

## 1. Main results

1. **All 150 assessments are complete and valid.** Regions match in 122 cases, and both sides leave 8 cases undecided. The other 20 differ.
2. **Only 2 disagreements name entirely different regions.** 16 are differences about whether the metadata allow a decision.
3. **Six of the 20 disagreements point to a plausible classifier weakness.** Six are legitimate differences, and eight reviewer conclusions are not supported by the wider metadata.
4. **The weaknesses affect few series but are partly systematic.** Four patterns cover 117 series from 7 patient identifiers.
5. **The main collection corrections hold.** This includes TSPINE in breast trials and the reused exam name in qin_sarcoma.
6. **Agreement can hide a shared error.** Case 079 was classified as abdomen by both, but its exam code probably means pelvis.

## 2. Completeness and validity

| Check | Result |
|---|---|
| Cases answered once | 150 of 150 |
| Invalid values, unknown ids, inconsistent status | 0 |
| Answers changed or corrected by us | 0 |
| Determined / not determinable | 136 / 14 |
| Certainty high / medium / low | 85 / 51 / 14 |

- **Session, as reported:** ChatGPT-6.2, high thinking effort, Temporary Chat, 14 December 2026, no web browsing. Python was used for CSV output only.
- **Disclosed inconsistency:** the reviewer marked different spinal levels as a contradiction in case 015 but not in case 127. This does not affect regions.

## 3. Region agreement

| Result | Cases |
|---|---:|
| Same regions | 122 |
| Both undecided | 8 |
| No shared region | 2 |
| Reviewer names one region more | 1 |
| Reviewer names one region fewer | 1 |
| Classifier infers, reviewer abstains | 6 |
| Classifier unresolved, reviewer decides | 10 |

**All 85 high-certainty answers match the classifier.** Every disagreement has medium or low certainty.

**Abstentions (14):** 8 are shared. In the other 6, the reviewer listed the classifier's region as possible. One shared case is confirmed as truly mixed: series labelled only "MR" in eay131 (case 149) carry annotations in the abdomen, head, spine and pelvis.

**Cases resolved by the reviewer (10):**

| Reviewer's basis | Cases | Assessment |
|---|---:|---|
| Tumour-organ tag or cancer type | 5 | Not supported |
| Polish exams with "JB": abbreviation read in 147; cancer type and respiratory triggering used in 096 | 2 | Region plausible; gap in our rules |
| Exam name preferred over the tag | 2 | Supported by other series of the same study |
| The word "upper" in the series name | 1 | Legitimate difference |

## 4. Agreement by group

| Evidence type | Cases | Same or both undecided | Differ |
|---|---:|---:|---:|
| Tag and study agree | 37 | 36 | 1 |
| Study text only | 31 | 28 | 3 |
| Collection protocol | 23 | 22 | 1 |
| Unresolved | 18 | 8 | 10 |
| Tag only | 12 | 10 | 2 |
| Constant tag only | 9 | 8 | 1 |
| Series text, corroborated | 9 | 7 | 2 |
| Series text over the other fields | 9 | 9 | 0 |
| Tag and study, partial overlap | 2 | 2 | 0 |

| Classifier region | Cases | Same | Differ |
|---|---:|---:|---:|
| Pelvis | 25 | 24 | 1 |
| Abdomen | 24 | 23 | 1 |
| Breast | 23 | 23 | 0 |
| Head | 11 | 10 | 1 |
| Lower limb | 11 | 10 | 1 |
| Spine | 9 | 9 | 0 |
| Upper limb | 9 | 8 | 1 |
| Pelvis and lower limb (hip) | 7 | 7 | 0 |
| Chest | 5 | 3 | 2 |
| **Abdomen and pelvis** | **3** | **0** | **3** |
| Head and neck | 2 | 2 | 0 |
| Limb, not specified | 2 | 2 | 0 |
| Neck and chest | 1 | 1 | 0 |

**Collections:** differences are spread over 15 of 53 collections, with at most two in each. eay131 (10 cases), soft_tissue_sarcoma (9), qin_sarcoma (8), tcga_kirc (6), and tcga_kirp (4) have two each.

**Applied rules:** all six cases of the "several regions in study" rule differ, because the reviewer used tumour site or sequence hints where our rule abstains. Full tables: [comparison_results/](comparison_results/).

## 5. Assessment of the 20 disagreements

These are my judgements, made with more information than the reviewer had: other series of the same study, grid extents and existing annotations. I also wrote the classifier, so they need a second look. Details per case: [disagreement_assessment.csv](analysis/disagreement_assessment.csv).

### Plausible classifier weaknesses (6)

| Pattern | Cases | Series affected | Evidence |
|---|---|---:|---|
| **Polish "JB" not recognised** (abdominal cavity) | 096, 147 | 37, from 2 patient ids; unresolved | Breath-hold series, grids 380 to 460 mm wide, abdominal annotations on 6 series |
| **Tag ABDOMENPELVIS read as "both regions"** | 066 | 38, from 2 patient ids | Both studies contain other series marked PELVIS or ABD, so the tag describes the exam |
| **Coded exam names** "he/37280" and "pe/6516" | 128 | 23, from 2 patient ids; now abdomen | The sister exam "ab/5589" has series named "abd", and "pe/6516" has a "pelvis scout" |
| **Other series of the study not used** when tag and exam conflict | 039, 092 | 19 and 1, from 2 patient ids; unresolved | An MRCP series in one study; eight spine-tagged series in the other |

For "ABDOMENPELVIS", the result contradicts our own principle: an exam covering two regions does not show that each series does. It is the only pattern here where the classifier claims too much for every affected series.

### Legitimate differences (6)

- **Thorax exam in a sarcoma collection** (037, 040): chest wall or shoulder cannot be separated from metadata.
- **"LIVER-PELVIS" as a protocol label** (070, 080): one or both regions are possible.
- **Kidney patient with a pelvic exam** (086): localizers for both abdomen and pelvis exist. The series is already marked as mixed.
- **"Upper" in an abdomen and pelvis exam** (029): probably the abdominal part, but not documented.

### Reviewer conclusions not supported (8)

- **Tumour organ used as imaged region** (036, 073, 081, 100, 135): the tag is the same for every tagged series of the collection, or only the cancer type was used.
- **"SPINE^CTL" in upenn_gbm read as spine** (101): this series has a brain tumour annotation, and other series with the same exam name include axial FLAIR with brain annotations.
- **qin_sarcoma exam name used as anatomy** (027, 093): see section 6.

"Not supported" does not mean careless. In most of these cases, the reviewer could not see the information that decides the question.

## 6. Areas of special interest

### Collection-specific corrections

| Correction | Cases | Same | Comment |
|---|---:|---:|---|
| TSPINE in breast trials | 6 | 6 | All with high certainty |
| ea1141, ispy1, prostate biopsy and upenn CSPINE corrections | 8 | 8 | Includes cases 090, 137 and 050, where the original text names another region |
| Sarcoma exam name in qin_sarcoma | 7 | 5 | See below |
| Spine exam name in upenn_gbm | 1 | 0 | Annotation supports the classifier |

This shows that another reader finds these rules reasonable when given the collection documentation. It is not independent proof, because I also wrote the short protocol summary that the reviewer used.

### qin_sarcoma

**The exam name does not describe the anatomy.** "Sarcoma Hip" occurs with eight different tags, from chest to calf. In 8 of 15 patients, the exam name changes between visits while the tag stays the same ([table](analysis/qin_sarcoma_tag_and_exam_by_patient.csv)).

**The reviewer was inconsistent here.** It ignored "Sarcoma Hip" for the tags calf, thigh, elbow and chest, but used it for LOWERLIMB (027). It abstained for shoulder with "Sarcoma Knee" (093).

**The tag itself remains unverified.** It may have been assigned once per patient, which would make it stable without being right. The collection's documented tumour sites match the tags and may come from the same source. The reviewer's agreement is therefore not independent support. The rule should stay, but this collection has priority for image checks.

### Constant-tag assignments

Eight of nine cases match, but **agreement means little here**. With no other evidence, both sides can only repeat the tag.

- Case 128 is probably head, not abdomen.
- Case 079 ("pe/6516") is probably pelvis, or a mixed exam, although both chose abdomen.
- Five further cases (036, 073, 081, 100 and 086) show why these tags should not decide between regions.

This supports keeping constant-tag series as a separate weak type.

### Abdomen and non-prostate pelvis

- **Abdomen:** all 16 cases selected for this category match.
- **Pelvis:** 13 of 14 match; the exception is the mixed exam in case 086.
- **The weak point is the boundary between the two.** Of the 20 disagreements, 10 concern exams or tags that name both regions, or a pelvic exam in a kidney patient.

### Rare regions

| Region | Cases | Same | Remaining problem |
|---|---:|---:|---|
| Spine | 9 | 9 | None found |
| Lower limb | 9 | 9 | 87% of series come from qin_sarcoma, but only 10 of 65 patient ids |
| Upper limb | 8 | 7 | 78% of series from 2 patient ids in qin_sarcoma |
| Chest | 5 | 3 | Only 5 patient ids; at most one has a plain chest exam |
| Neck | 3 | 3 | Only 2 patient ids |

The table counts cases selected for the rare-region category. Case 115 matched as chest because of the name "tirm_cor_chest", but it belongs to a breast exam and is a single series.

## 7. Imaging focus

| Result | Cases |
|---|---:|
| Neither names a focus | 73 |
| Same focus | 49 |
| Only the reviewer names one | 23 |
| Only the classifier names one | 5 |
| Different focus | 0 |

The 23 reviewer-only cases have clear causes:

- **Tumour-organ tag, 15 cases:** we keep this value as *reported* focus and do not adopt it. This is a difference in definition, not an error.
- **Vestibular schwannoma, 4 cases:** the reviewer inferred the inner ear from the collection protocol. We infer only the head. Both are defensible.
- **Spinal levels "C1_T6", 1 case (133):** explicitly written, but our rules miss it. This is a small gap in focus only; the region is right.
- **Follow from the region disagreement, 3 cases** (027, 092, 128).

**Practical consequence:** "pelvis without prostate focus" still contains 129 tcga_prad series from 9 patient identifiers that are tagged PROSTATE. Use the reported focus as well when selecting non-prostate pelvis.

## 8. Implications for model-relevant populations

Human, non-cadaver series:

| Population | Series | Patient ids | Audit implication |
|---|---:|---:|---|
| Abdomen | 3,917 | 246 | Usable. JB would add 37 series and 2 patient ids. Constant-tag series (153) should stay separate |
| Pelvis, not prostate | 2,926 | 207 | Usable after also excluding prostate tags. 88 series carry the mixed-study caution |
| Abdomen and pelvis together | 51 | 6 | Do not use as evidence of combined coverage |
| Spine | 760 | 54 | No problem found |
| Lower limb | 1,777 | 65 | Select by patient and collection, not by series |
| Upper limb | 303 | 10 | Few patients; check images individually |
| Chest | 108 | 5 | Too few for a reliable group |
| Neck | 17 | 2 | Too few for a reliable group |

Chest and neck are covered by several of the models but barely exist in this population. The audit does not change that.

**Possible duplicates.** pseudo_phi_dicom_data contains metadata and grid extents that match a tcga_kirc exam, and some exams appear twice within the collection. This needs a check of the files before both could enter a cohort. It also shows an inconsistency: an identical "ABDOMEN/PELVIS" entry is unresolved in tcga_kirc but abdomen in pseudo_phi_dicom_data.

## 9. Recommended corrections (none applied)

| # | Change | Series | Effect | Support |
|---|---|---:|---|---|
| 1 | Add "JB" as a Polish term for abdomen | 37 | Unresolved becomes abdomen | Strong. A Polish speaker should confirm the abbreviation |
| 2 | Treat the tag ABDOMENPELVIS as exam scope when series text names no region | 38 | Both regions becomes unresolved, with both as candidates | Strong within the two studies |
| 3 | Do not use the constant tag for exams "pe/6516" and "he/37280" | 23 | Abdomen becomes unresolved, with candidates | Moderate. The codes are not documented |

Together they would change 98 series (0.08%). Numbers 2 and 3 make the classifier more cautious.

**Not recommended:**

- **Choosing a region from the tumour organ** to resolve exams that name two regions.
- **Using the hip or knee exam names in qin_sarcoma,** or removing the upenn_gbm and TSPINE corrections.
- **A general rule that uses other series of the study.** It would help in cases 039 and 092. However, a version based on sibling tags would also set 21 coronal cptac_ucec series to pelvis. Their grids are 420 to 450 mm long, so they may cover both regions.
- **Inferring regions from sequence names** such as FLAIR or respiratory triggering.

## 10. Limitations

- One language model, one session. Repeatability was not measured.
- The reviewer may know these public collections, and it used our taxonomy and context summaries.
- Most groups have fewer than 20 cases. Absence of disagreement does not show absence of errors.
- The follow-up checks were directed at disagreements. Agreeing cases were reviewed less thoroughly, although case 079 shows that they can be wrong too.
- Annotations and grid extents support an interpretation but do not verify it.

## 11. Reproduction

From this folder, with `../../.venvs/cohortchar-idc25/Scripts/python.exe -I`:

1. `scripts/02_compare_assessments.py` writes [comparison_results/](comparison_results/), including SHA-256 values of all returned files.
2. `scripts/03_followup_checks.py` writes [analysis/](analysis/). The case judgements are listed in the script.

The classification file is unchanged: SHA-256 `eeb65675f41cbe2e5caa7d6f46b55450690f4e7b4233b67445c264e81378845d`.
