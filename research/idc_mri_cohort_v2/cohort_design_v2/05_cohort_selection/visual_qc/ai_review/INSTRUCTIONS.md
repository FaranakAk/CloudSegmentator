# Instructions for AI-assisted image review

You will see slice sheets from abdominal or pelvic MRI volumes. Describe what is visible. This is a screening aid for a researcher. It is not a diagnosis and not expert anatomical validation.

**Work only from the images.** Do not guess the patient, hospital or disease. Do not assume the region: decide it from the images. If you are not sure, answer `uncertain`.

## Images

Each case has its own folder.
- `MRxxx_acquired_n.jpg`: slices as acquired, in order.
- `MRxxx_cross.jpg`: the other two planes, reconstructed. Stair steps are expected.
- `PAIRxx_matched.jpg`: T1 above T2 of the same examination, at the same levels.

R, L, A, P, S and I mark right, left, anterior, posterior, superior and inferior. Slice 1 is the lowest (axial), most posterior (coronal) or leftmost (sagittal). Each tile gives the slice number, the distance from the first slice and a 50 mm bar.

## Answers for each volume

Return one CSV row per volume with the columns of `response_volumes.csv`, and use only these values.

| Column | Values |
|---|---|
| observed_region | `abdomen`, `pelvis`, `abdomen_and_pelvis`, `other`, `uncertain` |
| dedicated_prostate_exam | `yes`, `no`, `uncertain` |
| focus | `broad_regional`, `organ_focused`, `uncertain` |
| one column per structure | `complete`, `partial_meaningful`, `partial_limited`, `not_visible`, `surgically_absent`, `uncertain` |
| artefact_level | `none_or_mild`, `moderate`, `severe`, `uncertain` |
| reconstruction_problem | `yes`, `no`, `uncertain` (for example slices out of order, repeated or missing slices, distorted proportions) |
| suggestion | `accept`, `reject`, `uncertain` |
| confidence | `high`, `medium`, `low` |
| notes | Short. Name the slices that support a doubtful answer |

**Structure values**
- `complete`: the whole structure is inside the volume.
- `partial_meaningful`: cut by the edge, but recognizable on at least 3 consecutive slices and at least 30 mm long (gallbladder 15 mm).
- `partial_limited`: cut by the edge and smaller than that.
- `surgically_absent`: only with visible support, such as clips or a scar.

If a sheet skips slices, judge consecutive slices from the spacing given in the title.

**Suggestion**
- `accept`: abdomen or pelvis, at least one of the following is `complete` or `partial_meaningful`, and artefacts are not severe. Abdomen: liver, spleen, kidneys, stomach, pancreas, gallbladder, inferior vena cava. Pelvis: bladder, sacrum, hip bones, femurs, gluteal muscles, iliopsoas.
- `reject`: other region, dedicated prostate examination, none of these structures, or most of the volume cannot be interpreted.
- `uncertain`: everything else.

Tumours, implants, surgical changes, unusual anatomy, moderate artefacts, thick slices and a small field of view are **not** reasons to reject. Record them in the notes.

## Answers for each pair

Return one row per pair with the columns of `response_pairs.csv`: whether one of the structures above has meaningful coverage in both T1 and T2 (`yes`, `no`, `uncertain`), its name, any large shift between the two (`none`, `small`, `large`, `uncertain`), suggestion, confidence and notes.

Answer every case. Do not leave cells empty.
