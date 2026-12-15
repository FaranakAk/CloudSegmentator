# Anatomical classification of IDC MRI series: methodology (Step 2B.1b, provisional)

Version 0.3. Deterministic and rule-based. No image, annotation, language model or segmentation model is used to infer a region.

## 1. What is classified

The unit is the MRI series. The primary result is the **inferred imaged anatomical region**: the broad part of the body that the metadata and documented protocols indicate. It is an inference from text, not a verified label.

**All assignments remain metadata-based inferences.** Whether a series really shows a region, and how completely, is checked only in the quality control of selected cases.

Six notions are stored in separate columns:

| Notion | Column(s) | Meaning |
|---|---|---|
| Inferred region | `inferred_regions`, `region_*` | Result of the rules; one or more regions |
| Reported anatomy | `reported_terms_*`, `reported_regions_*` | What each field says, before any collection rule |
| Reported focus | `reported_focus_tag`, `_study`, `_series` | Organ, joint or spinal level that each field names, including fields that were later demoted or masked |
| Inferred imaging focus | `inferred_imaging_focus` | The focus adopted from the fields that were used |
| Clinical target | `clinical_target_collection` | IDC tumour location of the collection; never used to infer a region |
| Verified coverage | `verified_anatomical_coverage` | `unknown` for every series |

A region does not mean that the region, or any organ in it, is completely covered. A prostate exam is assigned to the pelvis with focus prostate. This makes no claim about the rest of the pelvis.

## 2. Taxonomy

[anatomical_taxonomy.toml](config/anatomical_taxonomy.toml) has two levels: ten regions and 31 targets. Codes are SNOMED CT codes from DICOM PS3.16 Annex L, where an exact term exists.

| Region | Includes | Boundary |
|---|---|---|
| Head | Brain, skull, orbit, inner ear | Neck is added only if named |
| Neck | Soft tissue, thyroid, brachial plexus (with chest) | Cervical spine belongs to spine |
| Spine | Spine exams of any level; the level is the target | The surrounding trunk region is not added |
| Breast | Dedicated breast imaging | Separate from general thoracic imaging |
| Chest | Lung, heart, mediastinum, thoracic wall | Not used for breast or thoracic spine exams |
| Abdomen | Upper abdominal organs, kidneys, bowel | Pelvis is added only if named |
| Pelvis | Prostate, bladder, rectum, female pelvic organs | An organ exam does not imply full pelvic coverage |
| Upper limb | Shoulder to hand | Includes the shoulder joint |
| Lower limb | Hip to foot | Hip is recorded as lower limb and pelvis |
| Limb, not specified | "Extremity" without further detail | Replaced when any evidence is more specific |

**Why these regions.** They follow the words found in IDC (Step 2B.1a) and separate the parts of the body where the models differ (Step 1). Of the four models, only TotalSegmentator MRI covers brain and limbs. MRSegmentator covers thorax to thigh, VIBESegmentator neck to knee, and IMPACT-Seg head-neck to pelvis without brain.

**Whole body is an exam scope, not a region.** One series of a multi-station exam shows one station. If the station is not named, the series stays unresolved.

## 3. Step 1: read each field on its own

Rules: [field_term_rules.toml](config/field_term_rules.toml).

- **BodyPartExamined:** an exact table of the 41 values. A new value stops the run, so it is never guessed.
- **StudyDescription and SeriesDescription:** 45 term rules on normalised text (lower case, no accents, punctuation as spaces). They include abbreviations, misspellings and the non-English words found in Step 2B.1a.
- **Ambiguous words:** "thoracic" (chest or spine) and "cervical" (spine or uterus) give no region alone. They count only if the same field or another usable field supports one meaning.
- **Excluded look-alikes:** for example spin echo, head coil, rectal coil, "uterus removed" and "no kidneys".

Sequence names such as VIBRANT are not used as evidence. MRCP is the exception, because it names the biliary tract.

## 4. Step 2: collection rules

Rules: [collection_rules.toml](config/collection_rules.toml). Each has an id and a reason. Rules that infer or change a region also state their basis: documentation, or a metadata pattern seen in Step 2B.1a.

| Type | Number | Effect |
|---|---:|---|
| Documented protocol (`P-`) | 5 rules, 23 collections | Gives a region when no field does |
| Mask (`M-`) | 10 rules, 8 collections | Ignores a known misleading value, such as TSPINE in ispy2 or "Sarcoma Hip" in qin_sarcoma |
| Constant tag (`K-`) | 2 rules, 21 collections | Demotes a tag that has one value in the whole collection |
| Disambiguation (`A-`) | 1 rule | "Cervical" in canine neurology exams means spine |
| Abbreviation in a named exam (`T-`, v0.3) | 2 rules, 2 collections | Reads Polish "JB" as abdomen in two exams |
| Exam-scope tag (`S-`, v0.3) | 1 rule, 2 exams in eay131 | ABDOMENPELVIS gives candidates, not two inferred regions |
| Coded exam (`X-`, v0.3) | 2 rules, 2 collections | The tag cannot decide the region |
| Object type (`O-`) | 5 rules, 4 collections | Cadaver, phantom and synthetic data |
| Caution (`W-`) | 1 rule | Breast tag in a sarcoma protocol |

**Protocol rules need documentation that names the imaging performed.** Tumour location is not sufficient. A test confirms that none of these collections is documented by disease only.

**Why constant tags are demoted.** In tcga_kirc, every series is tagged KIDNEY, including pelvic exams. Such a tag repeats the tumour organ and says nothing about the single series. It is used only as a last resort and is then labelled `constant_tag_only`. The column `tag_demoted_as_constant` marks these series, and the organ named by the tag stays in `reported_focus_tag`.

**Two masks rest on metadata patterns alone,** without documentation: the sarcoma protocol name and the mouse mammary model name.

### Refinements after the audit (version 0.3)

The Step 2B.1c audit led to three corrections. Each applies only to exam names listed in the rule, in one collection, and only when SeriesDescription names no region. **None is a general reading of a word or tag.**

| Rule | Exact exam name | Effect | Evidence | Remaining uncertainty |
|---|---|---|---|---|
| `T-CCRCC-JB` | "MR JB" in cptac_ccrcc | Abdomen | Polish text in series names, breath-hold series, abdominal annotations on 2 of 16 series | Abbreviation not documented; translation not confirmed by a Polish speaker |
| `T-PDA-JB` | "MR - JB I PRZ. Z" in cptac_pda | Abdomen | Breath-hold series, abdominal annotations on 4 of 21 series, another exam called "Brzuch" | Same |
| `S-EAY131-ABDOMENPELVIS` | Two exams in eay131 | Unresolved; candidates abdomen and pelvis | The same exams contain series marked PELVIS or ABD | Some series may show both regions |
| `X-KIRC-PE6516` | "pe/6516" in tcga_kirc | Unresolved; candidates abdomen and pelvis | One series called "pelvis scout"; similar code "ab/5589" with series called "abd" | Code not documented |
| `X-LIHC-HE37280` | "he/37280" in tcga_lihc | Unresolved; candidates head and abdomen | Only series is an axial FLAIR | Code not documented |

"JB" is read as *jama brzuszna* (abdominal cavity), and "PRZ. Z" as *przestrzeń zaotrzewnowa* (retroperitoneal space). The annotations were known before the rule was written. They motivated it and are not independent support.

For the coded exams, the rule blocks every later path: varying tag, constant tag and collection protocol.

Masks and demotions never delete anything. Original values and reported regions stay in the output.

## 5. Step 3: combine the evidence

The first matching rule wins ([decision_rules.toml](config/decision_rules.toml)):

| Rule | Condition | Evidence type |
|---|---|---|
| D00 | Phantom or synthetic object | none (not applicable) |
| D10 | SeriesDescription names a region; another field is compatible | `series_text_corroborated` |
| D11 | SeriesDescription names a region; no other field does | `series_text_only` |
| D12 | SeriesDescription names a region; the others name only different ones | `series_text_over_context` |
| D20 | Tag and study name the same regions | `tag_and_study_agree` |
| D23 | One names a junction such as hip, the other one side of it | `tag_and_study_agree` |
| D21 | They overlap partly: only the shared region is used; the rest is listed as possible | `tag_and_study_partial` |
| D22 | They differ only in detail, such as extremity and arm | `tag_and_study_agree` |
| U2 | Tag and study name different regions | unresolved |
| D30 | Only a tag that varies within the collection | `tag_only` |
| U1 | Only a study name with several regions | unresolved |
| D32 | Only a study name with one region | `study_text_only` |
| U4 | Only a whole-body mention | unresolved |
| D40 | Documented imaging protocol | `collection_protocol` |
| U3 | Only an ambiguous word | unresolved |
| D31 | Only a constant tag | `constant_tag_only` |
| U5 | Nothing | unresolved |
| U6 | Exam named only by an undocumented code (checked directly after D12) | unresolved |

**Why series text comes first.** It is the only field that regularly describes the single series. Conflicts with the other fields are still recorded.

**Several regions.** A study called "Abdomen Pelvis" shows that the exam covers both, not that each series does. Both regions are inferred only if SeriesDescription names both, if the tag names both, or if the structure itself spans both. The column `multi_region_basis` keeps these situations apart:

| Value | Meaning | Example |
|---|---|---|
| `explicitly_named` | The evidence names each region | "LIVER-PELVIS" |
| `junction_structure` | One structure lies across two regions; only the structure is named | Hip, brachial plexus |

The second value is a convention of the taxonomy. It does not show that two full regions were imaged.

**Breast and chest are treated asymmetrically.** A CHEST tag on an exam called "breast" becomes breast. A BREAST tag on an exam called "chest" stays a conflict, because the tag may only repeat the tumour site.

**Evidence types are categories,** not probabilities. Fields may share a source, so "agree" means consistent text, not independent confirmation.

**Inferred imaging focus** uses SeriesDescription first. If tag and study name different targets, both are kept and marked as differing. `reported_focus_not_adopted` lists any reported focus that was not adopted, for example KIDNEY as a constant tag on a pelvic exam.

![Method and outcomes](figures/fig01_method_and_outcomes.png)

## 6. Object types

Human, human cadaver, mouse, canine, physical phantom and synthetic data are separate types. Animals receive the same region names but should not be pooled with human data. Phantoms and synthetic images receive no region.

## 7. Checks added after classification

These never change a region.

- **Geometry flags** (human series with a regular 3D grid): fixed limits on the approximate physical grid extent, for example a head series wider than 350 mm. The limits are round values from adult anatomy and were not fitted, although extents in this population had been seen in Step 2B.1a. A flag means "look at this", not "wrong". No flag does not mean correct.
- **Mixed-study caution** (`W_MIXED_STUDY`): the region comes from the exam name or tag, while another series of the same study names a different region.
- **Annotations:** regions of existing DICOM SEG and RTSTRUCT objects are listed as supporting information. Their value is limited:
  - They show only that an annotated structure is present, not that the region is the main one or is covered.
  - Annotated series are not a random sample, and many collection rules have no annotated series at all.
  - They were examined in Step 2B.1a and helped to reveal some patterns behind the masks, so they are not independent.
  - The annotated structure is assigned to a region from its text label, which can itself be wrong.

## 8. Traceability and reproduction

`applied_rules` lists every term, collection rule and decision rule for a series. Example: `TAG:thoracic_spine | O-SPECIES | M-TRIAL-TSPINE | P-BREAST-PROTOCOL | D40`.

Run from this folder with `../../.venvs/cohortchar-idc25/Scripts/python.exe -I`:

1. `scripts/01_classify.py` (applies the rules; logic in `scripts/classifier.py`)
2. `scripts/02_summaries.py`
3. `scripts/03_make_figures.py`
4. `scripts/04_compare_versions.py` (differences from the audited version 0.2)
5. `tests/test_classification.py`

Inputs are the Step 2A parquet (hash checked) and two Step 2B.1a tables. No network access is needed. Step 4 and one test also use the [frozen version 0.2](../02B1c_interpretation_audit/classification_v0.2_snapshot/README.md).

## 9. Known weaknesses

- The rules were written by one analyst (Claude) after exploring the same population. They fit known patterns and may miss errors that look valid.
- Some masks were motivated by patterns that annotations and grid extents had helped to reveal in Step 2B.1a, such as TSPINE in the breast trials.
- The text rules are specific to the IDC v25 vocabulary. New collections need a review.
- An exam name is applied to all series of the study unless a series says otherwise. Localizers and extra stations can differ.
- **Collection-level rules fail systematically.** One wrong assumption affects every series that depends on the rule, and all of them look equally consistent. Such errors do not average out with more data, and they fall on single regions or collections. Report section 5 lists how many series depend on each rule.
- Atypical exams inside a collection, such as a scan of another body part in a breast trial, receive the collection's region if their own metadata name none.
