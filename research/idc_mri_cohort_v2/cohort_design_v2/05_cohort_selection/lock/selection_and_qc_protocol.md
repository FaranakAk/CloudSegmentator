# Selection and quality control protocol, version 1.0

**Design:** C (hybrid), approved. **Frozen before any case was drawn.** Section 6 of the [design proposal](../cohort_design_proposal.md) is replaced by sections 3 to 6 below. Exact values are in [protocol.toml](../config/protocol.toml) and [design.toml](../config/design.toml).

## 1. Objective and allocation

The cohort serves to compare **segmentation agreement, uncertainty and technical performance** of TotalSegmentator MRI, MRSegmentator, VIBESegmentator and IMPACT-Seg. There is no expert reference. The study makes no claim about segmentation accuracy or independence from training data.

44 patients and 64 volumes. Each patient fills one place.

| Region | Axial T1 + T2, same study | Non-axial T1 | Non-axial T2 | Non-axial plane |
|---|---:|---:|---:|---|
| Abdomen | 10 patients | 6 | 6 | Coronal |
| Pelvis, non-prostate | 10 patients | 6 | 6 | Sagittal |

In every cell half of the patients come from training-source collections and half from other collections. At most 5 patients come from one collection, counted over the whole cohort.

## 2. Selection and replacement

**Seed.** The seed is the SHA-256 of the text "IDC MRI cohort, design C|" followed by the frame hash. It follows from the frame and was not tried out. The draw runs once. Tests use other seeds.

**Draw**
1. Patients are shuffled within their collection. First-ranked patients of all collections come first, then second-ranked patients, and so on.
2. A patient is accepted if the collection is below its cap and the patient fits a free place. Accepted patients may move to another row they fit.
3. All suitable studies of the patient are ranked at random, then acquisition variants within a study (contrast state, fat suppression, Dixon component), then series within a variant.
4. For a pair, T1 is ranked first, then T2 among the axial T2 series of the same study with at least 80% shared head-to-foot extent.
5. The first-ranked series or pair is selected. The rest of the list is kept.

**Replacement, always in this order**
1. Next series or pair of the same study.
2. Next study of the same patient.
3. Next reserve patient for the same row and provenance whose collection is below the cap.

Every replacement is checked against all design rules and logged. A rejected patient cannot return. **If step 3 finds nobody, work stops and the gap is reported.** Conditional candidates, the other provenance group, split multi-volume series and empty places need a separate approval.

**No replacement after segmentation inference has started. Segmentation results are never a reason for replacement.**

## 3. Conversion

- Source files are kept unchanged. Only files whose SeriesInstanceUID matches are used.
- Slices are ordered by position along the slice normal, not by instance number.
- **Values:** stored pixel values are written without change. If rescale slope and intercept are the same in all slices they are recorded but not applied, because a common linear scale does not change normalized model input and keeps integers. If they differ between slices they are applied per slice, as 32-bit float.
- **Geometry:** origin, spacing and direction come from the DICOM position, orientation and pixel spacing. Slice spacing is the mean distance between slice positions.
- No resampling, interpolation, cropping, reorientation or intensity normalization.
- Rounding differences within the tolerances below are absorbed by one common grid. The remaining displacement is reported per volume.

## 4. Automated checks

| Check | Pass | Basis of the limit |
|---|---|---|
| Download | All files of the IDC v25 series; size and checksum match the source | – |
| Identity | One patient, study and series, as in the manifest; unique instances | – |
| Completeness | Number of files equals the IDC index; no repeated or missing slice position | IDC index |
| Slice spacing | Largest minus smallest distance below 1% of the spacing | IDC geometry check |
| In-plane drift between slices | Below 0.1 mm | IDC geometry check |
| Orientation between slices | At most 0.01° apart | IDC requires identical text. 0.01° moves a point 250 mm away by 0.04 mm. Inspected examples differed by 0.0001° |
| Row and column direction | Unit length and right angle within 0.001; then orthonormalized | MRSegmentator and SimpleITK need an orthonormal direction |
| DICOM to NIfTI position | Largest voxel displacement at most 0.5 mm; above 0.05 mm is noted | One third of the finest model grid, 1.5 mm |
| One contrast per volume | Echo time, size, spacing and frame of reference constant | Models take one scalar volume |
| Image type | No header value that confirms an excluded type (list in protocol.toml) | Approved eligibility criteria |
| Plane | Same class as sampled, 20° limit | Integrated characterization |
| Size | At least 8 slices; more than 1 voxel in each direction; finite, non-constant values | Step 1: TotalSegmentator and VIBESegmentator input checks |
| Pairs | Same study; at least 80% shared extent, recalculated from headers | Approved design |
| Duplicates | No identical pixel data in two selected volumes | – |
| Model input | The reader of each pinned implementation loads the file as one 3D volume. No inference | Step 1 |

**Failure** of any check after a straightforward correction means replacement. Recorded but never a failure: gaps in instance numbers, echo time unusual for the sampled weighting, unknown contrast or fat suppression, approximated geometry.

## 5. Visual checks

### Is the case usable?

| Question | Accept | Reject |
|---|---|---|
| Region | Images show the intended region | Other region, or a dedicated prostate examination |
| Coverage | **At least one qualifying structure has meaningful coverage** | None has |
| Pair | At least one qualifying structure has meaningful coverage **in both volumes** | None has |
| Image quality | Structures can be recognized, even with moderate artefacts | Technically unusable: most of the volume cannot be interpreted |

**Organ-focused examinations are kept.** Tumours, implants, surgical changes and unusual anatomy are recorded and are not reasons to reject. "Uncertain" is a valid answer and leads to a second look, not to replacement.

### Meaningful coverage

A structure has meaningful coverage if it is **complete**, or **partial** and both statements hold:
1. it can be recognized on at least 3 consecutive acquired slices;
2. its visible part measures at least 30 mm in its longest direction (15 mm for the gallbladder).

The rule asks for enough tissue to compare segmentations. It does not ask for whole organs.

### Coverage values

| Value | Meaning |
|---|---|
| complete | Whole structure inside the volume |
| partial | Cut by the edge of the volume. Also record whether the coverage is meaningful |
| not_visible | Region imaged or not, the structure is not seen |
| surgically_absent | Only with support, such as a surgical scar, clips or a study description |
| uncertain | Cannot be decided |

## 6. Comparison structures

Label names were checked against the released label lists in Step 1. "Exact" means all four models have a label for the same anatomical structure. Boundaries may still differ: VIBESegmentator draws labels out to compartment borders.

| Region | Exact, qualifying | Exact, recorded but not qualifying alone | Approximate, recorded |
|---|---|---|---|
| **Abdomen** | Liver, spleen, kidneys, stomach, pancreas, gallbladder, inferior vena cava | Adrenal glands, duodenum, portal and splenic vein (small) | Aorta (VIBESegmentator includes the wall); bowel (VIBESegmentator has one label) |
| **Pelvis** | Urinary bladder, sacrum, hip bones, femurs, gluteal muscles, iliopsoas | – | Iliac arteries and veins (IMPACT-Seg: common iliac only); bowel |

Uterus, cervix, ovaries and rectum have no label in any model. They are not comparison structures.

## 7. Who decides

Automated checks may trigger replacement of a technical failure. **Visual decisions are made by the researcher.** AI-assisted review is a second opinion and is not expert anatomical validation. The cohort is locked only after visual review.
