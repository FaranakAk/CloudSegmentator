# Provisional anatomical classification of IDC MRI: results (Step 2B.1b)

Population: IDC v25, 127,798 MR series, 8,264 collection-scoped patient identifiers (not verified unique individuals), 72 collections. All series are kept. The rules are described in [anatomical_classification_methodology.md](anatomical_classification_methodology.md).

**Status: provisional.** Regions are inferred from metadata and documentation. No image was viewed, and accuracy is unknown.

**Version 0.2 changes no region.** A comparison of all 127,798 series with version 0.1 found identical regions, focus, evidence types and rules. Version 0.2 adds six columns: reported focus per field, the basis of multi-region results, and a marker for demoted tags. The focus column is now called `inferred_imaging_focus`.

## 1. Main results

1. **A region is inferred for 126,680 series (99.1%).** 661 (0.5%) stay unresolved, and 457 (0.4%) are phantom or synthetic. High completeness is not accuracy.
2. **Two regions dominate.** Breast has 67.0% of series and pelvis 20.0%, mostly prostate MRI. Human series with any other region number 12,430, from 1,570 patient identifiers.
3. **28% of series rest on collection documentation alone** (36,176), almost all in ispy2 and acrin_6698. This is the largest block of series whose own metadata name no region.
4. **The rules override metadata in 1,939 series (1.5%).** Three patterns account for 1,406 of them: TSPINE tags in breast trials, a reused sarcoma protocol name, and EXTREMITY tags in breast screening.
5. **Rare regions rest on few patients.** Neck, chest and upper limb have 2, 5 and 10 human patient identifiers.

## 2. Regions

| Region | Series | % of all series | Human series | Human patient identifiers | Collections |
|---|---:|---:|---:|---:|---:|
| Breast | 85,632 | 67.0 | 85,632 | 4,644 | 15 |
| Pelvis | 25,594 | 20.0 | 25,594 | 1,636 | 29 |
| Head | 6,384 | 5.0 | 5,549 | 1,198 | 16 |
| Abdomen | 6,000 | 4.7 | 3,917 | 246 | 27 |
| Lower limb | 1,785 | 1.4 | 1,785 | 65 | 10 |
| Spine | 849 | 0.7 | 760 | 54 | 11 |
| Upper limb | 303 | 0.2 | 303 | 10 | 6 |
| Chest | 113 | 0.1 | 113 | 5 | 5 |
| Limb, not specified | 112 | 0.1 | 112 | 51 | 1 |
| Neck | 21 | <0.1 | 20 | 2 | 4 |

**Rows overlap.** 113 series have two regions and count in both rows, so the series column adds up to 126,793 instead of 126,680. Percentages use all 127,798 series. Human series include 19 from the cadaver collection; human patient identifiers exclude it. Other patient counts in this report include all object types unless stated.

**Two-region series have two different origins:**

| Basis | Abdomen + pelvis | Head + neck | Pelvis + lower limb | Neck + chest | Total |
|---|---:|---:|---:|---:|---:|
| Each region is named | 51 | 14 | 2 | 0 | 67 |
| One structure spans both (hip, brachial plexus) | 0 | 0 | 43 | 3 | 46 |

The second group follows from the taxonomy and should not be read as imaging of two whole regions. Non-overlapping counts are in [region_combinations.csv](tables/region_combinations.csv), and counts per collection in [region_by_collection.csv](tables/region_by_collection.csv).

![Regions](figures/fig02_region_distribution.png)

**Several regions depend on one collection.** qin_sarcoma provides 87% of lower limb, 85% of chest and 78% of upper limb series. prostatex provides 72% of pelvis.

![Collections](figures/fig04_region_by_collection.png)

**Object types:** human 124,177, human cadaver 24, mouse 2,490, canine 650, synthetic 404, physical phantom 53. Mouse series make up 35% of the abdomen series, so human and animal data need to be reported separately.

### With and without constant tags

Some series have no other evidence than a tag that is the same in the whole collection (`constant_tag_only`). Leaving them out changes the picture mainly for mice and for unspecified limbs.

| Group and region | Series, all | Series, without | Patient ids, all | Patient ids, without |
|---|---:|---:|---:|---:|
| **Human, any region** | **123,653** | **123,113** | **7,786** | **7,775** |
| Breast | 85,632 | 85,362 | 4,644 | 4,641 |
| Pelvis | 25,591 | 25,576 | 1,636 | 1,635 |
| Abdomen | 3,917 | 3,764 | 246 | 238 |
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
| Tag and study agree | 55,003 | 43.0 |
| Collection protocol only | 36,176 | 28.3 |
| Tag only | 16,090 | 12.6 |
| Study text only | 11,200 | 8.8 |
| Series text, corroborated | 4,530 | 3.5 |
| Constant tag only | 2,623 | 2.1 |
| Tag and study, partial overlap | 847 | 0.7 |
| Series text over the other fields | 121 | 0.1 |
| Series text only | 90 | 0.1 |
| None (unresolved or not applicable) | 1,118 | 0.9 |

![Evidence](figures/fig03_evidence_by_region.png)

**Constant tag only** consists of 2,083 mouse series and 540 human series: tcga_brca 270, soft_tissue_sarcoma 102, tcga_kirc 101, tcga_lihc 52 and tcga_blca 15. Here the tag adds almost nothing beyond the tumour site. These series keep their own evidence type so that they can be treated as unresolved if preferred (section 8).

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
| No evidence | 302 | 37 | pdmr_bl0293_f563, eay131, acrin_nsclc_fdg_pet |
| Study names several regions | 247 | 18 | tcga_kirc, eay131, tcga_read |
| Tag and study conflict | 93 | 14 | cmb_brca, cmb_mml, cptac_ucec |
| Whole-body station not named | 19 | 3 | cmb_mml, nlm_visible_human_project |

Candidate regions are stored for the second and third groups. tcga_read is fully unresolved and tcga_ov mostly (78%). **Dropping unresolved series would therefore remove whole collections**, although they carry little weight in series counts. Details: [unresolved_series.csv](tables/unresolved_series.csv).

## 7. Plausibility checks and review of examples

**Geometry.** 95,512 series could be assessed and 865 (0.9%) carry a flag. Most are thin slabs (414) or breast series longer than 350 mm (403), of which 326 are coronal. The limits are wide, so these checks would miss most wrong labels.

**Existing annotations (consistency only).** 12,917 series have one. Where a region was inferred, 12,888 share a region with the annotation and 7 do not. This high agreement supports little:
- **Selective.** Annotated series come mostly from breast, brain and prostate collections. Of the 36,176 protocol-only series, 11% have an annotation, and the sarcoma rule has none.
- **Presence only.** An annotated structure shows that something in the region is visible, not that the region is the main one or is covered.
- **Not independent.** Annotations were used in Step 2B.1a and helped to reveal patterns behind some rules.
- **Not transferable.** Annotated and other series of a collection can differ systematically, for example source series and derived series.

**The seven exceptions are informative.**
- Five belong to one cptac_ccrcc patient whose exam is named "PELVIS" but carries a kidney annotation. Other series of the patient's exams name the kidneys.
- One is a lung annotation in an abdominal exam.
- One is a set of cervical lymph nodes in a brachial plexus exam. It was grouped as spine because of the word "cervical", so the exception is probably not a wrong region.

No region was changed, because annotations are not a rule input. The first case did prompt the mixed-study caution. It marks **332 series from 30 patient identifiers** whose exam may cover more than its name says.

**Examples.** [representative_classification_examples.csv](representative_classification_examples.csv) holds 141 rows in 27 categories, chosen by fixed rules. I compared them with their metadata, and the outputs followed the written rules. The review led to one change: if tag and study name different targets, both are now kept.

Cases that need images:
- **qin_sarcoma, BREAST tag** (288 series, 2 patient identifiers): with a sarcoma protocol, this could be chest wall.
- **cmb_brca, BREAST tag and exam "MR_Chest"** (14 series): sequence names suggest breast MRI, but are not accepted as evidence.
- **cmb_brca, BRAIN tag and exam "Abdomen"** (19 unresolved series): sequence names suggest an abdominal exam, but no rule decides it.

## 8. Decisions needed

| # | Question | Suggestion |
|---|---|---|
| 1 | Do constant-tag series (540 human, 2,083 mouse) count as inferred or unresolved? | Keep them as a separate weak type until checked on images |
| 2 | Is a documented protocol enough for the 36,176 context-only series? | Yes, provisionally; check coverage in the final quality control |
| 3 | Should conflicts in the CMB collections get specific rules? | Not before image review |
| 4 | Are the ten regions detailed enough? | Yes; use the focus for organs |
| 5 | Is hip recorded as lower limb and pelvis? | Yes |

The audit in Step 2B.1c addresses how the metadata are interpreted. Image checks are deferred to the final cohort quality control: [validation_proposal.md](validation_proposal.md).

## 9. Verification

| Check | Result |
|---|---|
| All 127,798 series present, in Step 2A order, with unchanged identifiers and metadata | pass |
| SeriesInstanceUID unique | pass |
| Second run gives a byte-identical file | pass |
| Every applied rule id is documented, and every collection rule is used | pass |
| Step 2A parquet hash unchanged | pass |
| Rule tests: normal, ambiguous, conflicting, multi-region, collection-only, misleading and false substrings | pass |

All 49 tests pass, including tests of the new columns. In version 0.1 a test showed that the head rule matched "headroom". In version 0.2 one new test had a wrong expectation and was corrected. Neither changed the output.

Parquet SHA-256, version 0.2: `eeb65675f41cbe2e5caa7d6f46b55450690f4e7b4233b67445c264e81378845d`. Version 0.1, replaced: `766ae3a43742d7376906982aba013e03e1bdf1352471a47ef8ac6bf978e53833`.

## 10. Limitations

- Accuracy is unknown. The tests show that the rules do what they say, not that the anatomy is right.
- Rules, tests and example review come from the same analyst (Claude), who had already seen the data. None of this is independent validation.
- Collection rules act on whole collections, so one wrong rule can affect many series at once (section 5). The breast protocol rule alone covers 34,702.
- Agreement between fields may come from a shared source.
- Regions say nothing about completeness of coverage, or about organs visible at the edge of the image.
- Series counts are dominated by repeated series. Patient counts are the better guide to variety.

## 11. Files

| File | Content |
|---|---|
| [idc_mri_anatomical_classification_provisional.parquet](idc_mri_anatomical_classification_provisional.parquet) | One row per series |
| [config/](config/) | Taxonomy, term rules, collection rules and decision rules (TOML) |
| [tables/](tables/) | 24 summary tables |
| [scripts/](scripts/), [tests/](tests/) | Code and tests |
| [figures/](figures/) | Five figures, PNG and SVG |
| [validation_proposal.md](validation_proposal.md) | Evaluation strategy |
| [Step 2B.1c](../02B1c_interpretation_audit/README.md) | Blinded audit package |
