# Data attribution and licences

This package contains **no MRI volumes, segmentation masks, model outputs or model weights**. It contains:
- label definitions transcribed from the four models' published label files;
- the study's own curation, correspondence decisions and scalar measurements of model outputs on 7 cases;
- two rendered evidence sheets (E1, E2) showing image slices with mask outlines.

**The repository's Apache-2.0 licence covers the code only. It does not relicense any data or data-derived record.** This file says where each record comes from. It does not claim any licensing right beyond what the cited sources state.

## 1. Original research material and third-party material

**Original research material** of the IDC MRI segmentation pilot:
- the correspondence rows and their relationship and eligibility decisions;
- the pairwise relationships, the selected comparison targets, the harmonization rules and union recipes;
- the cross-model dispositions, findings, open questions and validation records;
- the code-free terminology qualifications;
- the proposed `99IDCMRAC` identifiers;
- the scalar measurements of model outputs, and all counts and statistics.

No third-party terms are attached to these. Where a record is derived from third-party data, the terms of that data apply as set out in the table.

**Third-party material** is either cited only or reproduced as listed in the table:
- model label names and IDs;
- images and reference masks behind the measurements and the evidence sheets;
- model software and weights.

| Records | Derived from | Terms |
|---|---|---|
| Native label inventories, correspondence, pairwise, target, disposition and union-recipe tables (`inventories/`, `correspondence/`, `task2/refined/`, public workbook) | Label names and IDs published by the model projects (§3), plus the study's own curation | Label facts are cited to the model projects (§3). The curation is original research material |
| Evidence sheet E1 (`task2/evidence_sheets/E1_liver_scope_C01.png`) and the C01 rows of `task2/investigation/` | IDC collection TCGA-LIHC, patient TCGA-G3-A7M7, one axial T1 series; model outputs on it | CC BY 3.0, TCGA-LIHC, DOI [10.7937/k9/tcia.2016.immqw8uq](https://doi.org/10.7937/k9/tcia.2016.immqw8uq). Acknowledge IDC (§5) |
| Evidence sheet E2 (`E2_iliac_extent_s1119.png`) and the rows for s0996, s1091, s1119 and s1153 in `task2/investigation/` (including the REF reference masks) | TotalSegmentator MRI dataset v3.0.0, Zenodo [10.5281/zenodo.22688334](https://doi.org/10.5281/zenodo.22688334): images and reference masks; model outputs on them | CC BY 4.0. Cite the dataset and the TotalSegmentator MRI paper |
| AMOS22 rows in `task2/investigation/` (amos_0549, amos_0575; `amos_vibe_case_survey.csv`: 60 cases) and the AMOS numbers quoted in the findings | Scalar measurements (volumes, fractions, areas) of model outputs on AMOS22 MRI | Original research results; the AMOS licence is unresolved, see §2 |
| Model configuration and source records (`sources/`) | Model repositories and checkpoints, cited by commit and SHA-256 | Citation only; no third-party file is included |

## 2. AMOS22: publication decision (2026-12-15)

**The AMOS licence is unresolved.** It is stated inconsistently:
- Zenodo records 7155725 and 7262581: CC BY 4.0;
- AMOS paper (arXiv 2206.08023v1, §B.3): CC BY-NC-SA;
- `dataset.json`: "CC-BY-SA 4.0".

The project policy (researcher decision of 2026-11-13) applies the most restrictive reading, CC BY-NC-SA, for internal, non-commercial research. Until the dataset authors resolve the conflict, AMOS-derived data are not publicly redistributed. The publication decision of 2026-12-15 applies this policy to the package:

- **Withheld:**
  - all AMOS22 images, annotations (labels), model predictions and masks;
  - evidence sheets E3, E4 and E5, which show AMOS22 image slices (amos_0549) with model outlines;
  - the full Word summary, which embeds them. The public edition in `docs/` omits these three images.
- **Included as original research results:**
  - scalar measurements of model outputs on AMOS22 cases;
  - aggregate findings based on them.

  These contain no image data, labels or masks.

**No licensing clearance is claimed for AMOS22,** and no AMOS imaging data is redistributed. Cite AMOS when using these numbers: Ji Y, Bai H, Ge C, et al. *AMOS: A Large-Scale Abdominal Multi-Organ Benchmark for Versatile Medical Image Segmentation.* NeurIPS 35:36722–36732 (2022). Treat them as non-commercial (CC BY-NC-SA) until the licence is clarified.

## 3. Model label definitions; SNOMED CT mappings excluded

The inventories transcribe each model's output labels (names and IDs) from the label files listed with SHA-256 in [sources/source_files.csv](anatomical_correspondence/sources/source_files.csv). Those files are:
- the model `dataset.json`;
- `labels.json` or `labels.py`;
- the TotalSegmentator class map.

None of them is redistributed. The model publications, repositories and their licences are recorded in the Action Item 3 package: [model_characterization_report.md](../idc_mri_cohort_v2/cohort_design_v2/01_model_characterization/model_characterization_report.md) and [sources.md](../idc_mri_cohort_v2/cohort_design_v2/01_model_characterization/sources.md). Cite the model papers when using the label tables.

**SNOMED CT code/meaning mappings are intentionally excluded from this public package.** The study recorded, for most labels, the SNOMED CT codes in the author's draft contributions to three model repositories:

| Repository | Draft pull request | Contribution commit |
|---|---|---|
| TotalSegmentator | `fedorov/TotalSegmentator#1` | `b1f3e518` |
| MRSegmentator | `FaranakAk/MRSegmentator#1` | `c0298e4e` |
| VIBESegmentator | `FaranakAk/VIBESegmentator#1` | `1a053b84` |

Those mappings are proposed contributions, and none is merged. They were therefore removed from the public inventories, the qualification table and the workbook.

What is kept:
- the anatomical qualifications, reworded without codes (for example "vertebral-body concept added (D11; exact for the collective vertebral-body class)");
- the `snomed_source` column, which cites the pull request and file each excluded mapping came from, as provenance.

The study's own records keep the codes unchanged. No correspondence, eligibility decision or count depends on them. The proposed `99IDCMRAC` identifiers are the study's own private-scheme codes, not SNOMED CT, and are kept.

SNOMED CT is a terminology of SNOMED International. This package neither distributes nor finalizes any SNOMED CT mapping.

## 4. Model outputs

The masks measured here were produced by running the four models on the images above. The masks themselves are not included. The model weights carry their own terms (for example, licensed TotalSegmentator tasks); see the Action Item 3 records.

## 5. Acknowledging IDC

Fedorov A, et al. National Cancer Institute Imaging Data Commons: Toward Transparency, Reproducibility, and Scalability in Imaging Artificial Intelligence. *RadioGraphics* 43(12), 2023. https://doi.org/10.1148/rg.230180

## Software licences

| Software | Licence |
|---|---|
| Scripts and tools in this package, and the CloudSegmentator repository | Apache-2.0 (`LICENSE` at the repository root) |
| Python packages listed in `environment/README.md` | Their own licences; nothing is redistributed |
| TotalSegmentator, MRSegmentator, VIBESegmentator / TPTBox, IMPACT-Seg / KonfAI | Their own licences (Action Item 3 records). This package contains no model code or weights |
