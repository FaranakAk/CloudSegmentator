# Selection of an acquisition-diverse IDC MRI cohort for comparative segmentation evaluation

**Action Item 3 | Scientific report | 14 December 2026 (Kingston, Ontario)**

**Faranak Akbarifar — Perk Lab, Queen’s University**

**Status:** Cohort locked; segmentation evaluation has not started.

*Revised on 15 December 2026 for the public repository package. The wording on training-source provenance was made precise, an AI-use statement was added, and section 9 was updated to the package's actual verification status. No result, record or decision changed.*

## Executive summary

We established a reproducible, acquisition-diverse cohort of MRI examinations from the NCI Imaging Data Commons (IDC) for comparing TotalSegmentator MRI, MRSegmentator, VIBESegmentator and IMPACT-Seg. The study will assess inter-model agreement, available uncertainty measures and technical performance rather than accuracy against a reference segmentation. The selection process was informed by model training characteristics, the full IDC MRI inventory, anatomical and acquisition metadata, and practical input compatibility. The design and randomized selection were frozen before retrieval; technical and anatomical quality control (QC) was completed before any segmentation inference.

The final cohort comprises **44 collection-scoped patient identifiers, 64 MRI volumes, 20 same-study axial T1/T2 pairs and 22 IDC collections**. Abdomen and non-prostate pelvis each contribute 22 patients and 32 volumes. Within every acquisition category, half of the patients come from IDC collections with a documented or inferred correspondence to TotalSegmentator MRI training sources (“source collections”) and half from other collections. This is collection-level provenance: it does not confirm that any selected series was used in training, nor that any other series is training-independent. Each anatomical region contributes 10 axial T1/T2 pairs and 12 independent non-axial acquisitions. This deliberately balanced design provides acquisition diversity but is not a proportional sample of the entire IDC population.

Three findings are especially relevant to the subsequent segmentation study. First, documented overlap between IDC and model training datasets cannot be resolved to exact DICOM series using the released metadata. Second, anatomical and geometry metadata alone are insufficient: one technically incomplete volume and five anatomically mismatched volumes were replaced under the predefined order. Third, the geometry of IMPACT-Seg's internal grid is estimated to omit part of 24 final volumes (37.5%), with the largest loss approximately 16%. This requires an explicit spatial-domain strategy during evaluation.

The final lock is `idc-mri-cohort-C-lock-1`. All 64 active volumes passed automated technical QC and were accepted following researcher-directed, AI-assisted visual screening; all 20 pairs were accepted. Visual screening is not expert radiological validation. No segmentation performance information was used to select or reject a case.

## 1. Scientific objective and workflow

The objective was to select a manageable collection of real IDC MRI images that permits a meaningful comparison of four general-purpose segmentation systems. The intended analyses include model-to-model agreement on harmonized anatomical labels; differences in agreement between acquisition types, anatomical regions and collection-level training-source provenance groups; within-patient T1/T2 comparisons; and technical feasibility, failures and uncertainty. We do not have expert reference masks for this cohort and therefore cannot establish which model is anatomically most accurate.

The workflow was deliberately staged: (1) characterize models and training datasets; (2) inventory IDC MRI; (3) infer anatomy with explicit uncertainty; (4) characterize relevant image types, geometry and acquisitions; (5) design and freeze a patient-level sampling procedure; (6) retrieve, reconstruct and QC the selected images; (7) replace only cases that fail predefined criteria; and (8) lock the final evaluation inputs. Population-wide metadata characterization was stopped when it was sufficient for selection. Remaining questions about actual image content were handled on selected cases rather than through a separate exhaustive validation study.

## 2. Model and training-dataset characterization

We examined the primary model publications, released repositories, checkpoint configurations, local inference implementations, dataset metadata and available fold splits. The investigation distinguished hard technical requirements, documented training characteristics, recommended usage, empirical evidence and inference. Unreported training properties were kept unknown rather than treated as exclusion criteria. [S1]

| Model | Pinned implementation and checkpoint | Main relevance to the cohort |
|---|---|---|
| TotalSegmentator MRI | 2.18.0; `total_mr`, tasks 850/851; v2.5.0-weights, one fold | Broad MRI anatomical and acquisition scope; IDC-sourced images documented in its training data, traceable only to collection level |
| MRSegmentator | 2.0.0; v1.2.0 weights, five folds | Torso model; Dixon and abdominal MRI prominent in training; sagittal imaging is a documented concern |
| VIBESegmentator | Model ID 100; TPTBox 1.1.0; three folds | Torso model; cohort Dixon, additional contrasts and spine imaging; some labels extend to compartment boundaries |
| IMPACT-Seg | KonfAI 1.9.0; `fine-3d`, five folds | Head/neck and torso scope; mixed CT/MRI training, including a subset of TotalSegmentator MRI; fold-disagreement output |

The implementations accept single-channel 3D inputs and use computational reorientation and image normalization. Their target grids differ: TotalSegmentator and MRSegmentator use 1.5 mm isotropic spacing; VIBESegmentator uses approximately 1.406 × 1.406 × 3 mm; IMPACT-Seg uses 1.5 × 1.5 × 2 mm. Internal preprocessing must be preserved and documented; acquisition plane is not the same as computational reorientation. Only IMPACT-Seg exposes a documented fold-disagreement map in the characterized default pipelines. Other uncertainty estimates require explicit definition and implementation before comparison.

### 2.1 Potential training overlap

The released TotalSegmentator MRI v2 dataset metadata identify 127 IDC-sourced MRI images: 111 in training and 16 in test. The accompanying paper reports 116 IDC images, a discrepancy retained in the evidence record. Linking the released IMPACT-Seg split files to the TotalSegmentator metadata identifies 95 IDC-sourced images among 374 reused TotalSegmentator MRI training volumes; each occurs in the training partition of at least four of its five folds. Eighty-four of these 95 were also in the TotalSegmentator training partition and 11 in its test partition. The union of the two documented IDC-linked training image-ID sets is therefore 122 dataset image IDs (111 + 95 − 84), not necessarily 122 distinct DICOM series or a bound on all possible training overlap.

Eighteen source collections were identified in IDC v25 (15 documented, three inferred collection correspondences). Their exact training-series UIDs could not be established from the released files reviewed. We therefore retained the collections, rather than excluding all their images, and used collection provenance as a sampling characteristic. A case from these collections is not confirmed to have been used in training, and a case outside them is not proven training-independent. No IDC MRI training overlap was documented for MRSegmentator or VIBESegmentator in the material reviewed; absence of documentation does not establish absence of overlap. The newer TotalSegmentator v3 dataset is not used for the pinned comparison.

The models also share annotation and training lineage. TotalSegmentator MRI used MRSegmentator drafts for some structures; MRSegmentator and VIBESegmentator used TotalSegmentator-derived labels in their development; IMPACT-Seg reused TotalSegmentator MRI labels and model-generated labels. Agreement may reflect shared annotation conventions or correlated errors. It must not be interpreted as independent confirmation of anatomical accuracy.

## 3. IDC population and anatomical characterization

### 3.1 Reproducible inventory

The inventory used IDC **v25**, `idc-index==0.13.7`, `idc-index-data==25.1.1`, and a dedicated Python 3.12.10 environment. The patch-level index pin matters: an earlier index package reporting the same major IDC release contained different counts and lacked relevant geometry fields. The series index, MR metadata, volume geometry and contrast tables were joined by SeriesInstanceUID; all series were preserved. Independent IDC MCP queries matched the local extraction in 74 comparison checks. [S2]

| Full population | Count |
|---|---:|
| MR series | 127,798 |
| Imaging studies | 16,858 |
| Collections | 72 |
| Collection-scoped patient identifiers | 8,264 |
| Distinct raw PatientID values | 8,175 |
| DICOM instances | 15,232,506 |
| Total indexed size | 4.83 TB (decimal) |

Eighty-nine raw PatientID values occur in two collections. Neither patient-count convention verifies biological identity. We use collection-scoped IDs and additional suspected-duplicate groupings for sampling.

Metadata completeness varied: BodyPartExamined was present in 66.8% of series, SequenceName in 51.4%, PatientAge in 53.4% and a non-empty ContrastBolusAgent in 31.9%. Missing contrast information does not imply an unenhanced acquisition. IDC geometry checks passed for 76.1% of MR series, failed for 21.3%, were indeterminate for 0.6%, and were unavailable for 2.0%. Orientation was unavailable for 30,556 series (23.9%); missing geometry information or a failure flag does not automatically imply that a series is unusable. Duplicate slice positions and non-uniform spacing frequently occur together and may reflect multiple volumes in one series.

### 3.2 Anatomy: practical inference, not ground truth

Anatomical terms were explored across BodyPartExamined, StudyDescription and SeriesDescription, using collection protocol documentation to interpret missing or misleading values. At least one field named a region in 91,778 series (71.8%); 36,020 series lacked a recognized anatomical word. Most of the latter were from two related breast trials. Among the 67,266 series where tag and study description both named a region, 94.9% agreed and 1.7% had no overlap. Agreement does not ensure accuracy: for example, 602 of 737 TSPINE-tagged series belonged to breast trials. [S3]

A deterministic rule-first classifier recorded inferred region, imaging focus, reported values, evidence type and candidate regions separately. It allowed multi-region assignments and unresolved anatomy; collection context supported inference but was not equated with tumor location or verified image coverage. Grid size and existing annotations provided contextual checks rather than direct proof of tissue coverage. Subject/object type was classified separately from anatomy. No segmentation model was used to infer anatomy. [S4]

The provisional version 0.2 was assessed through a blinded AI-assisted metadata interpretation audit: a purposive sample of 150 distinct metadata combinations from 53 collections, covering 1,650 associated series, was independently interpreted without showing classifier outputs. The results were 122 exact region matches, eight joint abstentions, two entirely different region assignments, two partial region differences, six reviewer-only abstentions and ten classifier-only abstentions. All 85 high-certainty reviewer assignments matched. Exact agreement was 122/126 (96.8%) among cases where both sides gave a region, not a population accuracy estimate. The audit used the same metadata and no actual images. It was enriched for difficult cases and had one AI reviewer. [S5]

The audit motivated three narrowly scoped post-audit refinements: 37 CPTAC series with the Polish exam abbreviation JB became abdomen; 38 ambiguous ABDOMENPELVIS-tagged series became unresolved with both candidates retained; and 23 series with undocumented exam codes became unresolved. Version 0.3 changed exactly 98 series, leaving 126,656 with inferred regions, 685 unresolved and 457 phantom/synthetic series not assigned a human anatomical region. These corrections were made using the audit, so the original audit cannot be interpreted as independent validation of v0.3.

### 3.3 Relevant human population

The human non-cadaver subset contains 124,177 series and 7,805 collection-scoped patient identifiers. Anatomical counts overlap. Breast and pelvis dominate, with pelvic imaging largely prostate-focused. The working target was narrowed to the shared torso domain of the four models rather than reproducing the overall IDC anatomical distribution. [S4]

![Figure 1. Human MRI anatomical distribution inferred from metadata; overlapping regional counts.](figures/01_anatomical_distribution.png){width=6.4in}

## 4. Integrated technical and acquisition characterization

The remaining metadata investigations were combined rather than creating separate comprehensive classifiers. Existing IDC geometry checks were reused; transparent rules characterized image representation, volume organization, acquisition plane, weighting, sequence family, Dixon components, fat suppression and contrast state. These are distinct attributes: a T1-weighted GRE acquisition may also be Dixon. Unknown values were retained. Acquisition plane was derived from the measured slice normal where available, with the nearest axis and obliquity retained; series descriptions provided provisional plane evidence when geometry was unavailable. [S6]

Targeted DICOMweb metadata retrieval for 270 series (140 failing series with instance-position inspection and 130 other series) clarified consequential failure patterns without pixel downloads. Among 60 sampled series with repeated positions, 41 separated into regular volumes and 14 more separated with remaining spacing or missing-slice issues. All 20 sampled orientation-only failures appeared to be regular volumes within small rounding differences. Among 30 sampled irregular-spacing cases, 23 had gaps that were multiples of slice spacing, suggesting missing slices. These are purposive sample findings, not population estimates. In eay131, 516 of 901 primary-domain series had irregular spacing. We prioritized single-volume candidates and did not need multi-volume splitting in the final cohort.

| Working population | Human series | Patient IDs | Conventional regular-volume candidate patient IDs | Of these, outside the 18 source collections |
|---|---:|---:|---:|---:|
| Abdomen | 3,893 | 247 | 213 | 45 |
| Non-prostate pelvis | 2,888 | 207 | 188 | 134 |
| Chest | 108 | 5 | 4 | 3 |
| Prostate focus (secondary) | 22,536 | 1,421 | 1,414 | 1,411 |
| Spine (secondary) | 760 | 54 | 48 | 15 |

“Regular-volume candidate” includes presumed recoverable orientation-rounding cases. These are not confirmed usable images before selected-case QC. Patient counts overlap across regions.

![Figure 2. Candidate availability and collection-level training-source provenance.](figures/02_candidate_availability.png){width=6.4in}

The abdomen and non-prostate pelvis supported substantial patient diversity and relevant common labels. Chest imaging offered only four technically promising patient IDs, with much of the candidate series count attributable to one sarcoma patient. Dedicated prostate imaging and spine imaging were deferred because of restricted fields of view and limited or non-equivalent common labels. Non-prostate pelvic MRI is important despite the lack of model labels for uterus, cervix, ovaries and rectum: meaningful comparisons remain possible for shared structures such as bladder, pelvic bones and selected muscles. Dedicated breast, brain and extremity imaging were outside the chosen initial common-domain comparison.

Training provenance was confounded with anatomy and acquisition: 168/213 (79%) abdominal and 54/188 (29%) non-prostate pelvic regular-volume candidate patient IDs belonged to source collections. Of the 45 abdominal IDs outside them, 28 belonged to eay131. Excluding all source collections would severely reduce abdominal diversity. Acquisition weighting, orientation and resolution were also related; median abdominal spacing was 3 mm for T1 versus 7 mm for T2 in the integrated regular-volume candidate population. Contrast and fat suppression were frequently unknown; vendor and field strength were closely linked to collection. These factors were not separately balanced.

## 5. Sampling frame and design

The candidate sampling frame applied human non-cadaver status, abdominal/non-prostate pelvic anatomy (including relevant unresolved candidates), conventional anatomical acquisition and minimum eight slices. Both reported and inferred prostate focus were considered. Localizers, projections, diffusion/ADC, subtraction, fat-only Dixon, MRCP and other specialized/non-anatomical representations were deferred or excluded as specified in the frame. Unknown contrast or fat-suppression status was not an exclusion. Suspected duplicates were addressed using existing study, series and geometry metadata, not asserted as pixel-confirmed duplicates at this stage. Eight suspected duplicate examinations were affected; 88 series in ten studies were removed from the frame. [S7]

| Frame step | Series | Patient IDs |
|---|---:|---:|
| All IDC MRI | 127,798 | 8,264 |
| Human, excluding cadavers | 124,177 | 7,805 |
| Abdomen/non-prostate pelvis or unresolved candidate | 7,105 | 420 |
| After out-of-scope image type filters | 5,050 | 417 |
| One volume, presumed recoverable or splittable | 4,512 | 406 |
| At least eight slices | 4,470 | 405 |
| Suspected duplicate handling | 4,382 | 403 |

The final frame includes 536 studies and 26 collections. The primary tier has 3,362 series from 356 patient IDs (3,099 series pass all IDC geometry checks; 263 are presumed orientation-rounding recoverable). The conditional tier has 564 series from 147 IDs requiring specific checks, and the fallback tier 456 series from 227 IDs requiring potential splitting. Patients may contribute to multiple tiers. Selection prioritized the primary tier.

![Figure 3. Key stages from the full population to the locked cohort.](figures/03_selection_flow.png){width=6.4in}

### 5.1 Why a hybrid design?

Three alternatives were evaluated using the joint availability of anatomy, T1/T2, plane, same-study overlap, provenance and collection contributions. Candidate axial T1/T2 pairs with at least 80% shared superior–inferior extent were available for 148 abdominal and 115 pelvic patient IDs; 22 and 86 respectively were outside identified source collections. The overlap threshold is relative to the shorter volume and does not establish equivalent organ coverage. A collection cap of five yielded a feasible balance between collection diversity and replacement availability.

| Design | Patients | Volumes | Pairs | Non-axial volumes | Model–volume runs |
|---|---:|---:|---:|---:|---:|
| A: single-series | 48 | 48 | 0 | 24 | 192 |
| B: same-study pairs | 32 | 64 | 32 | 24 | 256 |
| C: hybrid (chosen) | 44 | 64 | 20 | 24 | 256 |

Design C combines within-patient T1/T2 comparisons with greater independent patient and non-axial diversity than the fully paired alternative. A simulated 30% independent patient QC failure rate still allowed approximately 98% of draws to fill every slot; at 56 patients, success fell to about 67% under the same provenance requirements. Actual failure may be correlated within collections. The cohort size is a feasibility and workload decision, not a formal power calculation. The six-patient single-series strata support exploratory descriptions rather than reliable separate inference.

### 5.2 Frozen randomized procedure

The design specified equal anatomy, weighting and provenance quotas; 10 axial T1/T2 pairs and 6 + 6 independent non-axial patients per region (coronal abdomen, sagittal pelvis); one study per selected patient; and at most five patients per collection across the cohort. Source and inferred-source collections were combined for allocation but distinguished in the underlying records.

The algorithm first shuffled patients within each collection, then considered patients in rounds by within-collection rank with randomized collection order. It assigned patients to eligible quota slots under the cap, allowing reassignment through an augmenting-path procedure to avoid blocking scarce slots. After patient selection, it randomly chose a qualifying study, an acquisition-variant group (contrast, fat suppression, Dixon component) and a series. For axial pairs, it chose compatible T1 and T2 series from the same study using the overlap criterion. Study and variant grouping reduced the influence of collections or examinations containing many repeated dynamic acquisitions. This strategy deliberately spreads the cohort over collections rather than giving every patient equal inclusion probability. In 5,000 simulations, nine patients in small collections were selected with estimated probability ≥95%; the median was 7% among 329 Design-C-eligible IDs.

The finalized frame, protocol, selection code and seed were frozen at commit `fe0f510a318c32787878dc6e72a46161c28d11aa`. The seed was derived from the frame SHA-256 rather than chosen for a desirable result. One draw filled all slots, considering 66 patients and selecting 44. The original draw, ranked alternatives and reserves were preserved. Replacements first sought an eligible alternative in the same study, then another study from the same patient, then a ranked reserve with matching slot and provenance, within all caps and uniqueness constraints. Conditional or splittable cases were not needed. No constraint was relaxed. [S8, S9]

## 6. Retrieval, reconstruction and pre-inference QC

The selected DICOM series were retrieved from the public IDC v25 AWS source. File sizes and MD5 checksums were checked against the source. Conversion produced single-volume NIfTI without resampling, cropping, reorientation or intensity change; a second converter confirmed voxel values. Final maximum voxel displacement was 0.00217 mm. The active cohort contains 3,108 DICOM files (1.23 GB decimal) and 64 NIfTI files (0.56 GB). All four pinned model readers loaded every active volume; this does not establish successful inference. Final pairs share 88.26–100% of the shorter superior–inferior extent and the same study and FrameOfReferenceUID. [S8, S10]

The frozen QC protocol required the assigned anatomical region, meaningful coverage of at least one prespecified directly comparable structure, suitable conventional acquisition, a valid reconstructed volume, no confirmed missing internal slices, correct identity, no identical pixel data and model-reader compatibility. Paired acquisitions additionally required shared meaningful coverage of at least one qualifying structure. Moderate artifacts, pathology, surgery, restricted field of view and anatomical displacement were not automatic reasons for rejection. No case was reviewed using segmentation outputs.

Visual screening used standardized acquired-slice and reconstructed cross-sectional montages, with matched sheets for T1/T2 pairs. Anonymous codes omitted intended region and collection provenance. A blinded AI-assisted workflow assessed 64 initial volumes and 20 pairs in ten batches; five replacement volumes and two replacement pairs were screened in a further batch. Template completeness, identifiers, inspection records and category consistency were checked, followed by unblinding and targeted visual review of mismatches and uncertainties. The final researcher decisions were recorded separately from AI recommendations. A total of 69 volumes and 22 pairs underwent visual screening; the technically rejected MR052 was replaced before this stage. Sampled-slice assessment and one AI-review workflow cannot establish expert anatomical accuracy.

### 6.1 QC-driven replacements

| Stage | Failure | Rejected | Replacement |
|---|---|---|---|
| Technical | Alternate slices missing despite regular gaps | MR052 (PAIR14 T1) | MR065, next-ranked same-study T1; original T2 retained |
| Visual | Predominantly right thigh, not pelvis | MR023 + MR064 (PAIR19) | MR066 + MR067 (PAIR21), tcga_blca |
| Visual | Bilateral thighs, not pelvis | MR038 + MR054 (PAIR11) | MR068 + MR069 (PAIR22), cmb_crc |
| Visual | Predominantly abdomen, not pelvis | MR048 | MR070, cmb_crc |

The initial automated spacing check missed MR052 because its gaps were regular. The frozen no-missing-slices criterion was already in place; an explicit detection test was added after the draw and applied to all selected cases. Corroborating evidence included 10 mm slice thickness with 20 mm positions, alternating instance numbers and a corresponding complete acquisition in the same study. This is disclosed as a post-draw implementation correction, not a new scientific exclusion. In future, a deliberately gapped acquisition should not be rejected solely from spacing-to-thickness ratio without corroboration.

Five other volumes failed anatomical region eligibility. No eligible same-patient alternative remained without a rejected series for these slots, so the frozen reserve order supplied three replacement patients. The four thigh volumes illustrate examination-level metadata errors in cptac_sar; its third selected patient was retained because the pelvic images passed review. MR048's abdominal images were not reassigned to a different slot. All replacements passed technical and visual QC. MR070 was accepted after targeted review established meaningful bladder coverage; its restricted field of view and uncertain examination focus were retained. Overall, six of 64 original volumes (9.4%) were replaced, affecting four sampling slots and three patient identities. The initial design, quotas, provenance and collection cap remained intact.

## 7. Final locked cohort

| Region and acquisition | Patients | Volumes | Source-collection / other-collection patients |
|---|---:|---:|---:|
| Abdomen, axial T1/T2 pair | 10 | 20 | 5 / 5 |
| Abdomen, coronal T1 | 6 | 6 | 3 / 3 |
| Abdomen, coronal T2 | 6 | 6 | 3 / 3 |
| Pelvis, axial T1/T2 pair | 10 | 20 | 5 / 5 |
| Pelvis, sagittal T1 | 6 | 6 | 3 / 3 |
| Pelvis, sagittal T2 | 6 | 6 | 3 / 3 |
| **Total** | **44** | **64** | **22 / 22** |

![Figure 4. Locked cohort allocation; counts are MRI volumes.](figures/04_final_allocation.png){width=6.4in}

The cohort has 44 distinct collection-scoped patient identifiers, 44 distinct studies, 64 distinct SeriesInstanceUIDs and pixel hashes, and 20 same-study T1/T2 pairs. It contains 22 collections; tcga_blca contributes five patients and cmb_crc four, with the remainder contributing at most three each. The 22 source-collection and 22 other-collection patients each contribute 32 volumes. These groups differ in collection-level provenance only, not in confirmed series-level training exposure. [S9, S10]

| Acquisition characteristic | Abdomen (32 volumes) | Pelvis (32 volumes) |
|---|---:|---:|
| 1.5 T / 3 T | 28 / 4 | 24 / 8 |
| Siemens / GE / Philips / Canon-Toshiba | 13 / 13 / 5 / 1 | 14 / 6 / 10 / 2 |
| 2D / 3D acquisition | 19 / 13 | 29 / 3 |
| Median slice spacing (range), mm | 6.0 (1.5–10) | 5.2 (1.5–8) |
| Post-contrast / pre-contrast by name | 10 / 3 | 3 / 1 |
| Unknown contrast state or agent without timing | 19 | 28 |

The final visual screening recorded abdomen only in 28 volumes, pelvis only in 29, and both in seven; all include their intended region. Thirty-four had none or mild artifacts, and 30 moderate artifacts; none was rated severe. Fifty-three were broad regional, eight organ-focused and three uncertain in imaging focus. Nine of 12 sagittal pelvic volumes are less than 180 mm wide. Three abdominal pairs (PAIR02, PAIR10 and PAIR14) have large superior–inferior organ displacement of uncertain cause. They were retained because meaningful shared structures remain and direct inter-model agreement can be calculated separately within each image.

## 8. Findings and limitations for subsequent evaluation

**Spatial validity:** Geometry-based reader checks estimate that IMPACT-Seg covers less than 99% of the native grid in 24 of 64 volumes, with a minimum of 84.09% (MR069). This is a preprocessing finding, not a measured segmentation error. Before comparing masks, derive and verify the actual valid native-space domain for each model; use their intersection for the primary fair comparison and report coverage loss separately. Do not treat unprocessed regions as confident background or hide the loss by reporting only masked agreement.

![Figure 5. Geometry-based IMPACT-Seg coverage-loss estimate on the 64 locked volumes.](figures/05_impactseg_coverage.png){width=6.4in}

**Label correspondence:** The initial common-organ comparison should be based on exact anatomical scope, using the independently progressing anatomical label correspondence work. VIBESegmentator includes aortic wall and compartment-based boundaries and uses a combined bowel label; IMPACT-Seg's iliac labels are limited to common iliac vessels. Do not directly compare approximate labels as though definitions were identical. No model supplies uterus, cervix, ovary or rectum as a dedicated label in the pinned comparison. Partial visibility, uncertain small structures and surgically absent structures need explicit evaluation conventions. Do not equate two empty masks with perfect anatomical performance.

**Analysis:** Use patient-aware aggregation and report actual contributing cases per structure and model pair. Within-patient T1/T2 comparisons should compare agreement statistics for each acquisition rather than directly overlap masks across unregistered acquisitions. Acquisition weighting and slice spacing, anatomy and non-axial plane, and provenance and collection are confounded. The balanced cohort is suited to exploratory comparative analysis, not population-weighted estimates, causal effects or definitive rankings of model accuracy. Small subgroups, possible unresolved overlap in training data, shared model lineage and non-expert visual screening remain limitations.

**Implementation:** VIBESegmentator rescales inputs with maxima above 10,000 in three active volumes (MR040, MR053, MR061). Common DICOM rescale information was recorded but not applied in MR002, MR020, MR037 and MR050, as specified in the frozen protocol. Review these implementation details before evaluation, recording any required changes prospectively. Technical failures after locking should remain evaluation outcomes rather than triggers for selecting a more favorable cohort.

## 9. Reproducibility and scientific closure

The lock record is `idc-mri-cohort-C-lock-1` (IDC v25, Design C). It was created at 2026-12-15 04:30:33 UTC (14 December local time). Only the 64 rows of `cohort_lock_manifest.csv` define evaluation data. The six rejected and superseded series are retained separately for provenance and must not be processed as evaluation cases. The manifest includes UIDs, pixel hashes, NIfTI hashes, per-series DICOM hashes and source-license information. The lock SHA-256 is `66d7a24027030da5ca2c21c210dcd6f0418d103973ac474dc5b8733fab2336dd`. The local Step 5 checkpoint is `878735b840797db721d447a56e3f0f5b33e6f91e` as reported by the local execution records. [S9, S10]

For this report, the lock JSON and five supplied locked record files were rehashed against the lock. The final manifest and technical/visual QC tables were checked for active counts, allocations, uniqueness, acceptance and reader compatibility. No evaluation segmentation has been generated. The cohort development phase is closed; the next work is a prespecified agreement and uncertainty evaluation against the lock.

The scripts, configuration, pinned environment specifications, evidence, intermediate summary tables, frozen sampling frame, selection seed, draw and replacement records, final lock and source attribution are published as a research package in a dedicated branch of the CloudSegmentator repository fork. The package README gives a minimal route to retrieve and verify the locked inputs and a separate route to regenerate the selection. On the study machine, with the study's existing environments, the following checks passed for the package:
- the lock, locked records and freeze manifest;
- the 64 DICOM series hashes and 64 NIfTI hashes of the locked volumes, against the study's own retrieved and converted files;
- byte-identical regeneration of the five intermediate tables that lead to the sampling frame;
- an exact replay of the draw and both replacement rounds, ending in the lock.

**Not yet tested:**
- installation from the pinned specifications on a fresh machine;
- retrieval and conversion in a fresh environment;
- the model-reader checks outside the study environments.

The package distinguishes exact replay of the recorded QC decisions from re-performing the subjective visual review. A new AI-assisted or human review may reach different decisions.

## 10. Use of AI assistance

AI tools assisted this work: Claude (Anthropic) and ChatGPT (OpenAI). They helped with implementation (scripts, checks and packaging), scientific review of designs and records, documentation, the blinded metadata interpretation audit, and the visual QC screening of montages.

AI screening was used as structured screening, not as expert anatomical validation. Neither the audit nor the visual screening is expert radiological review. The researcher directed the work and reviewed AI output, made and approved every scientific decision (including all QC acceptances and rejections), and takes responsibility for this contribution.

## Source and evidence map

The report synthesizes the project's approved investigations and final records, not a new external literature search. Primary-publication and model-repository citations are maintained in the Step 1 source and evidence files. The following paths are relative to the local `cohort_design_v2/` project root; include these records or verified equivalents in the collaborator package.

| Ref. | Project source |
|---|---|
| S1 | `01_model_characterization/model_characterization_report.md`, `model_characterization_matrix.csv`, `sources.md`, `training_dataset_inventory.csv`, per-model evidence and split linkage |
| S2 | `02A_population_inventory/population_inventory_report.md` and inventory/environment records |
| S3 | `02B1a_anatomical_metadata_exploration/anatomical_metadata_report.md` |
| S4 | `02B1b_anatomical_classification/anatomical_classification_report.md` (v0.3), methodology; human region and imaging-focus summary tables |
| S5 | `02B1c_interpretation_audit/audit_report.md`, original v0.2 audit; v0.3 version comparison |
| S6 | `03_integrated_characterization/integrated_characterization_report.md` and joint distribution tables |
| S7 | `04_cohort_design/cohort_design_proposal.md`, candidate frame and design feasibility tables (proposal, superseded by frozen protocol where amended) |
| S8 | `05_cohort_selection/cohort_selection_report.md` (final) and selection/replacement records |
| S9 | `05_cohort_selection/lock/cohort_lock.json`, `cohort_lock_manifest.csv`, `rejected_and_superseded.csv`, `final_cohort_summary.json` |
| S10 | `05_cohort_selection/technical_qc/technical_qc_final_cohort.csv`, `technical_qc_final_pairs.csv`; `visual_qc/consolidation/final_volumes.csv`, `final_pairs.csv` |

Final records in this repository: [final selection report](../cohort_design_v2/05_cohort_selection/cohort_selection_report.md), [lock JSON](../cohort_design_v2/05_cohort_selection/lock/cohort_lock.json), [lock manifest](../cohort_design_v2/05_cohort_selection/lock/cohort_lock_manifest.csv), [final technical QC](../cohort_design_v2/05_cohort_selection/technical_qc/technical_qc_final_cohort.csv). Source paths in the table above are relative to `../cohort_design_v2/`.
