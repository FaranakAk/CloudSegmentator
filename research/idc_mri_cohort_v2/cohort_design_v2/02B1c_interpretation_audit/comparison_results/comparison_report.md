# Comparison of metadata interpretations

**This is not an accuracy estimate.** The reviewer is a language model that read the same metadata. Agreement does not confirm the anatomy, and disagreement does not prove a classifier error. Cases were chosen to cover difficult situations, so the counts must not be extrapolated to the population.

Compared cases: 150 of 150. Cases without an answer: none.

## Region agreement

| Result | Cases |
|---|---|
| Same regions | 122 |
| Differ only in limb detail | 0 |
| Reviewer names fewer regions | 1 |
| Reviewer names additional regions | 1 |
| Partly shared regions | 0 |
| No shared region | 2 |
| Classifier infers, reviewer cannot decide | 6 |
| Classifier unresolved, reviewer decides | 10 |
| Neither decides | 8 |

In 6 cases the reviewer could not decide but listed a classifier region as possible. In 8 cases the reviewer chose among the candidates that the classifier had stored.

## By sampling category

| sampling_category | cases | same | detail_only | reviewer_fewer | reviewer_more | partial_overlap | different | reviewer_undetermined | reviewer_resolves | both_undetermined | disagreements | different_with_high_certainty |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| unresolved | 18 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 10 | 8 | 10 | 0 |
| rare region | 34 | 31 | 0 | 0 | 0 | 0 | 0 | 3 | 0 | 0 | 3 | 0 |
| multi-region | 8 | 5 | 0 | 1 | 0 | 0 | 0 | 2 | 0 | 0 | 3 | 0 |
| other collection correction | 14 | 12 | 0 | 0 | 1 | 0 | 1 | 0 | 0 | 0 | 2 | 0 |
| non-prostate pelvis | 14 | 13 | 0 | 0 | 0 | 0 | 0 | 1 | 0 | 0 | 1 | 0 |
| constant tag only | 9 | 8 | 0 | 0 | 0 | 0 | 1 | 0 | 0 | 0 | 1 | 0 |
| abdomen | 16 | 16 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| collection protocol only | 14 | 14 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| apparently reliable | 11 | 11 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| TSPINE override | 6 | 6 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| series text over other fields | 6 | 6 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |

## Recurrent disagreements

Two or more disagreements that share a collection rule, decision rule, collection or region pair. One case can appear in several lines.

| shared_by | value | disagreements | cases_with_this_value | collections | high_certainty | region_pairs |
|---|---|---|---|---|---|---|
| collection_rules | K-TUMOUR-ORGAN-TAG | 7 | 26 | 6 | 0 | abdomen -> head / abdomen; pelvis -> undetermined / pelvis -> undetermined / unresolved -> abdomen / unresolved -> pelvis |
| decision_rule | U1_multi_region_study | 6 | 6 | 6 | 0 | unresolved -> abdomen / unresolved -> pelvis |
| region_pair | unresolved -> abdomen | 6 | 6 | 6 | 0 | unresolved -> abdomen |
| decision_rule | D32 | 3 | 31 | 2 | 0 | chest -> undetermined / pelvis -> undetermined |
| region_pair | unresolved -> pelvis | 3 | 3 | 3 | 0 | unresolved -> pelvis |
| collection_id | eay131 | 2 | 10 | 1 | 0 | abdomen; pelvis -> undetermined / unresolved -> abdomen |
| collection_id | qin_sarcoma | 2 | 8 | 1 | 0 | lower_limb -> lower_limb; pelvis / upper_limb -> undetermined |
| collection_id | soft_tissue_sarcoma | 2 | 9 | 1 | 0 | chest -> undetermined |
| collection_id | tcga_kirc | 2 | 6 | 1 | 0 | abdomen; pelvis -> undetermined / unresolved -> abdomen |
| collection_id | tcga_kirp | 2 | 4 | 1 | 0 | pelvis -> undetermined / unresolved -> abdomen |
| collection_rules | K-GENERIC-TAG | 2 | 9 | 1 | 0 | chest -> undetermined |
| collection_rules | M-SARCOMA-PROTOCOL-NAME | 2 | 7 | 1 | 0 | lower_limb -> lower_limb; pelvis / upper_limb -> undetermined |
| decision_rule | D10 | 2 | 9 | 2 | 0 | abdomen; pelvis -> pelvis / abdomen; pelvis -> undetermined |
| decision_rule | D30 | 2 | 12 | 1 | 0 | lower_limb -> lower_limb; pelvis / upper_limb -> undetermined |
| decision_rule | U2_tag_study_conflict | 2 | 5 | 2 | 0 | unresolved -> abdomen / unresolved -> spine |
| decision_rule | U5_no_evidence | 2 | 6 | 2 | 0 | unresolved -> abdomen |
| region_pair | abdomen; pelvis -> undetermined | 2 | 2 | 2 | 0 | abdomen; pelvis -> undetermined |
| region_pair | chest -> undetermined | 2 | 2 | 1 | 0 | chest -> undetermined |

## Imaging focus

| inferred_regions | both_none | only_classifier | only_reviewer | same |
|---|---|---|---|---|
| abdomen | 9 | 0 | 8 | 7 |
| abdomen; pelvis | 1 | 2 | 0 | 0 |
| breast | 23 | 0 | 0 | 0 |
| chest | 5 | 0 | 0 | 0 |
| head | 0 | 1 | 4 | 6 |
| head; neck | 2 | 0 | 0 | 0 |
| limb_unspecified | 2 | 0 | 0 | 0 |
| lower_limb | 4 | 0 | 1 | 6 |
| neck; chest | 0 | 0 | 0 | 1 |
| pelvis | 13 | 0 | 4 | 8 |
| pelvis; lower_limb | 0 | 0 | 0 | 7 |
| spine | 0 | 1 | 1 | 7 |
| unresolved | 13 | 0 | 5 | 0 |
| upper_limb | 1 | 1 | 0 | 7 |

## Next step

A person reviews `disagreements_for_review.csv` against the original metadata and documentation, and fills `human_decision`. Rules change only for a reason found there, not because the reviewer disagreed.

## Inputs (SHA-256)

- comparison key: `13e8bfb035cf5c8283a4c3ce8bdcdc4ff3d5bba379f2072c85e24c072a6e2110`
- batch1.csv: `fdd1af351a53ca70e22e18e22bb8a33372f415051cc39eaa8ece809fab86fbf1`
- batch2.csv: `2f04f36e6f8933aa2793f4c1d72fe7cfa63f94095f483515f8027e557e92b154`
- batch3.csv: `8820562e7b7920be8c88fafb89bf1c4b126a391dfc07084029740f74b5e4bc35`
- batch4.csv: `6e1e5b6bf9942d5445b7e7e44abab989596173e6ded1110088ba913e6b85ce97`
- batch5.csv: `ca1ec0d15121298a509536334399d169a6bd0592302ae64e6c5db95691217161`
- reviewer.md.txt: `1c89434b6560a852ad6d7e287c57c71d81a367a096886728ad16d1045988b5a8`
- reviewer_methodology.md.txt: `cf5771a624ffeda84992dedc2425d2f2ae3ea3053d8e32a83d750686574f1723`
