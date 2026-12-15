# Cohort selection report (Step 5)

**Status: locked** as `idc-mri-cohort-C-lock-1`. The lock record is [lock/cohort_lock.json](lock/cohort_lock.json), SHA-256 `66d7a24027030da5ca2c21c210dcd6f0418d103973ac474dc5b8733fab2336dd`.

Every one of the 64 volumes and 20 pairs passed technical QC and was accepted at visual QC. No segmentation was run and no prediction was viewed. All numbers below describe the final active cohort.

## 1. Final cohort

| | Planned | Final |
|---|---:|---:|
| Patients | 44 | 44 |
| Volumes | 64 | 64 |
| Same-study T1/T2 pairs | 20 | 20 |
| Abdomen / pelvis patients | 22 / 22 | 22 / 22 |
| From training-source / other collections | 22 / 22 | 22 / 22 |
| Largest contribution of one collection | at most 5 | 5 (tcga_blca), then 4 (cmb_crc) |
| Collections | – | 22 |

| Row | Source collections | Other collections | Volumes |
|---|---:|---:|---:|
| Abdomen, axial T1 + T2 pair | 5 | 5 | 20 |
| Abdomen, coronal T1 | 3 | 3 | 6 |
| Abdomen, coronal T2 | 3 | 3 | 6 |
| Pelvis, axial T1 + T2 pair | 5 | 5 | 20 |
| Pelvis, sagittal T1 | 3 | 3 | 6 |
| Pelvis, sagittal T2 | 3 | 3 | 6 |

The per-row collection counts are in [allocation_check_round2.csv](selection/allocation_check_round2.csv), and the per-collection counts in [final_cohort_summary.json](lock/final_cohort_summary.json).

### Acquisition characteristics (64 volumes)

| Characteristic | Abdomen (32) | Pelvis (32) |
|---|---|---|
| 1.5 T / 3 T | 28 / 4 | 24 / 8 |
| Siemens / GE / Philips / Canon-Toshiba | 13 / 13 / 5 / 1 | 14 / 6 / 10 / 2 |
| 2D / 3D | 19 / 13 | 29 / 3 |
| Slice spacing, median (range) | 6.0 mm (1.5–10) | 5.2 mm (1.5–8) |
| Post-contrast / pre-contrast by name | 10 / 3 | 3 / 1 |
| Contrast state unknown, or agent recorded without timing | 19 | 28 |

The low-field pelvic volumes (0.36 T) left the cohort with the rejected thigh pairs.

## 2. Freeze and draw

- The frame, design, QC protocol, selection code and seed were committed before the draw, in `fe0f510a318c32787878dc6e72a46161c28d11aa`. At the lock, the frozen files still match [freeze_manifest.csv](lock/freeze_manifest.csv).
- The seed is derived from the frame hash, so it could not be chosen for its result. It is recorded in [selection_record.json](selection/selection_record.json).
- Tests with other seeds ran 150 complete draws and about 3,460 simulated replacements.
- The draw looked at 66 patients: it accepted 44 and skipped 22 because their rows were full. All places were filled, and no design rule was relaxed at any stage.

## 3. QC and replacements

| Round | Stage | Rejected | Reason | Replacement | Rule applied |
|---|---|---|---|---|---|
| 1 | Technical | MR052 (PAIR14 T1, tcga_kich) | Missing every second slice position | MR065, same study | Same study |
| 2 | Visual | MR064 + MR023 (PAIR19, cptac_sar) | Thigh only | MR066 + MR067 (PAIR21, tcga_blca) | Reserve rank 83 |
| 2 | Visual | MR038 + MR054 (PAIR11, cptac_sar) | Thigh only | MR068 + MR069 (PAIR22, cmb_crc) | Reserve rank 104 |
| 2 | Visual | MR048 (tcga_kirp) | Mainly abdomen in a pelvic place | MR070 (cmb_crc) | Reserve rank 119 |

- **Totals:** 6 volumes were replaced (9% of 64), in 4 of the 44 places. Round 1 stayed within the same study. All of round 2 came from reserve patients, three in all.
- **Round 2:** no same-patient alternative remained without a rejected series. This was shown from the sampling frame, without downloading anything.
- **No collection was excluded.** cptac_sar still contributes PAIR09.
- **MR052 disclosure:** the first version of the missing-slice check passed MR052. I added an explicit test after the draw, and it fails only MR052.
- **Records:** history is in [replacement_log.csv](selection/replacement_log.csv), and the rejected volumes are in [rejected_and_superseded.csv](lock/rejected_and_superseded.csv).

**Visual QC.**
- **Screening:** one blinded AI reviewer (ChatGPT, Temporary Chat) screened the sheets in 10 batches, plus one replacement batch. All 11 response files passed validation against their templates.
- **Decisions:** the researcher made every decision, recorded in rounds [1](visual_qc/researcher_visual_qc_decisions_round1.csv) and [2](visual_qc/researcher_visual_qc_decisions_round2.csv). The basis is AI-assisted screening plus researcher review. **It is not expert anatomical validation.**
- **Final tables:** [final_volumes.csv](visual_qc/consolidation/final_volumes.csv) and [final_pairs.csv](visual_qc/consolidation/final_pairs.csv) hold all 69 screened volumes and 22 screened pairs. They keep the original AI answers and separate kidney fields, and add the final decision and cohort status.

Visual QC findings for the 64 active volumes, from the AI screening:

| | |
|---|---|
| Observed region | Abdomen 28, pelvis 29, abdomen and pelvis 7. All include the intended region |
| Artefacts | None or mild 34, moderate 30, severe 0 |
| AI suggestion | Accept 59, uncertain 5. All 5 were confirmed by the researcher: 4 narrow sagittal pelvic volumes and MR070 (prostate focus could not be excluded; pelvic anatomy and bladder coverage confirmed) |
| Focus | Broad 53, organ-focused 8, uncertain 3 |
| Pair shift between T1 and T2 | None 3, small 14, large 3 (PAIR02, PAIR10, PAIR14; cause uncertain, recorded) |

## 4. Retrieval, technical checks and storage

| | Active cohort (64 volumes) |
|---|---|
| Source | IDC v25, public AWS bucket idc-open-data, idc-index 0.13.7 |
| DICOM | 3,108 files, 1.23 GB. All match the recorded SHA-256 at lock, and the source size and MD5 at download |
| NIfTI | 64 files, 0.56 GB. All match the recorded SHA-256 at lock |
| Conversion | No resampling, cropping, reorientation or intensity change. Values were confirmed by a second converter. Largest voxel displacement 0.002 mm |
| Slice spacing, drift, orientation, missing slices | 64 pass |
| Identical volumes | None (64 distinct pixel hashes) |
| Pairs | 20 pass; shared extent 0.88–1.0; same study and frame of reference in all |
| Pinned model readers | All 4 load all 64 volumes |
| Licences | CC BY 3.0 and 4.0 ([list](selection/source_licences.csv)) |

**Data kept but not in the cohort.** The 6 rejected series remain in the data folders, so the whole data folder is 1.30 GB of DICOM (70 series) and 0.60 GB of NIfTI. Review images (0.09 GB) and review packages (0.16 GB) are extra. All of these are outside Git.

## 5. Carried forward to the evaluation

- **IMPACT-Seg spatial coverage.** Its axis-aligned grid leaves out part of 24 volumes: 1–16% of their voxels, worst MR069 at 84.1% covered and MR003 at 84.8%. These voxels receive no IMPACT-Seg label and must be excluded for all models before comparison. The values are in [final_cohort_summary.json](lock/final_cohort_summary.json).
- **Label definitions.** Only the exact labels of protocol section 6 are compared:
  - VIBESegmentator draws labels to compartment borders, includes the aortic wall and has a single bowel label.
  - IMPACT-Seg labels only the common iliac vessels.
  - The uterus, cervix, ovaries and rectum have no label in any model.
- **Organ coverage.**
  - Many structures are only partly inside the volume, so comparisons must be restricted to the imaged extent.
  - Small structures and vessels were often `uncertain` in screening.
  - Abdominal volumes partly include the pelvis and the reverse (7 volumes).
- **Restricted fields of view.** 9 of 12 sagittal pelvic volumes are less than 180 mm wide (MR042 92 mm, MR070 168 mm). For four of them, and for MR070, the examination focus is recorded as uncertain.
- **T1/T2 displacement.** Three abdominal pairs show a large superior–inferior organ offset. Cross-sequence comparisons in patient space need this taken into account; it is not an exclusion.
- **Reader notes.**
  - VIBESegmentator rescales MR040, MR053 and MR061, whose maximum is above 10,000.
  - A common DICOM rescale is recorded but not applied for MR002, MR020, MR037 and MR050.
  - MR040 is a T2 series with an echo time of 48 ms.

## 6. Limitations

- Visual QC rests on one AI reviewer looking at sampled sheets, followed by researcher decisions. It is not expert validation.
- Slices missing at the ends of a volume cannot be excluded from metadata.
- Each sagittal or coronal row has 6 patients, which is too few for separate conclusions.
- Model agreement does not show accuracy, and provenance does not show training exposure.
- The source status of some collections is inferred.
- Two of the three cptac_sar patients were labelled pelvis in the metadata but show the thigh. Anatomical metadata in the frame can be wrong. The population classification was not reopened.

## 7. Files

| File | Content |
|---|---|
| [lock/](lock/) | `cohort_lock.json` (lock record, with hashes of all key records), `cohort_lock_manifest.csv` (**the 64 evaluation volumes**, with identifiers, NIfTI hashes and per-series DICOM hashes), `rejected_and_superseded.csv`, `final_cohort_summary.json`, and copies of the frozen protocol, `protocol.toml` and freeze manifest |
| [active_cohort_manifest.csv](selection/active_cohort_manifest.csv) | Final cohort with full metadata. Earlier states are kept: `initial_selection_manifest.csv`, `active_cohort_manifest_after_round1.csv`, `active_cohort_manifest_round2_pending.csv` |
| [selection/](selection/) | Decision log, ranked alternatives and reserves, replacement rounds, allocation and collection checks |
| [technical_qc/](technical_qc/) | Measurements, hashes and header values per round; model reader checks. **Final:** [technical_qc_final_cohort.csv](technical_qc/technical_qc_final_cohort.csv), [technical_qc_final_pairs.csv](technical_qc/technical_qc_final_pairs.csv). `technical_qc_active_*.csv` show the state before round 2 and are superseded |
| [visual_qc/](visual_qc/) | Review guide, batch instructions and templates, AI responses (unchanged), consolidation, researcher decisions, final tables |
| [retrieval/](retrieval/) | Source address, size and hash of every downloaded file |
| [scripts/](scripts/) | 01–11: retrieve, convert and check, replace, model input, montages, review material, batches, consolidation, round-2 replacement, round-2 batch, lock; plus tests |
| `data/raw/idc_cohort_v2/`, `data/derived/idc_cohort_v2/nifti/` | DICOM and NIfTI, git-ignored. The lock manifest names the files that are evaluation data |
