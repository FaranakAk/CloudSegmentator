# Anatomical regions and imaging focus

Use only the ids in the first column.

## Regions

| id | Name | Includes | Boundary |
|---|---|---|---|
| `head` | Head | Brain, skull, orbits, inner ear and internal auditory canal | Kept apart from neck. A series receives both only if the evidence names both. |
| `neck` | Neck | Cervical soft tissue, thyroid, brachial plexus (shared with chest) | Cervical spine exams belong to spine, not neck. |
| `spine` | Spine | Spine-directed imaging of any level; the level is stored as target | Used for dedicated spine exams. The surrounding part of the trunk is not added. |
| `breast` | Breast (dedicated imaging) | Breast-directed imaging, one or both sides | Distinct from general thoracic imaging, although the field of view often includes chest wall, heart and lung. |
| `chest` | Chest (general thoracic imaging) | Thoracic wall, lungs, heart, mediastinum, oesophagus | Not used for dedicated breast imaging or thoracic spine imaging. |
| `abdomen` | Abdomen | Liver, biliary tract, pancreas, kidneys, adrenals, stomach, bowel, retroperitoneum | Pelvis is added only if the evidence names it. |
| `pelvis` | Pelvis | Prostate, bladder, rectum, uterus, cervix, ovaries, pelvic wall, buttock | An organ exam such as prostate MRI maps to pelvis without any claim that the whole pelvis is covered. |
| `upper_limb` | Upper limb | Shoulder, upper arm, elbow, forearm, wrist, hand | Includes the shoulder joint. |
| `lower_limb` | Lower limb | Hip, thigh, knee, lower leg, ankle, foot | Hip is a junction: hip imaging is recorded as lower limb and pelvis. |
| `limb_unspecified` | Limb, not specified | Evidence says extremity without upper or lower | Use only if upper or lower limb cannot be told. |

There is no whole-body region. A whole-body exam consists of several stations; name the region of the series if it can be told.

A structure that lies across two regions is recorded with both: hip = `pelvis; lower_limb`, brachial plexus = `neck; chest`.

## Imaging focus

| id | Name | Possible regions |
|---|---|---|
| `brain` | Brain | head |
| `inner_ear_iac` | Inner ear / internal auditory canal | head |
| `orbit_optic` | Orbit / optic canal | head |
| `thyroid` | Thyroid | neck |
| `brachial_plexus` | Brachial plexus | neck, chest |
| `cervical_spine` | Cervical spine | spine |
| `thoracic_spine` | Thoracic spine | spine |
| `lumbar_spine` | Lumbar spine | spine |
| `sacrum` | Sacrum | spine |
| `axilla` | Axilla | breast, chest, upper_limb |
| `heart` | Heart | chest |
| `lung` | Lung | chest |
| `mediastinum` | Mediastinum / thymus | chest |
| `oesophagus` | Oesophagus | chest |
| `liver` | Liver | abdomen |
| `biliary` | Biliary tract (incl. MRCP) | abdomen |
| `pancreas` | Pancreas | abdomen |
| `kidney` | Kidney / upper urinary tract | abdomen |
| `adrenal` | Adrenal gland | abdomen |
| `bowel_stomach` | Stomach / bowel | abdomen |
| `prostate` | Prostate | pelvis |
| `bladder` | Urinary bladder | pelvis |
| `rectum_anus` | Rectum / anus | pelvis |
| `uterus_cervix_ovary` | Uterus, cervix or ovary | pelvis |
| `shoulder` | Shoulder | upper_limb |
| `arm_hand` | Arm, elbow, forearm or hand | upper_limb |
| `hip` | Hip | lower_limb, pelvis |
| `thigh` | Thigh / femur | lower_limb |
| `knee` | Knee | lower_limb |
| `lower_leg` | Lower leg | lower_limb |
| `ankle_foot` | Ankle / foot | lower_limb |
