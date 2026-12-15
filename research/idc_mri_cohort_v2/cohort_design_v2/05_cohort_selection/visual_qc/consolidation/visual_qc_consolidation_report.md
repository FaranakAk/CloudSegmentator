# Visual QC consolidation of the AI-assisted screening

**Status:** for researcher review. No case has been replaced. The active cohort is unchanged and not locked. No inference has been run and nothing is committed.

**Nature of the evidence.** One AI reviewer (ChatGPT, Temporary Chat) looked at the slice sheets without knowing the intended region, collection or provenance. Its answers are screening evidence. They are not expert anatomical validation and not QC decisions. The screening categories below apply the frozen criteria (protocol section 5) to those answers. Built by [08_consolidate_ai_review.py](../../scripts/08_consolidate_ai_review.py).

## 1. Response validation

| Check | Result |
|---|---|
| Volumes and pairs assessed | 64 volumes and 20 pairs, each exactly once |
| Columns, codes, prefilled values | Unchanged in all ten files |
| Empty cells / invalid categories | 0 / 0 |
| Inspected sheets | Match the supplied sheets in every row. VOL_B1 and VOL_B2 report `.webp` instead of `.jpg` (16 rows, same names), normalized in the consolidated tables |
| Original response files | Unchanged; SHA-256 in [response_validation.csv](response_validation.csv) |

Internal inconsistencies are listed in [consistency_findings.csv](consistency_findings.csv). None changes a category.
- **Reconstruction problem `uncertain` but accepted (MR014, MR016, MR033, MR048, MR063).** The AI saw stripes or steps on the cross-sections. The automated checks found no ordering, spacing or missing-slice defect, so these stripes are probably breath-hold or interleave intensity steps.
- **`not_applicable` used for upper-abdominal organs (MR012, MR057, MR058).** These volumes were described as abdomen and pelvis, but the AI used `not_applicable` for upper-abdominal organs that lie outside the slab.
- **Pair-level structures not meaningful in both volume rows (PAIR01, PAIR14, PAIR20).** For each of these pairs, the volume rows still show other qualifying structures that are meaningful in both.

## 2. Unblinded comparison

| | Volumes |
|---|---:|
| Observed region matches intended | 52 (abdomen 28, pelvis 24) |
| Observed abdomen and pelvis, intended region included | 7 |
| Observed **other** (thigh), intended pelvis | 4: MR023, MR064 (PAIR19), MR038, MR054 (PAIR11) |
| Observed abdomen, intended pelvis | 1: MR048 |

**Organ coverage.**
- Every volume whose region matches has at least one qualifying structure with meaningful coverage. Abdominal volumes have 4 to 8, and pelvic volumes have 3 to 6.
- The thigh volumes have only the femur.
- Small and vascular structures are often `uncertain`: there are 235 `uncertain` structure answers in all, and the AI usually cited sparse slice sampling.
- No `surgically_absent` answer was given.

**Artefacts.**
- 31 volumes were none or mild, 33 moderate and 0 severe.
- No acceptance depends on artefacts.

**Prostate.** For 4 narrow sagittal pelvic volumes (MR001, MR010, MR013, MR028), the AI could not exclude a dedicated prostate examination. The metadata describe a rectal exam (MR001) or bladder-cancer pelvic exams (the other three).

**Confidence.** It is `medium` for 62 volumes and `high` only for two thigh rejections. The notes cite slices for every doubtful answer.

**Pairs.**
- In all 20 pairs a qualifying structure is meaningful in both volumes.
- 15 pairs show no or small shift.
- PAIR02, PAIR10 and PAIR14 (abdomen) show a large superior–inferior organ offset between T1 and T2. Both members share one frame of reference, and the matched levels are placed in patient coordinates. The offset is therefore most likely a difference in breath-hold position. It is not a frozen criterion.

**Metadata finding.** All three cptac_sar patients in the sampling frame are in the cohort. Two of them (PAIR11 and PAIR19) were labelled pelvis by study text or BodyPartExamined, but the images show thigh. The third (PAIR09) is pelvic. If these pairs are rejected, the same-patient alternatives from these two studies are probably also thigh. The frozen order would then move on to the next reserve.

## 3. Screening categories under the frozen criteria

| Category | Volumes | Pairs |
|---|---:|---:|
| Acceptance supported by the screening evidence | **55** | **15** |
| Targeted researcher review | 4 (prostate status) | 3 (large shift; AI `uncertain`) |
| Potential rejection | 5 (4 thigh, 1 abdomen) | 2 (PAIR11, PAIR19, following their volumes) |

**9 volumes and 5 pairs need researcher attention.** That is 14 rows in [targeted_review.csv](targeted_review.csv).

Recommended dispositions, for you to decide:
- **Reject for region:** MR023, MR064, MR038 and MR054, with PAIR11 and PAIR19.
- **MR048:** reject for region, unless you judge that the inferior edge shows enough pelvis.
- **Accept after confirmation:** MR001, MR010, MR013 and MR028 (not prostate exams per metadata), and PAIR02, PAIR10 and PAIR14 (record the shift).

If all of these recommendations hold, 5 volumes need replacement under the frozen order: two complete pelvis pairs (four volumes) and one sagittal T2 pelvis volume.

## 4. Files

| File | Content |
|---|---|
| [consolidated_volumes.csv](consolidated_volumes.csv) | One row per volume: intended and observed anatomy, all AI answers (separate kidney fields), qualifying coverage, flags, screening category, empty researcher-decision columns |
| [consolidated_pairs.csv](consolidated_pairs.csv) | One row per pair, the same layout |
| [response_validation.csv](response_validation.csv), [consistency_findings.csv](consistency_findings.csv) | Validation and internal consistency |
| [targeted_review.csv](targeted_review.csv) | 14 flagged rows: reason, AI observations, criterion, recommended disposition, sheets, extra views |
| `targeted_review.zip` | README, review table and the 52 sheets of the flagged cases (14.7 MB, SHA-256 `35d5ad834f8efe580e35b7fe27e74b7bef0f2cd137d9a71488b5f91959110cb4`, git-ignored). It contains codes, collections and descriptions, but no patient, study or series identifiers |

**Limitations.**
- A single AI reviewer looked at sampled sheets only.
- Coverage of small structures was not checked against full volumes.
- The 55 volumes in the "supported" category were not reviewed again.
