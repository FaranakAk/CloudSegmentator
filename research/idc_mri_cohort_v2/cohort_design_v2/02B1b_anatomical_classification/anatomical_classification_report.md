# Provisional anatomical classification of IDC MRI: results (Step 2B.1b)

Population: IDC v25, 127,798 MR series, 8,264 collection-scoped patient identifiers (not verified unique individuals), 72 collections. All series are kept. The rules are described in [anatomical_classification_methodology.md](anatomical_classification_methodology.md).

**Status: final rules for this step, version 0.3.** All regions are metadata-based inferences. No image was viewed, and accuracy is unknown. Actual coverage will be checked in the quality control of selected cases.

**Version 0.3 changes 98 series** compared with the audited version 0.2, as expected from the [Step 2B.1c audit](../02B1c_interpretation_audit/audit_conclusions.md). All other series are identical in every column except the version number.

| Correction | Series | Patient ids | Version 0.2 | Version 0.3 |
|---|---:|---:|---|---|
| Polish "JB" in two CPTAC exams | 37 | 2 | Unresolved | Abdomen |
| ABDOMENPELVIS tag in two eay131 exams | 38 | 2 | Abdomen and pelvis | Unresolved, both as candidates |
| Coded exams "pe/6516" and "he/37280" | 23 | 2 | Abdomen | Unresolved, two candidates |

This is a **post-audit refinement, not validation**. The rules were changed because of the audit cases, so agreement with the audit cannot be used to judge version 0.3. Details: [version_comparison/](version_comparison/).

## 1. Main results

1. **A region is inferred for 126,656 series (99.1%).** 685 (0.5%) stay unresolved, and 457 (0.4%) are phantom or synthetic. High completeness is not accuracy.
2. **Two regions dominate.** Breast has 67.0% of series and pelvis 20.0%, mostly prostate MRI. Human series with any other region number 12,518, from 1,576 patient identifiers.
3. **28% of series rest on collection documentation alone** (36,176), almost all in ispy2 and acrin_6698. This is the largest block of series whose own metadata name no region.
4. **The rules override metadata in 1,939 series (1.5%).** Three patterns account for 1,406 of them: TSPINE tags in breast trials, a reused sarcoma protocol name, and EXTREMITY tags in breast screening.
5. **Rare regions rest on few patients.** Neck, chest and upper limb have 2, 5 and 10 human patient identifiers.

## 2. Regions

| Region | Series | % of all series | Human series | Human patient identifiers | Collections |
|---|---:|---:|---:|---:|---:|
| Breast | 85,632 | 67.0 | 85,632 | 4,644 | 15 |
| Pelvis | 25,556 | 20.0 | 25,556 | 1,636 | 29 |
| Head | 6,384 | 5.0 | 5,549 | 1,198 | 16 |
| Abdomen | 5,976 | 4.7 | 3,893 | 247 | 27 |
| Lower limb | 1,785 | 1.4 | 1,785 | 65 | 10 |
| Spine | 849 | 0.7 | 760 | 54 | 11 |
| Upper limb | 303 | 0.2 | 303 | 10 | 6 |
| Chest | 113 | 0.1 | 113 | 5 | 5 |
| Limb, not specified | 112 | 0.1 | 112 | 51 | 1 |
| Neck | 21 | <0.1 | 20 | 2 | 4 |

**Rows overlap.** 75 series have two regions and count in both rows, so the series column adds up to 126,731 instead of 126,656. Percentages use all 127,798 series. Human series include 19 from the cadaver collection; human patient identifiers exclude it. Other patient counts in this report include all object types unless stated.

**Two-region series have two different origins:**

| Basis | Abdomen + pelvis | Head + neck | Pelvis + lower limb | Neck + chest | Total |
|---|---:|---:|---:|---:|---:|
| Each region is named | 13 | 14 | 2 | 0 | 29 |
| One structure spans both (hip, brachial plexus) | 0 | 0 | 43 | 3 | 46 |

The second group follows from the taxonomy and should not be read as imaging of two whole regions. **Combined coverage is unverified in both groups.** Non-overlapping counts are in [region_combinations.csv](tables/region_combinations.csv), and counts per collection in [region_by_collection.csv](tables/region_by_collection.csv).

![Regions](figures/fig02_region_distribution.png)

**Several regions depend on one collection.** qin_sarcoma provides 87% of lower limb, 85% of chest and 78% of upper limb series. prostatex provides 72% of pelvis.

![Collections](figures/fig04_region_by_collection.png)

**Object types:** human 124,177, human cadaver 24, mouse 2,490, canine 650, synthetic 404, physical phantom 53. Mouse series make up 35% of the abdomen series, so human and animal data need to be reported separately.

### With and without constant tags

Some series have no other evidence than a tag that is the same in the whole collection (`constant_tag_only`). Leaving them out changes the picture mainly for mice and for unspecified limbs.

| Group and region | Series, all | Series, without | Patient ids, all | Patient ids, without |
|---|---:|---:|---:|---:|
| **Human, any region** | **123,629** | **123,112** | **7,788** | **7,777** |
| Breast | 85,632 | 85,362 | 4,644 | 4,641 |
| Pelvis | 25,553 | 25,538 | 1,636 | 1,635 |
| Abdomen | 3,893 | 3,763 | 247 | 240 |
| Limb, not specified | 112 | 10 | 51 | 5 |
| Head, neck, spine, chest, upper and lower limb | unchanged | | | |
| **Human cadaver, any region** | **19** | **19** | **2** | **2** |
| **Mouse, any region** | **2,369** | **286** | **363** | **48** |
| Abdomen | 2,083 | 0 | 315 | 0 |
| Head | 286 | 286 | 48 | 48 |
| **Canine, any region** | **639** | **639** | **57** | **57** |

Every abdominal mouse series depends on a constant tag. "Human" excludes the cadaver collection here, so pelvis differs by three series from the table above. All regions: [regions_by_object_with_without_constant_tag.csv](tables/regions_by_object_with_without_constant_tag.csv).

## 3. Imaging focus

### Inferred focus

A specific focus is inferred for 31,387 series (24.6%). Dedicated breast imaging has no separate focus.

| Focus | Series | Patient identifiers |
|---|---:|---:|
| Prostate | 22,536 | 1,421 |
| Brain | 5,162 | 900 |
| Thigh | 1,176 | 37 |
| Lumbar spine | 342 | 38 |
| Liver | 302 | 40 |
| Inner ear or auditory canal | 283 | 138 |
| Thoracic spine | 280 | 28 |
| Cervical spine | 248 | 21 |
| Kidney | 233 | 38 |

A series can have several foci. In 159 series the tag and the exam name differ on the focus within the same region, mostly on the spinal level. All foci: [imaging_focus.csv](tables/imaging_focus.csv).

### Reported but not adopted

A constant tag often names an organ. The rules do not adopt it as focus when other evidence describes the series, when the series is unresolved, or when the tag is the only evidence, but the reported value is kept.

| Organ in the constant tag | Series where it is not adopted |
|---|---:|
| Kidney | 955 |
| Liver | 856 |
| Uterus, cervix or ovary | 570 |
| Bladder | 232 |
| Prostate | 158 |
| Rectum | 27 |
| **Total** | **2,798** |

These organs may still be visible, since the tag usually names the tumour site. Use `reported_focus_tag` to search for them, not `inferred_imaging_focus`. Details: [reported_focus.csv](tables/reported_focus.csv).

## 4. Evidence

| Evidence type | Series | % |
|---|---:|---:|
| Tag and study agree | 54,965 | 43.0 |
| Collection protocol only | 36,176 | 28.3 |
| Tag only | 16,090 | 12.6 |
| Study text only | 11,237 | 8.8 |
| Series text, corroborated | 4,530 | 3.5 |
| Constant tag only | 2,600 | 2.0 |
| Tag and study, partial overlap | 847 | 0.7 |
| Series text over the other fields | 121 | 0.1 |
| Series text only | 90 | 0.1 |
| None (unresolved or not applicable) | 1,142 | 0.9 |

![Evidence](figures/fig03_evidence_by_region.png)

**Constant tag only** consists of 2,083 mouse series and 517 human series: tcga_brca 270, soft_tissue_sarcoma 102, tcga_kirc 79, tcga_lihc 51 and tcga_blca 15. Here the tag adds almost nothing beyond the tumour site. These series keep their own evidence type so that they can be treated as unresolved if preferred (section 8).

**Compared with reading BodyPartExamined alone** (human and animal series), the rules:
- give the same regions for 64.6%;
- add a region where the tag gives none for 33.0%;
- refine the tag for 1.0% and replace it for 0.9%;
- leave 0.5% unresolved.

## 5. Overrides and conflicts

A field counts as overridden if it names only regions other than the inferred ones.

| Source of the override | Series | Patient identifiers | Effect |
|---|---:|---:|---|
| TSPINE tag in ispy2 and acrin_6698 | 602 | 19 | Spine becomes breast |
| Sarcoma protocol name in qin_sarcoma | 505 | 5 | Exam name ignored, tag used |
| EXTREMITY tag in ea1141 | 299 | 12 | Limb becomes breast |
| Constant tag replaced by text | 230 | 36 | For example kidney becomes pelvis |
| Mouse mammary model name | 145 | 15 | Exam name ignored, tag used |
| Tag or import label in prostate_mri_us_biopsy | 80 | 27 | Becomes pelvis |
| Series text over other fields, no collection rule | 55 | 17 | Series text used |
| Smaller rules in ispy1 and upenn_gbm | 23 | 4 | Becomes breast or head |
| **Total** | **1,939** | **135** | |

Details: [collection_rule_usage.csv](tables/collection_rule_usage.csv) and [metadata_overrides.csv](tables/metadata_overrides.csv).

In 1,367 series from 22 collections, two fields name different regions with no overlap or nesting. Most are settled by a collection rule or by series text; 79 stay unresolved. A further 14 unresolved series combine a BREAST tag with an exam called "chest".

### Risk from collection-level rules

**One wrong collection rule would make all dependent series wrong together.** These errors would not be visible as conflicts, because the rule itself removes the conflict. The table shows the rules on which most human series depend.

| Rule and collection | Dependent series | Patient ids | % of collection | % with an annotation |
|---|---:|---:|---:|---:|
| Breast protocol, ispy2 | 20,332 | 490 | 68.4 | 9.0 |
| Breast protocol, acrin_6698 | 14,370 | 334 | 86.9 | 13.1 |
| Sarcoma protocol name ignored, qin_sarcoma | 1,713 | 15 | 79.0 | 0 |
| Brain collection, remind | 670 | 114 | 100 | 0 |
| TSPINE ignored, acrin_6698 | 578 | 18 | 3.5 | 19.2 |
| EXTREMITY or CHEST tag ignored, ea1141 | 516 | 20 | 9.2 | 0 |
| Schwannoma protocol, vestibular_schwannoma_seg | 308 | 154 | 63.6 | 100 |
| Breast collection, qin_breast_02 | 235 | 13 | 100 | 0 |

- **Breast protocol:** largest effect on counts, but based on a documented imaging protocol.
- **Sarcoma protocol name:** highest concern. It has no documentation and no annotation, and it supports most lower limb, upper limb and chest series in the table of section 2.
- **remind and qin_breast_02:** every series rests on the collection rule alone.

All rules: [collection_rule_dependence.csv](tables/collection_rule_dependence.csv).

![Overrides and unresolved](figures/fig05_overrides_and_unresolved.png)

## 6. Unresolved series

| Reason | Series | Patient identifiers | Main collections |
|---|---:|---:|---|
| No evidence | 265 | 35 | pdmr_bl0293_f563, eay131, acrin_nsclc_fdg_pet |
| Study names several regions | 285 | 20 | eay131, tcga_kirc, tcga_read |
| Tag and study conflict | 93 | 14 | cmb_brca, cmb_mml, cptac_ucec |
| Undocumented exam code | 23 | 2 | tcga_kirc, tcga_lihc |
| Whole-body station not named | 19 | 3 | cmb_mml, nlm_visible_human_project |

Candidate regions are stored for the groups "several regions", "conflict" and "undocumented code". tcga_read is fully unresolved and tcga_ov mostly (78%). **Dropping unresolved series would therefore remove whole collections**, although they carry little weight in series counts. Details: [unresolved_series.csv](tables/unresolved_series.csv).

## 7. Plausibility checks and review of examples

**Geometry.** 95,512 series could be assessed and 865 (0.9%) carry a flag. Most are thin slabs (414) or breast series longer than 350 mm (403), of which 326 are coronal. The limits are wide, so these checks would miss most wrong labels.

**Existing annotations (consistency only).** 12,917 series have one. Where a region was inferred, 12,892 share a region with the annotation and 7 do not. This high agreement supports little:
- **Selective.** Annotated series come mostly from breast, brain and prostate collections. Of the 36,176 protocol-only series, 11% have an annotation, and the sarcoma rule has none.
- **Presence only.** An annotated structure shows that something in the region is visible, not that the region is the main one or is covered.
- **Not independent.** Annotations were used in Step 2B.1a and helped to reveal patterns behind some rules.
- **Not transferable.** Annotated and other series of a collection can differ systematically, for example source series and derived series.

**The seven exceptions are informative.**
- Five belong to one cptac_ccrcc patient whose exam is named "PELVIS" but carries a kidney annotation. Other series of the patient's exams name the kidneys.
- One is a lung annotation in an abdominal exam.
- One is a set of cervical lymph nodes in a brachial plexus exam. It was grouped as spine because of the word "cervical", so the exception is probably not a wrong region.

No region was changed, because annotations are not a rule input. The first case did prompt the mixed-study caution. It marks **310 series from 29 patient identifiers** whose exam may cover more than its name says.

**Examples.** [representative_classification_examples.csv](representative_classification_examples.csv) holds 147 rows in 28 categories, chosen by fixed rules. I compared them with their metadata, and the outputs followed the written rules. The review led to one change: if tag and study name different targets, both are now kept.

Cases that need images:
- **qin_sarcoma, BREAST tag** (288 series, 2 patient identifiers): with a sarcoma protocol, this could be chest wall.
- **cmb_brca, BREAST tag and exam "MR_Chest"** (14 series): sequence names suggest breast MRI, but are not accepted as evidence.
- **cmb_brca, BRAIN tag and exam "Abdomen"** (19 unresolved series): sequence names suggest an abdominal exam, but no rule decides it.

## 8. Decisions needed

| # | Question | Suggestion |
|---|---|---|
| 1 | Do constant-tag series (517 human, 2,083 mouse) count as inferred or unresolved? | Keep them as a separate weak type until checked on images |
| 2 | Is a documented protocol enough for the 36,176 context-only series? | Yes, provisionally; check coverage in the final quality control |
| 3 | Should conflicts in the CMB collections get specific rules? | Not before image review |
| 4 | Are the ten regions detailed enough? | Yes; use the focus for organs |
| 5 | Is hip recorded as lower limb and pelvis? | Yes |

The Step 2B.1c audit addressed how the metadata are interpreted. Image checks are deferred to the final cohort quality control: [validation_proposal.md](validation_proposal.md).

## 9. Verification

| Check | Result |
|---|---|
| All 127,798 series present, in Step 2A order, with unchanged identifiers and metadata | pass |
| SeriesInstanceUID unique | pass |
| Second run gives a byte-identical file | pass |
| Every applied rule id is documented, and every collection rule is used | pass |
| Step 2A parquet hash unchanged | pass |
| Exactly the 98 planned series differ from version 0.2, in every column | pass |
| Rule tests: normal, ambiguous, conflicting, multi-region, collection-only, misleading and false substrings | pass |

All 57 tests pass. Eight are new: they check the three corrections, their limits to the named exams, and every path by which a tag could still decide the region of a coded exam. One earlier test expected two regions for ABDOMENPELVIS in eay131; it now uses another exam.

Parquet SHA-256:

| Version | SHA-256 | Status |
|---|---|---|
| 0.3 | `1e9b23356d86ff3087b1eb36fdbaa6df32ae88463b7f56996c9efeaab97e4713` | Current |
| 0.2 | `eeb65675f41cbe2e5caa7d6f46b55450690f4e7b4233b67445c264e81378845d` | Audited, kept in the [snapshot](../02B1c_interpretation_audit/classification_v0.2_snapshot/README.md) |
| 0.1 | `766ae3a43742d7376906982aba013e03e1bdf1352471a47ef8ac6bf978e53833` | Replaced; same regions as 0.2 |

## 10. Open points for cohort design and quality control

These points are recorded, not decided here.

| # | Point | Why it matters | Where to handle it |
|---|---|---|---|
| 1 | **qin_sarcoma tags are unverified** (15 patient ids) | The exam name is unreliable and the tag may have been set once per patient. The collection gives 1,547 of 1,777 lower limb, 237 of 303 upper limb and 96 of 108 chest series | Image check of any selected case |
| 2 | **Possible duplicates:** pseudo_phi_dicom_data (10 series) and tcga_kirc | Metadata and grid extents match for one exam. Some exams also appear twice within pseudo_phi_dicom_data | File comparison before both can enter a cohort |
| 3 | **Reported or inferred prostate focus** | "Pelvis without inferred prostate focus" has 3,017 series from 216 patient ids. 129 series from 9 of them (tcga_prad) carry the tag PROSTATE. Without these, 2,888 series from 207 patient ids remain | Definition of non-prostate pelvis in cohort design |
| 4 | **Combined coverage is unverified** | 75 human series have two inferred regions; for abdomen and pelvis only 13, from 4 patient ids. Names do not prove coverage | Quality control of selected cases |
| 5 | **Constant-tag assignments are weak** | 517 human series from 85 patient ids rest only on a tag that is the same in the whole collection | Keep separate in cohort design; image check if selected |

## 11. Limitations

- Accuracy is unknown. The tests show that the rules do what they say, not that the anatomy is right.
- Rules, tests and example review come from the same analyst (Claude), who had already seen the data. None of this is independent validation.
- Collection rules act on whole collections, so one wrong rule can affect many series at once (section 5). The breast protocol rule alone covers 34,702.
- Agreement between fields may come from a shared source.
- Regions say nothing about completeness of coverage, or about organs visible at the edge of the image.
- Series counts are dominated by repeated series. Patient counts are the better guide to variety.

## 12. Files

| File | Content |
|---|---|
| [idc_mri_anatomical_classification_provisional.parquet](idc_mri_anatomical_classification_provisional.parquet) | One row per series |
| [config/](config/) | Taxonomy, term rules, collection rules and decision rules (TOML) |
| [tables/](tables/) | 24 summary tables |
| [scripts/](scripts/), [tests/](tests/) | Code and tests |
| [version_comparison/](version_comparison/) | All differences between versions 0.2 and 0.3 |
| [figures/](figures/) | Five figures, PNG and SVG |
| [validation_proposal.md](validation_proposal.md) | Evaluation strategy |
| [Step 2B.1c](../02B1c_interpretation_audit/README.md) | Blinded audit, results and conclusions |
