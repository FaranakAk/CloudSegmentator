# Anatomical metadata in IDC MRI: exploration report (Step 2B.1a)

Population: IDC v25, 127,798 MR series, 16,858 studies, 8,264 collection-scoped patient identifiers, 72 collections (approved Step 2A inventory, used read-only).
A patient identifier is counted once per collection (`collection_id` plus `PatientID`). These are not verified unique individuals: the same person could appear in more than one collection.
This step describes the metadata. It assigns no anatomical labels, sets no categories or eligibility criteria, and selects no cases.

**Wording.** A *recognised anatomical term* is a word or abbreviation in a metadata field that the word list detects. It is a property of the text. It does not establish that the term is correct, or which anatomy the images show. Likewise, a field without a recognised term may still belong to a series whose region is documented elsewhere.

## 1. Main findings

1. **At least one field contains a recognised anatomical term for 91,778 series (71.8%).** In 56 of 72 collections this holds for at least 99% of series. The term usually comes from `BodyPartExamined` or `StudyDescription`; `SeriesDescription` contains one in only 3.7% of series. These figures measure text content, not correct anatomical information.
2. **The gap is concentrated.** Of the 36,020 series (28.2%) with no recognised anatomical term in any field, 34,100 (94.7%) come from two related breast trials, ispy2 and acrin_6698. Outside the collections whose context is judged highly useful (section 4), only 302 such series remain (0.24% of the population).
3. **Disagreement is uncommon and systematic.** Where `BodyPartExamined` and `StudyDescription` can be compared (67,266 series), 94.9% contain terms from the same coarse group and 1.7% (1,118) have no overlap. Three collections cause 85% of these conflicts, probably through reused protocol names or collection-wide tagging. The fields may share a source, so agreement is consistency, not independent confirmation.
4. **Agreement between fields can hide errors, and silence can too.** 602 of the 737 series tagged `TSPINE` (82%) belong to the breast trials ispy2 and acrin_6698. `StudyDescription` there names only the trial, so comparing the fields cannot reveal the problem.
5. **The fields mostly say what was requested or targeted, not what was covered.** Series tagged `KIDNEY` and `LIVER` have about the same typical approximate physical grid extent as series tagged `ABDOMEN`. For series tagged `BREAST`, the median left-right extent ranges from 132 mm (ispy1) to 340 mm (ispy2).
6. **Recommendation for Step 2B.1b:** a hybrid, rule-first method that records clinical target, reported region and coverage evidence separately, allows several regions per series, and is validated on images for the uncertain strata. The decisions needed are in section 9.

## 2. Material and method

| Item | Detail |
|---|---|
| Data | Step 2A parquet (SHA-256 `329c2a2c1f0515ed0ff192225d51dfb81c3a23c159d7af8e10c536dbe8df410b`); packaged `idc-index-data` 25.1.1 tables, including `seg_index`, `rtstruct_index` and `clinical_index` |
| Documentation | IDC descriptions of all 72 collections; 17 TCIA collection pages, read through an automated page reader that summarised some of the longer pages |
| Standards and tools | DICOM PS3.16 Annex L; IDC curation SQL on GitHub; selected literature (section 7) |
| Not done | No image download, DICOMweb request or new population query |

**Finding anatomical terms.** A list of 28 anatomical concepts (regular expressions on lower-case text, including abbreviations, misspellings and non-English words found in the data) flags which words occur. A match means "this term is present", never "this region was imaged". Concepts are pooled into 12 coarse **mention groups** (head, neck, spine, chest, breast, abdomen, pelvis, upper limb, lower limb, unspecified limb, whole body, phantom). These groups exist only to compare fields. They are not proposed categories.

**Internal lexical quality control.** After the last change to the list, 450 distinct descriptions were sampled at random and read by one analyst (Claude), who had also built the list and saw its output. This non-blinded check is internal quality control of word recognition. It is not independent validation of the list or of any anatomical interpretation.

| Sample | Read | Wrong | Upper 95% limit |
|---|---:|---:|---:|
| StudyDescription, word found | 150 | 0 | 2.4% |
| SeriesDescription, word found | 150 | 0 | 2.4% |
| SeriesDescription, no word found | 150 | 1 (`Sag_STIR_C1_T6`) | 3.7% |

All 180 StudyDescriptions without a recognised word were also read while the list was built. The rates apply to distinct texts, not to series, and concern reading of words, not correctness of the region.

## 3. Vocabulary

Full tables: [BodyPartExamined](body_part_vocabulary.csv), [StudyDescription](study_description_vocabulary.csv), [SeriesDescription](series_description_vocabulary.csv). All original values are kept unchanged.

| | BodyPartExamined | StudyDescription | SeriesDescription |
|---|---:|---:|---:|
| Distinct values | 41 | 1,088 | 8,738 |
| Values found in one collection only | 20 | 1,018 | 8,219 |
| Values with a recognised anatomical term | 39 (incl. PHANTOM) | 908 (83.5%) | 1,014 (11.6%) |
| **Series** with a recognised anatomical term | 85,360 (66.8%) | 73,653 (57.6%) | 4,781 (3.7%) |
| Series with acquisition or processing words only | 0 | 47,486 (37.2%) | 119,651 (93.6%) |
| Series with no recognised word of any kind | 21 | 5,983 (4.7%) | 1,747 (1.4%) |
| Series with a missing value | 42,417 (33.2%) | 676 (0.5%) | 1,619 (1.3%) |

![Content of the three fields](figures/fig02_where_anatomy_is_written.png)

### 3.1 BodyPartExamined

- **Dominated by two organs.** BREAST (47,988) and PROSTATE (20,717) make up 80.5% of the 85,381 non-missing series.
- **Well formed but mixed in detail.** All values except UNKNOWN and OTHER are DICOM Annex L terms with a SNOMED CT code. They mix organs (LIVER), regions (ABDOMEN), joints (KNEE), spine levels (TSPINE), combined regions (ABDOMENPELVIS) and non-anatomical values (PHANTOM).
- **Already curated by IDC.** The index value is not the raw DICOM tag. IDC maps 78 raw strings to standard terms. Some mappings lose detail, for example LEFT BREAST and RIGHT BREAST both become BREAST. The raw tag needs BigQuery. The SQL was read at commit `791aa679a15b1dbc0d9a9e4be0878f21aef3b9c3` (2026-07-08); whether v25 used exactly this version was not confirmed.
- **Missing in 31 collections**, completely in four of them (remind, qin_breast_02, mri_dir, cmb_ov) and nearly so in vestibular_schwannoma_seg (99.2%).

![BodyPartExamined values](figures/fig01_bodypart_values.png)

### 3.2 Descriptions

| Pattern | Examples | Consequence |
|---|---|---|
| Trial or visit name only | `ISPY2_MRI_T0`, `MR1`, `Preop`, `NCI PDMR Tumor Characterization` | Region known only from the collection |
| Opaque code | `2065_126240`, `66671F`, `0`, `MBUI` | No information |
| Abbreviation | `BR`, `MRM`, `IAMS`, `LSP`, `PEL`, `K9` | Needs a word list |
| Ambiguous word | `THORACIC` (chest or spine), `CERVICAL` (spine or uterus), `RT` (right or radiotherapy), `DORSAL` (an imaging plane in the canine studies) | Needs context |
| Protocol or coil name that looks like anatomy | `Orthro-Sarcoma^Newest Sarcoma Hip`, `HUP5 PROTOCOLS^NECK`, `PELVIC,Sag,3D,SPGR`, `CTLMID` | False region |
| Misspelling | `GREAST`, `BREAS`, `BREAT`, `CholangoPancreagram` | Missed by exact matching |
| Other language | Dutch (18,385 series, 2 collections), Polish (1,096; 3), Portuguese (502; 2), French (26; 1), transliterated Russian (24; 1) | Needs translation; 15.7% of series |
| Combined regions | `MRI ABDOMEN PELVIS W+WO CONT`, `BRAIN/SPINE`, `MR_Skull_MidThigh` | Several regions per study; which one the series shows is open |
| Arithmetic on series numbers | `(13643/3/1)+(13643/3/1)` | Derived series, no anatomy |

Multi-region wording is rare as a text pattern: 1,188 series (0.9%) have a StudyDescription that names two or more groups. This does not mean that multi-region coverage is rare (section 6).

**Sequence names are weak, biased evidence of anatomy.** VIBRANT occurs with breast in 99.5% of the series that have a reference region, and MRCP with abdomen in 94%. Such links reflect few collections (VIBRANT: 9; VOLSER: 2). General terms (T1, T2, DWI) occur across most regions. See [acquisition_term_specificity.csv](supporting/acquisition_term_specificity.csv).

## 4. Collection context

[collection_anatomical_context.csv](collection_anatomical_context.csv) gives, for each of the 72 collections, the measured content of the three fields, what the documentation states, the source, the naming conventions and a judgement of usefulness.

**Documentation.** For 41 collections (13,114 series), the text read names only a disease or tumour organ. 22 (38,120 series) name the imaged organ or region, and 9 (76,564 series) describe the protocol or coverage. "Not stated" means not found in the text read.

**Tumour location is not the imaged region.** Relation between the two, by analyst judgement from documentation and metadata:

| Relation | Collections | Series | Example |
|---|---:|---:|---|
| Target and reported region agree | 17 | 89,864 | Breast trials, upenn_gbm |
| Organ target within a wider region | 24 | 28,877 | tcga_kirc: kidney tumour, abdominal exams |
| Several regions, some beyond the tumour site | 11 | 4,556 | cmb_brca: breast, abdomen, spine and brain exams |
| Reported region differs from tumour site | 5 | 218 | cptac_cm: skin tumour, brain MRI; acrin_nsclc_fdg_pet: lung tumour, brain MRI |
| Systemic, varied or multi-site target | 4 | 1,622 | cmb_mml; eay131 (about 45 cancer types) |
| Animal model, where the human tumour origin is not the imaged region | 8 | 2,204 | pdmr_texture_analysis: "arm", "liver" and other origins; every present tag is ABDOMEN |
| Phantom or synthetic | 3 | 457 | rider_phantom_mri |

Context is judged highly useful for 29 collections (114,233 series), partly useful for 19 (6,125) and of little use for 24 (7,440). The last group is small in series but holds much of the anatomical variety.

**Documentation can mislead.** The covid_19_ny_sbu description mentions brain MRI, while all 48 MR series are described as abdominal.

![Collections](figures/fig04_collection_context.png)

## 5. Relationships between fields

### 5.1 Availability and complementarity

- All three fields are filled for 83,355 series (65.2%). StudyDescription and SeriesDescription without BodyPartExamined account for 42,226 (33.0%).
- Of the **42,417 series without BodyPartExamined**, StudyDescription contains a recognised anatomical term for 6,376 (15.0%), and only SeriesDescription does for 31. Another series of the same study has a value for 238. For the remaining 35,772 (84.3%) only collection context is left.
- Where the other two fields already contain a recognised term, SeriesDescription adds a new coarse group in only 209 series. It matters in multi-station and spine studies.
- Within a study, BodyPartExamined rarely varies: 42 of 10,529 studies with a value have more than one.

### 5.2 Agreement and conflict

| Pair | Comparable series | Same groups | Partial overlap | Adjacent or nested | No overlap |
|---|---:|---:|---:|---:|---:|
| BodyPartExamined and StudyDescription | 67,266 | 94.9% | 2.7% | 0.8% | 1.7% (1,118) |
| BodyPartExamined and SeriesDescription | 4,470 | 91.9% | 1.2% | 5.9% | 1.0% (45) |
| StudyDescription and SeriesDescription | 4,198 | 92.5% | 2.4% | 3.9% | 1.1% (47) |

**The fields are not assumed to be independent sources.** They can be filled from the same scanner protocol, order or site convention, and `BodyPartExamined` is also curated by IDC. Agreement therefore shows consistent text. It does not show that a region is correct, and it does not add up as separate evidence.

The agreement is dominated by single-organ breast and prostate collections and should not be generalised to mixed collections.

![Agreement](figures/fig03_bodypart_vs_studydescription.png)

| Conflict | Series | Likely reading (not verified on images) |
|---|---:|---|
| qin_sarcoma: BodyPartExamined gives breast, chest or upper limb; StudyDescription says "Hip" or "Knee" | 505 | A scanner protocol name was reused; BodyPartExamined is more specific |
| ea1141: EXTREMITY, StudyDescription `WI-MR BREAST BILAT W+WO` | 299 | BodyPartExamined is probably wrong; the approximate grid extent (350 mm left-right) is compatible with a bilateral breast exam |
| mouse_mammary: ABDOMEN against mammary | 145 | Model description against a tag of unclear basis |
| icdc_glioma: HEAD against spine | 67 | The tag appears to be set for the whole collection; some exams are spine exams |

Neither field is therefore always the better one. The right precedence depends on the collection.

### 5.3 Comparison with annotated structures

12,917 series in 17 collections are referenced by a DICOM SEG or RTSTRUCT that names a structure. This is the only image-derived check possible without opening images. Of the 7,387 whose BodyPartExamined contains a recognised anatomical term, 121 (1.6%) have no overlap with the annotated structure. In 115 of these the tag is TSPINE and the annotated structure is the breast.

The 602 TSPINE series in ispy2 and acrin_6698 (non-cropped median 340 mm left-right) have approximate grid extents similar to those of breast series in those trials, not of the spine series in cmb_mml (82 mm). This supports mislabelling but does not prove it.

![Metadata and annotations](figures/fig06_metadata_vs_annotated_anatomy.png)

This sample is not random. Breast annotations make up 65% of it, many annotations are automatic, and a segmentation shows that a structure is present, not that the region is fully covered.

**Consequence for later validation.** These annotations were examined here and shaped the findings and recommendations. They cannot form a fully independent held-out validation set for Step 2B.1b.

### 5.4 Illustrative examples

[anatomical_metadata_examples.csv](anatomical_metadata_examples.csv) holds 90 series in 18 situations, such as multi-region, whole-body, non-human, conflicting and no-anatomy cases. Each situation has a written rule and up to five series, taken in a fixed pseudo-random order with one per collection first. Each row states what the metadata suggest and what they do not establish.

## 6. Target, reported region and coverage

| Notion | Where it is found | Main weakness |
|---|---|---|
| **Clinical target** | Collection tumour location, trial description, patient-level clinical tables | Often collection-wide; may differ from what was imaged |
| **Reported region** | BodyPartExamined, StudyDescription, SeriesDescription | Request- or protocol-level; mixed detail; missing |
| **Actual coverage** | Image content; image geometry gives only an approximate outer bound | Not stated in text; grid extent gives size, not which anatomy is inside |

Approximate physical grid extents were computed for 95,523 human, regularly spaced series from orientation, pixel spacing, matrix size and slice spacing. They describe the size of the image grid, including any background or padding. They are not verified anatomical coverage.


- **Organ tags do not mean organ-sized grids.** Median cranio-caudal by left-right extent is 264 × 380 mm for KIDNEY, 252 × 400 mm for LIVER and 264 × 381 mm for ABDOMEN.
- **The same tag occurs with very different grid extents.** Median left-right extent of BREAST series is 132 mm in ispy1 and 340 mm in ispy2. In ispy2 and acrin_6698, 12,652 series are derived single-breast crops.
- **A region tag can occur with a small grid.** PELVIS has a median cranio-caudal extent of 91 mm, probably because many of these series are prostate exams (prostate_mri_us_biopsy: 72 mm). Such series may show only part of the pelvis.
- **Similar exams carry different tags.** In prostate_mri_us_biopsy, the most common StudyDescription, `MR PROSTATE WO+W CONTRAST`, occurs with PELVIS, PROSTATE, ABDOMEN, TSPINE and no tag.

![Physical extent](figures/fig05_physical_extent_by_bodypart.png)

This matters for the model comparison. The label sets differ by region (Step 1), and evaluating a structure requires that it lies in the field of view. A reported region cannot establish that.

## 7. Existing resources

| Resource | Use | Limit |
|---|---|---|
| IDC curated `BodyPartExamined` | Ready-made standardised terms | Corrects spelling, not content; incomplete |
| DICOM PS3.16 Annex L ([543 terms](reference/dicom_ps3_16_annex_L_body_part_terms.csv)) | Standard names and SNOMED CT codes, including animal terms | Vocabulary only |
| IDC SEG and RTSTRUCT indexes | Coded anatomy for 12,917 MR series | 17 collections; uneven |
| IDC clinical tables | Primary site, lesion side or zone for some collections | Patient-level tumour site, not imaged region |
| LOINC/RSNA Radiology Playbook | Structured model of exam names with region and focus | Study-level; licence and fit not assessed |
| IDC BigQuery tables | Raw tags and further attributes (for example coil or protocol name) | Needs a Google Cloud account; not used |

No series-level anatomical classification beyond BodyPartExamined was found in IDC.

**Published methods** (reported results; none was tested on IDC):
- Güld et al. 2002 found about 15% false DICOM body-part entries in clinical data ([doi](https://doi.org/10.1117/12.467017)).
- Mabotuwana and Qian 2013 derived the body part from study descriptions with rules: 99.94% accuracy on 404 test descriptions ([link](https://ebooks.iospress.nl/publication/33959)).
- MOMO combined metadata matching with neural networks: 92.7%, against 72.7% for the networks alone ([arXiv](https://arxiv.org/abs/2112.00661)).
- Raffy et al. 2023 classified 18 regions from axial MR images: sensitivity 92.3%, specificity 99.2% (abstract read only; [doi](https://doi.org/10.1007/s10278-022-00767-9)).
- Three searches found no direct benchmark of language models for body region from DICOM MR descriptions. This was not a systematic review.

## 8. Synthesis

### 8.1 Main challenges

1. Two trials dominate the counts, so overall accuracy would mostly measure breast collections.
2. One third of series have no BodyPartExamined, and most of these depend on collection context.
3. Tags can be systematically wrong for a site or collection while looking valid.
4. SeriesDescription rarely adds anatomy, so series of a multi-region study are hard to separate from text.
5. Terms mix organ, region, joint and level, so they need an explicit hierarchy.
6. Animal, phantom and synthetic data need separate handling before any human anatomical scheme is applied.

### 8.2 Candidate approaches

| Approach | Evidence in favour | Evidence against | Suggested role |
|---|---|---|---|
| **Rules on text** | 39 of 41 tags map directly; few word-reading errors in the internal quality control; reproducible | Cannot read text that is absent (28.2%); fooled by protocol names | Core layer |
| **Collection-aware rules** | Resolves the gap in trials with a documented protocol; needed for field precedence | Misleading in 24 mixed or poorly documented collections (7,440 series) | Second layer, only where documentation supports it |
| **Language model on text** | Only 1,407 distinct combinations of collection, BodyPartExamined and StudyDescription to read (15,525 with SeriesDescription); languages, misspellings and codes are suited to it | No benchmark found; may guess from disease knowledge and repeat the target-for-region error; version and reproducibility issues | Optional second reader for unmatched or conflicting text, with "cannot tell" allowed |
| **Geometry** | Approximate grid extent available for 95,523 human series; can expose implausible tags | Gives grid size, not anatomical coverage | Plausibility check |
| **Image-based check** | Only direct evidence of coverage | Needs image access; not yet authorised | Validation, and the uncertain strata |
| **Hybrid** | Combines the strengths above; errors are traceable by source | More parts to document | **Recommended** |

### 8.3 Representation, ambiguity and confidence

- **Several regions per series.** A single label fits most of the population by count, but not abdomen-pelvis, spine, whole-body or thigh-to-hip exams. A set of regions, plus an optional organ of interest, keeps this information. A single "primary region" can be derived later if sampling needs it.
- **Separate columns** for clinical target, reported region and coverage evidence.
- **Ambiguity is an outcome, not an error.** Keep "conflict", "ambiguous term" and "region unknown" as explicit results instead of forcing a choice.
- **Evidence levels instead of invented probabilities**, for example:

| Level | Evidence |
|---|---|
| 1 | Image-derived evidence (annotation or review) |
| 2 | Two fields agree, and geometry is plausible |
| 3 | One informative field |
| 4 | Documented collection protocol only |
| 5 | Conflict, or no evidence |

The fields are not assumed to be independent: they may be filled from the same scanner protocol. Level 2 therefore means consistent metadata, not confirmation by separate sources. Whether it deserves a higher level than one informative field should be tested in Step 2B.1b.

### 8.4 Validation options

1. **Text reading:** two human readers label a sample of distinct texts, stratified by collection and evidence level.
2. **Existing annotations:** compare with SEG and RTSTRUCT anatomy as a consistency check. Because these annotations were used in this exploration (section 5.3), they cannot be a fully independent held-out validation set, even if kept out of later rule development. Independent validation needs reference data not examined here, such as new blinded image review.
3. **Image review** of a small stratified sample, oversampling conflicts, rare regions and context-only series. Leave out series examined individually here, such as the 90 examples. Report results per stratum and per collection, with confidence intervals that account for patients and collections.
4. **Avoid circular checks.** Using TotalSegmentator, MRSegmentator, VIBESegmentator or IMPACT-Seg to decide which region a series shows would favour series on which that model works.

### 8.5 Where metadata alone are insufficient

- Whether a structure is fully, partly or not in the field of view.
- Which station or region a series shows within a multi-region or whole-body study.
- Which field is right in a conflict.
- The context-only series: 34,100 in two breast trials, where the documented protocol makes the region likely but unverified for each series.
- Detection of valid-looking wrong tags where no second source exists.

## 9. Recommendations for Step 2B.1b

**Proposed design:** rules on the three fields, then collection-specific rules with a cited source, then a geometry check, then an explicit unresolved group. A language model is an optional comparison, judged on the same reference sample. Develop on distinct text combinations, and report per collection as well as per series.

**Decisions for scientific discussion**

| # | Question | Suggestion |
|---|---|---|
| 1 | What should the label mean: reported region, or region covered? | Report both, separately; base coverage only on image-derived evidence |
| 2 | One region or several per series? | Several |
| 3 | What level of detail? | Coarse regions plus organ of interest, mapped to Annex L and SNOMED CT; fix this after deciding which model labels will be compared |
| 4 | Is breast its own region or part of the chest? | Keep breast distinct and linked to chest: 47,988 tagged series, and the field of view usually includes chest wall |
| 5 | How are pelvis and prostate, and abdomen and pelvis, separated? | Region by coverage, prostate as organ of interest |
| 6 | May a documented trial protocol fill a missing region? | Yes, as a lower evidence level, shown separately |
| 7 | Which field has priority in a conflict? | No global priority; collection rules, otherwise "unresolved" |
| 8 | How are animal, phantom and synthetic series handled? | Separate branch by species; inclusion is decided later |
| 9 | Are derived and cropped series labelled like their source? | Same region, with a coverage flag |
| 10 | Is limited image access allowed for validation? | Yes, for a small stratified sample; needs approval |
| 11 | Are raw DICOM tags from BigQuery worth adding? | Only if side or coil information is needed |
| 12 | Who provides the human reference? | At least two readers, one with radiology experience |

**One next step:** review questions 1, 2, 3 and 10 first, because they determine the method and the size of the reference sample.

## 10. Limitations

- The word list and the collection judgements were made by one analyst (Claude), without radiologist review. No image was viewed. The 450-description review was internal, non-blinded lexical quality control, not independent validation.
- The metadata fields may share a source. Their agreement is not independent evidence.
- The SEG and RTSTRUCT annotations were used during this exploration and are no longer fully held out.
- Patient counts, including the `n_patients` columns in the tables, are collection-scoped identifiers, not verified unique individuals.
- Only text was compared. Agreement, plausibility and annotation overlap are not verified anatomical correctness.
- Conflict rates cover only series where both fields contain a recognised term, and depend on the coarse groups used.
- Collection documentation was read for context, not exhaustively: 17 TCIA pages plus the IDC descriptions. Data dictionaries, publications and supplementary files may hold more protocol detail.
- Approximate grid extents do not account for oblique cropping, padding and irregular series (32,275 series are outside the computed human set). They pool planes and derived volumes.
- Counts are series-level. They are not independent observations within patients, studies or collections.

## 11. Files

| File | Content |
|---|---|
| [body_part_vocabulary.csv](body_part_vocabulary.csv), [study_description_vocabulary.csv](study_description_vocabulary.csv), [series_description_vocabulary.csv](series_description_vocabulary.csv) | Every distinct value with counts, collections and recognised words |
| [collection_anatomical_context.csv](collection_anatomical_context.csv) | 72 collections |
| [anatomical_metadata_examples.csv](anatomical_metadata_examples.csv) | 90 rule-selected examples |
| [supporting/](supporting/) | Field combinations, pairwise relations, missing-tag sources, annotated anatomy, approximate grid extents (`physical_extent_*`), sequence terms, internal lexical quality control (`lexicon_review_*`) |
| [reference/](reference/) | DICOM Annex L terms, IDC tag mapping and SQL |
| [scripts/](scripts/) | 01, 02, 03, 04, 05, 06, run in that order with `.venvs/cohortchar-idc25/Scripts/python.exe -I`; 00 rebuilds the reference tables and needs the network |
| [figures/](figures/) | Six figures, PNG and SVG |
