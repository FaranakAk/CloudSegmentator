# Instructions for AI-assisted image review (batch version)

You will see slice sheets from abdominal or pelvic MRI volumes. Describe what is visible. This is a screening aid for a researcher. It is not a diagnosis and not expert anatomical validation.

**Work only from the images.** Do not guess the patient, hospital or disease. Do not assume the region: decide it from the images. If you are not sure, answer `uncertain`.

## Images

Each volume has its own folder.
- `MRxxx_acquired_n.jpg`: slices as acquired, in order. A sheet shows every slice or up to 24 evenly spaced slices; the first and last slice of the volume are always shown. The title says how many slices are shown.
- `MRxxx_cross.jpg`: the other two planes, reconstructed. Stair steps are expected.
- `PAIRxx_matched.jpg`: T1 above T2 of the same examination, at the same levels.

R, L, A, P, S and I mark right, left, anterior, posterior, superior and inferior. Slice 1 is the lowest (axial), most posterior (coronal) or leftmost (sagittal). Each tile gives the slice number, the distance from the first slice and a 50 mm bar.

**Slices not shown.** Judge only what the sheets show. Do not state with high confidence what lies on slices that are not shown. If an answer depends on them, lower the confidence or answer `uncertain`, and say so in the notes.

## Answers for each volume

Fill in one row per volume in the batch's response CSV. Use only these values.

| Column | Values |
|---|---|
| sheets_inspected | The file names you actually looked at, separated by `;`. Compare with `sheets_provided` |
| observed_region | `abdomen`, `pelvis`, `abdomen_and_pelvis`, `other`, `uncertain` |
| dedicated_prostate_exam | `yes`, `no`, `uncertain` |
| focus | `broad_regional`, `organ_focused`, `uncertain` |
| one column per structure | `complete`, `partial_meaningful`, `partial_limited`, `not_visible`, `surgically_absent`, `not_applicable`, `uncertain` |
| artefact_level | `none_or_mild`, `moderate`, `severe`, `uncertain` |
| reconstruction_problem | `yes`, `no`, `uncertain` (for example slices out of order, repeated or missing slices, distorted proportions) |
| suggestion | `accept`, `reject`, `uncertain` |
| confidence | `high`, `medium`, `low` |
| notes | Short. Name the sheets and slices that support a doubtful answer |

**Structure values**
- `complete`: the whole structure is inside the volume.
- `partial_meaningful`: cut by the edge, but recognizable on at least 3 consecutive slices and at least 30 mm long (gallbladder 15 mm). If a sheet skips slices, judge consecutive slices from the spacing given in the title.
- `partial_limited`: cut by the edge and smaller than that.
- `not_visible`: the structure belongs to the region shown but is not seen.
- `not_applicable`: the structure lies outside the region the volume shows (for example the liver in a volume that shows only the pelvis). If it is visible anyway, record its coverage instead.
- `surgically_absent`: only with sufficiently clear visible evidence, such as an empty organ bed with clips or a scar. Otherwise use `uncertain`.
- Right and left kidney are recorded separately (`kidney_right`, `kidney_left`).

**Suggestion**
- `accept`: abdomen or pelvis, at least one of the following is `complete` or `partial_meaningful`, and artefacts are not severe. Abdomen: liver, spleen, either kidney, stomach, pancreas, gallbladder, inferior vena cava. Pelvis: bladder, sacrum, hip bones, femurs, gluteal muscles, iliopsoas.
- `reject`: other region, dedicated prostate examination, none of these structures, or most of the volume cannot be interpreted.
- `uncertain`: everything else.

Tumours, implants, surgical changes, unusual anatomy, moderate artefacts, thick slices and a small field of view are **not** reasons to reject. Record them in the notes.

## Answers for each pair

Fill in one row per pair: `sheets_inspected`; whether one of the structures above has meaningful coverage in both T1 and T2 (`yes`, `no`, `uncertain`); its name; any large shift between the two (`none`, `small`, `large`, `uncertain`); suggestion; confidence; notes.

Answer every row. Do not leave cells empty. Do not change the columns, the rows or the codes.
