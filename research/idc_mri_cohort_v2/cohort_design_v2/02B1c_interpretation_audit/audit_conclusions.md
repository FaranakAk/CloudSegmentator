# Step 2B.1c: conclusions and follow-up

**Accepted as** a blinded, LLM-assisted audit of metadata interpretation. It is not a validation of anatomical accuracy.

## Conclusions

1. **Most interpretations agreed.** In 122 of 150 deliberately difficult cases both sides gave the same regions, and in 8 both left the case undecided.
2. **Twenty disagreements were examined one by one.** Six pointed to a plausible weakness of the rules, six were legitimate differences, and eight reviewer conclusions were not supported by the wider metadata.
3. **The main collection corrections were kept,** including TSPINE in breast trials and the reused exam name in qin_sarcoma.
4. **Three narrow corrections followed.** They form version 0.3 of the classification and change 98 series.
5. **Agreement is not proof.** In case 079 both sides chose abdomen, although the exam code makes this doubtful.

Anatomical assignments remain metadata-based inferences. Actual coverage will be checked in the quality control of selected cases.

## Post-audit refinement (not validation)

| Case | Version 0.2 (audited) | Reviewer | Version 0.3 |
|---|---|---|---|
| 096, 147 | Unresolved | Abdomen | Abdomen |
| 066 | Abdomen and pelvis | Undecided | Unresolved; candidates abdomen and pelvis |
| 128 | Abdomen | Head | Unresolved; candidates head and abdomen |
| 079 | Abdomen | Abdomen | Unresolved; candidates abdomen and pelvis |

**Version 0.3 must not be scored against these assessments as if they were independent.** The rules were changed because of these cases. The audit results therefore describe version 0.2 only.

Two weaknesses found by the audit were left unchanged on purpose (cases 039 and 092): a general rule using other series of the same study could create new errors.

## What was preserved

| Item | Status |
|---|---|
| Reviewer answers, blinded package, comparison key | Unchanged |
| [Audit report](audit_report.md), comparison results and analysis tables | Unchanged; refer to version 0.2 |
| [Version 0.2 snapshot](classification_v0.2_snapshot/README.md) | Frozen copy, so the audit can be reproduced |
| Scripts 01, 02 and 03 | One path changed in each, to read the snapshot. A rerun gives identical results |

## Open points

Five points are handed over to cohort design and quality control: qin_sarcoma tags, possible duplicates in pseudo_phi_dicom_data, the definition of non-prostate pelvis, combined coverage, and constant-tag assignments. They are described in [section 10 of the classification report](../02B1b_anatomical_classification/anatomical_classification_report.md).
