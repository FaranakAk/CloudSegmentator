# Visual review guide

**Purpose:** decide for each of the 64 volumes and 20 pairs whether it can stay in the cohort. The rules come from the [frozen protocol](../../04_cohort_design/protocol/selection_and_qc_protocol.md), sections 5 and 6. No segmentation has been run, and none should be looked at before this review is finished.

## Files

| File | Use |
|---|---|
| `images/MRxxx_acquired_n.jpg` | Slices as acquired. Up to 24 evenly spaced slices, or every slice for most thin, small or oblique volumes. The sheet title says which |
| `images/MRxxx_cross.jpg` | The other two planes, reconstructed. Steps between slices are normal |
| `images/PAIRxx_matched.jpg` | T1 above T2 at the same levels and scale |
| [review_volumes.csv](review_volumes.csv) | One row per volume to fill in |
| [review_pairs.csv](review_pairs.csv) | One row per pair to fill in |

**Reading the images.** R, L, A, P, S and I mark right, left, anterior, posterior, superior and inferior. Slice 1 is the lowest (axial), most posterior (coronal) or leftmost (sagittal). In oblique volumes the letters show the nearest direction. If the sheets are not enough, open the NIfTI file in a viewer.

## Steps for one volume

1. **Region.** Enter `observed_region`. Compare it with `intended_region`.
2. **Structures.** Fill in every structure of the region:

| Value | Use when |
|---|---|
| `complete` | The whole structure is inside the volume |
| `partial_meaningful` | Cut by the edge, but recognizable on at least 3 consecutive slices and at least 30 mm long (gallbladder 15 mm) |
| `partial_limited` | Cut by the edge and smaller than that |
| `not_visible` | Not seen |
| `surgically_absent` | Not seen, and there is support such as a scar or clips. Write the support in the notes |
| `uncertain` | Cannot be decided |

3. **Focus.** `broad_regional` or `organ_focused`. Organ-focused volumes are kept.
4. **Artefacts.** `none_or_mild`, `moderate` (structures still recognizable) or `severe` (most of the volume cannot be interpreted). Name the type in the notes.
5. **Decision.**

| Decision | Rule |
|---|---|
| `accept` | Intended region, and at least one qualifying structure is `complete` or `partial_meaningful`, and artefacts are not severe |
| `reject` | Wrong region, a dedicated prostate examination, no qualifying structure, or technically unusable. Give the reason |
| `uncertain` | Anything that needs a second look. It does not lead to replacement by itself |

**Qualifying structures**
- **Abdomen:** liver, spleen, kidneys, stomach, pancreas, gallbladder, inferior vena cava.
- **Pelvis:** bladder, sacrum, hip bones, femurs, gluteal muscles, iliopsoas.

The other columns are recorded but cannot qualify a volume alone.

**Not a reason to reject:** tumours, implants, surgical changes, unusual anatomy, moderate artefacts, thick slices, a small field of view, unknown contrast, or the expected quality of a segmentation.

## Steps for one pair

A pair is accepted if both volumes are accepted **and the same qualifying structure** is `complete` or `partial_meaningful` in both. Name it in `shared_structure`. Breathing and bladder filling may shift organs between T1 and T2. Note large shifts.

## After the review

Rejected volumes are replaced by the frozen order: same study, same patient, next reserve patient. The AI-assisted review is a second opinion. It is not expert anatomical validation, and you make the final decision.
