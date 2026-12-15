# Step 2B.1c: blinded metadata interpretation audit (private, do not upload)

**Purpose:** find systematic disagreements and weaknesses in the provisional classification of [Step 2B.1b](../02B1b_anatomical_classification/anatomical_classification_report.md). A language model interprets the same metadata without seeing our result.

**This is not an accuracy estimate.** Agreement between a rule set and a language model is not anatomical ground truth. Both can be misled by the same wrong metadata.

**Status:** evaluation completed on 14 December 2026. Results: [audit_report.md](audit_report.md). Conclusions and follow-up: [audit_conclusions.md](audit_conclusions.md). The audit refers to classification version 0.2, kept in [classification_v0.2_snapshot/](classification_v0.2_snapshot/README.md).

## Contents

| Path | Use |
|---|---|
| [blinded_reviewer_package/](blinded_reviewer_package/) | The only files to upload |
| [private_comparison_key/](private_comparison_key/) | Case ids, SeriesInstanceUIDs, classifier output, rules, sampling categories. **Never upload** |
| [scripts/01_prepare_package.py](scripts/01_prepare_package.py) | Selects the cases and writes both packages |
| [scripts/02_compare_assessments.py](scripts/02_compare_assessments.py) | Compares returned answers with the key |
| [tests/test_package.py](tests/test_package.py) | 12 tests: blinding, selection, reproducibility, comparison |

## Selection

**Unit:** one distinct combination of collection, BodyPartExamined, StudyDescription and SeriesDescription. Only human, non-cadaver series were eligible.

**Result:** 150 cases from 53 collections, representing 1,650 series. The representative series come from 144 patient identifiers.

| Category, in order of selection | Cases | Collections |
|---|---:|---:|
| Rare regions: neck 3, chest 5, upper limb 8, lower limb 9, spine 9 | 34 | 14 |
| TSPINE override in breast trials | 6 | 2 |
| Other collection corrections (8 rules) | 14 | 5 |
| Constant tag only | 9 | 5 |
| Unresolved: several regions 6, conflict 5, whole body 1, no evidence 6 | 18 | 14 |
| Multi-region: junction 4, explicitly named 4 | 8 | 6 |
| Series text over other fields | 6 | 6 |
| Collection protocol only | 14 | 8 |
| Pelvis, not prostate | 14 | 14 |
| Abdomen | 16 | 16 |
| Apparently reliable (fields agree) | 11 | 11 |

- **Detail:** quotas and available combinations per subgroup are in [selection_summary.csv](private_comparison_key/selection_summary.csv).
- **Overlap:** a combination can belong to several categories. It is selected once and counted in the first category in the table, so rare situations are filled first. All memberships are kept in `all_categories`.
- **Diversity:** within a category, each pick prefers, in this order, a new text pattern, a collection little used in that category, a new exam name, new patients, and a collection little used overall.
- **Ties:** decided by a SHA-256 value with the fixed seed `idc-mri-2B1c-audit-v1`. A rerun gives identical files.
- **Case order:** set by the same kind of hash, independent of category.

Quotas were set by judgement to favour difficult situations. Counts from this sample must not be extrapolated to IDC.

## How to run the evaluation

1. Open a Temporary Chat in ChatGPT, without custom instructions or a project.
2. Upload `01_instructions.md` to `05_response_template.csv` from `blinded_reviewer_package/`, and paste the text of `00_opening_message.txt`.
3. Reply only "next" after each batch. Do not comment on answers or give hints.
4. Save each returned table unchanged in `returned_assessments/`, for example `batch1.csv`. Note the model name shown, the date, and whether web search or code was used.
5. Run from this folder:

   `../../.venvs/cohortchar-idc25/Scripts/python.exe -I scripts/02_compare_assessments.py`

The script stops on invalid, duplicate or missing answers and lists them. It never corrects an answer.

## What the comparison gives

- `comparison_report.md`: overview, with recurrent disagreements by rule, collection and region pair.
- `disagreements_for_review.csv`: every disagreement, most serious first, with empty columns for a human decision.
- Tables by sampling category, evidence type, decision rule, collection rule, collection and region.

**A rule changes only if a person finds a reason in the metadata or documentation.** Model disagreement alone is not a reason.

## Limits of this design

- **Shared conventions.** The reviewer receives our taxonomy and its conventions, such as hip as pelvis and lower limb, or leaving multi-region exams undetermined. Agreement on these points is expected.
- **Context prepared by the same analyst.** The column `imaging_described_in_documentation` is a short summary written by Claude in Step 2B.1a. The official description is supplied as well, so the summary can be checked. Agreement on protocol-only cases partly reflects this summary.
- **Collection names are visible.** They are part of the real evidence, but names such as `tcga_kirc` suggest the disease site.
- **Recognition.** A language model may know these public collections from training.
- **Single session.** Answers within one chat can influence each other, and a repeat could differ. Repeatability is not measured.
- **Not covered:** animals, cadaver, phantoms and synthetic data.
- **Small groups.** Most categories have fewer than 20 cases. They can show a problem, not its frequency.

**Image coverage** is checked in the final cohort quality control, unless this audit finds a specific problem that needs an earlier look.
