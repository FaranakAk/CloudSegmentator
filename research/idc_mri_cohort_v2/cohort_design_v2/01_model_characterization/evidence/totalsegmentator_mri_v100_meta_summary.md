# TotalSegmentator MRI dataset v2.0.0 — meta.csv summary

Source file: `evidence/raw/totalsegmentator_mri_dataset_v100/meta.csv` (Zenodo record 14710732, member meta.csv, CRC-verified).
Columns: image_id, age, gender, institute, study_type, manufacturer, scanner_model, slice_thickness, scanning_sequence, repetition_time, echo_time, magnetic_field_strength, source, split

Blank values are reported as `<blank>`; the file does not contain DICOM UIDs.

### All images (n = 298)

- **split**: train: 268; test: 30
- **source**: usb: 251; idc: 47
- **institute**: B: 156; C: 66; A: 47; D: 29
- **study_type**: mri abdomen: 56; unkown: 47; mri pelvis: 30; mri knee: 21; mri heart: 10; mri pelvis hip: 10; mri head: 9; mri abdomen-pelvis: 9; mri cervical spine: 8; mri breast: 8; mri whole body: 7; mri shoulder: 6; mri spine: 6; mri leg: 6; mri thoracic spine: 6; mri chest: 6; mri lower limb: 5; mri lumbar spine: 5; mri head-neck: 5; mri ankle: 4; mri wrist: 3; mri abdomen pelvis: 3; mri breast biopsy: 2; mri lower leg: 2; mri hip: 2; mri plexus lumbalis: 2; mri elbow: 2; mri achilles tendon: 2; mri upper limb: 2; mri chest-abdomen: 2; mri  aorta: 1; mri upper arm: 1; mri hand both: 1; mri upper leg: 1; mri lower limbs bds: 1; mri jaw: 1; mri sacrum-isg: 1; mri forearm: 1; mri pelvis leg angio: 1; mri  abdomen: 1;  breast biopsy mri: 1; mri lower limbs: 1
- **manufacturer**: siemens: 229; ge: 56; philips: 13
- **scanner_model**: Avanto_fit: 81; Skyra: 42; MAGNETOM Vida: 35; Skyra_fit: 25; SIGNA EXCITE: 19; Prisma: 9; Signa HDxt: 8; Achieva: 8; DISCOVERY MR750w: 8; Aera: 8; MAGNETOM Free.Max: 7; MAGNETOM Sola: 7; Espree: 6; SIGNA Pioneer: 6; GENESIS_SIGNA: 5; Optima MR450w: 3; Ingenia: 3; Verio: 3; SIGNA HDx: 2; MAGNETOM_ESSENZA: 2; MAGNETOM Skyra: 2; SIGNA Explorer: 1; OPTIMA MR360: 1; DISCOVERY MR750: 1; DISCOVERY MR450: 1; Avanto: 1; Panorama HFO: 1; SIGNA Voyager: 1; Ingenia Elition X: 1; MAGNETOM Vida Fit: 1
- **scanning_sequence**: SE: 152; GR: 118; RM: 9; ['SE', 'IR']: 8; ['GR', 'IR']: 6; IR: 3; EP\SE: 2
- **magnetic_field_strength**: 1.50: 152; 3.00: 138; 0.55: 7; 1.00: 1
- **gender**: m: 147; f: 104; <blank>: 47
- **slice_thickness**: n_reported=298, min=0.9, Q1=3, median=3, Q3=4, max=10
- **repetition_time**: n_reported=298, min=0, Q1=4, median=542, Q3=3500, max=13810
- **echo_time**: n_reported=298, min=0, Q1=1.29, median=7.95, Q3=72, max=159
- **age**: n_reported=251, min=14, Q1=47, median=60, Q3=71, max=92

### source = idc (n = 47)

- **split**: train: 38; test: 9
- **source**: idc: 47
- **institute**: C: 47
- **study_type**: unkown: 47
- **manufacturer**: ge: 40; philips: 7
- **scanner_model**: SIGNA EXCITE: 18; Signa HDxt: 8; Achieva: 6; GENESIS_SIGNA: 5; Optima MR450w: 3; SIGNA HDx: 2; SIGNA Explorer: 1; Ingenia: 1; OPTIMA MR360: 1; DISCOVERY MR750: 1; DISCOVERY MR450: 1
- **scanning_sequence**: GR: 24; SE: 12; RM: 8; EP\SE: 2; IR: 1
- **magnetic_field_strength**: 1.50: 44; 3.00: 3
- **gender**: <blank>: 47
- **slice_thickness**: n_reported=47, min=2, Q1=4, median=5, Q3=7, max=10
- **repetition_time**: n_reported=47, min=0, Q1=0, median=0.01, Q3=0.63, max=8
- **echo_time**: n_reported=47, min=0, Q1=0, median=0, Q3=0.02, max=0.16
- **age**: none reported

### source = usb (n = 251)

- **split**: train: 230; test: 21
- **source**: usb: 251
- **institute**: B: 156; A: 47; D: 29; C: 19
- **study_type**: mri abdomen: 56; mri pelvis: 30; mri knee: 21; mri heart: 10; mri pelvis hip: 10; mri head: 9; mri abdomen-pelvis: 9; mri cervical spine: 8; mri breast: 8; mri whole body: 7; mri shoulder: 6; mri spine: 6; mri leg: 6; mri thoracic spine: 6; mri chest: 6; mri lower limb: 5; mri lumbar spine: 5; mri head-neck: 5; mri ankle: 4; mri wrist: 3; mri abdomen pelvis: 3; mri breast biopsy: 2; mri lower leg: 2; mri hip: 2; mri plexus lumbalis: 2; mri elbow: 2; mri achilles tendon: 2; mri upper limb: 2; mri chest-abdomen: 2; mri  aorta: 1; mri upper arm: 1; mri hand both: 1; mri upper leg: 1; mri lower limbs bds: 1; mri jaw: 1; mri sacrum-isg: 1; mri forearm: 1; mri pelvis leg angio: 1; mri  abdomen: 1;  breast biopsy mri: 1; mri lower limbs: 1
- **manufacturer**: siemens: 229; ge: 16; philips: 6
- **scanner_model**: Avanto_fit: 81; Skyra: 42; MAGNETOM Vida: 35; Skyra_fit: 25; Prisma: 9; DISCOVERY MR750w: 8; Aera: 8; MAGNETOM Free.Max: 7; MAGNETOM Sola: 7; Espree: 6; SIGNA Pioneer: 6; Verio: 3; Achieva: 2; MAGNETOM_ESSENZA: 2; Ingenia: 2; MAGNETOM Skyra: 2; SIGNA EXCITE: 1; Avanto: 1; Panorama HFO: 1; SIGNA Voyager: 1; Ingenia Elition X: 1; MAGNETOM Vida Fit: 1
- **scanning_sequence**: SE: 140; GR: 94; ['SE', 'IR']: 8; ['GR', 'IR']: 6; IR: 2; RM: 1
- **magnetic_field_strength**: 3.00: 135; 1.50: 108; 0.55: 7; 1.00: 1
- **gender**: m: 147; f: 104
- **slice_thickness**: n_reported=251, min=0.9, Q1=3, median=3, Q3=3, max=8
- **repetition_time**: n_reported=251, min=2.87, Q1=6.68, median=750, Q3=3738, max=13810
- **echo_time**: n_reported=251, min=1.04, Q1=2.39, median=13, Q3=86, max=159
- **age**: n_reported=251, min=14, Q1=47, median=60, Q3=71, max=92

### split = test (n = 30)

- **split**: test: 30
- **source**: usb: 21; idc: 9
- **institute**: B: 14; C: 11; A: 3; D: 2
- **study_type**: unkown: 9; mri whole body: 3; mri abdomen: 3; mri knee: 2; mri lumbar spine: 2; mri lower limb: 2; mri  aorta: 1; mri breast biopsy: 1; mri hand both: 1; mri breast: 1; mri head-neck: 1; mri thoracic spine: 1; mri abdomen pelvis: 1; mri shoulder: 1; mri pelvis: 1
- **manufacturer**: siemens: 20; ge: 8; philips: 2
- **scanner_model**: Avanto_fit: 5; Signa HDxt: 3; SIGNA EXCITE: 3; Skyra: 3; Skyra_fit: 3; Prisma: 3; Aera: 2; MAGNETOM Vida: 2; SIGNA HDx: 1; Ingenia: 1; Achieva: 1; Espree: 1; DISCOVERY MR750w: 1; MAGNETOM Vida Fit: 1
- **scanning_sequence**: SE: 13; GR: 13; RM: 2; IR: 1; ['SE', 'IR']: 1
- **magnetic_field_strength**: 1.50: 17; 3.00: 13
- **gender**: f: 11; m: 10; <blank>: 9
- **slice_thickness**: n_reported=30, min=1.2, Q1=3, median=3, Q3=4, max=7
- **repetition_time**: n_reported=30, min=0, Q1=3.4325, median=6.68, Q3=2992.5, max=8680
- **echo_time**: n_reported=30, min=0, Q1=0.0775, median=2.39, Q3=42, max=100
- **age**: n_reported=21, min=14, Q1=44, median=62, Q3=70, max=87

### split = train (n = 268)

- **split**: train: 268
- **source**: usb: 230; idc: 38
- **institute**: B: 142; C: 55; A: 44; D: 27
- **study_type**: mri abdomen: 53; unkown: 38; mri pelvis: 29; mri knee: 19; mri heart: 10; mri pelvis hip: 10; mri head: 9; mri abdomen-pelvis: 9; mri cervical spine: 8; mri breast: 7; mri spine: 6; mri leg: 6; mri chest: 6; mri shoulder: 5; mri thoracic spine: 5; mri ankle: 4; mri head-neck: 4; mri whole body: 4; mri lower limb: 3; mri wrist: 3; mri lumbar spine: 3; mri lower leg: 2; mri hip: 2; mri plexus lumbalis: 2; mri elbow: 2; mri achilles tendon: 2; mri upper limb: 2; mri abdomen pelvis: 2; mri chest-abdomen: 2; mri breast biopsy: 1; mri upper arm: 1; mri upper leg: 1; mri lower limbs bds: 1; mri jaw: 1; mri sacrum-isg: 1; mri forearm: 1; mri pelvis leg angio: 1; mri  abdomen: 1;  breast biopsy mri: 1; mri lower limbs: 1
- **manufacturer**: siemens: 209; ge: 48; philips: 11
- **scanner_model**: Avanto_fit: 76; Skyra: 39; MAGNETOM Vida: 33; Skyra_fit: 22; SIGNA EXCITE: 16; Achieva: 7; DISCOVERY MR750w: 7; MAGNETOM Free.Max: 7; MAGNETOM Sola: 7; Prisma: 6; SIGNA Pioneer: 6; Aera: 6; Signa HDxt: 5; GENESIS_SIGNA: 5; Espree: 5; Optima MR450w: 3; Verio: 3; MAGNETOM_ESSENZA: 2; Ingenia: 2; MAGNETOM Skyra: 2; SIGNA Explorer: 1; SIGNA HDx: 1; OPTIMA MR360: 1; DISCOVERY MR750: 1; DISCOVERY MR450: 1; Avanto: 1; Panorama HFO: 1; SIGNA Voyager: 1; Ingenia Elition X: 1
- **scanning_sequence**: SE: 139; GR: 105; RM: 7; ['SE', 'IR']: 7; ['GR', 'IR']: 6; EP\SE: 2; IR: 2
- **magnetic_field_strength**: 1.50: 135; 3.00: 125; 0.55: 7; 1.00: 1
- **gender**: m: 137; f: 93; <blank>: 38
- **slice_thickness**: n_reported=268, min=0.9, Q1=3, median=3, Q3=4, max=10
- **repetition_time**: n_reported=268, min=0, Q1=4, median=575.5, Q3=3500, max=13810
- **echo_time**: n_reported=268, min=0, Q1=1.29, median=9.5, Q3=78.5, max=159
- **age**: n_reported=230, min=21, Q1=47, median=60, Q3=71.25, max=92

### split x source

- test / idc: 9
- test / usb: 21
- train / idc: 38
- train / usb: 230
