# TotalSegmentator MRI dataset v2.0.0 — meta.csv summary

Source file: `evidence/raw/totalsegmentator_mri_dataset_v200/meta.csv` (Zenodo record 14710732, member meta.csv, CRC-verified).
Columns: image_id, split, age, gender, institute, study_type, manufacturer, scanner_model, slice_thickness, scanning_sequence, repetition_time, echo_time, magnetic_field_strength, source

Blank values are reported as `<blank>`; the file does not contain DICOM UIDs.

### All images (n = 616)

- **split**: train: 561; test: 55
- **source**: usb: 488; idc: 127; <blank>: 1
- **institute**: B: 339; C: 144; A: 71; D: 61; <blank>: 1
- **study_type**: unkown: 115; mri abdomen: 57; mri knee: 46; mri heart: 40; mri cervical spine: 37; mri head: 35; mri spine: 30; mri pelvis: 30; mri breast: 28; mri lumbar spine: 19; mri thoracic spine: 17; mri wrist: 12; mri shoulder: 12; mri leg: 11; mri pelvis hip: 10; mri lower limb: 9; mri abdomen-pelvis: 9; mri head-neck: 8; mri ankle: 7; mri whole body: 7; mri sacrum-isg: 6; mri upper leg: 6; mri chest: 6; mri elbow: 5; mri hip: 5; mri lower leg: 5; mri neck: 4; mri plexus lumbalis: 4; mri upper limb: 4; mri achilles tendon: 4; mri breast biopsy: 3; mri head ohne angio: 3; mri abdomen pelvis: 3; mri finger: 2; mri chest-abdomen: 2; <blank>: 1; mri lower limb both: 1; mri aorta: 1; mri upper leg both: 1; mri upper arm: 1; mri hand both: 1; dummy: 1; mri lower limbs bds: 1; mri jaw: 1; mri forearm: 1; mri head head-neck angio: 1; mri pelvis leg angio: 1; breast biopsy mri: 1; mri lower limbs: 1; mri upper extremität: 1
- **manufacturer**: siemens: 438; ge: 129; philips: 33; unkown: 15; <blank>: 1
- **scanner_model**: Avanto_fit: 149; Skyra: 92; Skyra_fit: 58; SIGNA EXCITE: 41; MAGNETOM Vida: 40; GENESIS_SIGNA: 21; DISCOVERY MR750w: 19; Espree: 18; unkown: 15; Signa HDxt: 14; Achieva: 14; Avanto: 14; SIGNA Pioneer: 14; Aera: 12; MAGNETOM Sola: 12; Prisma: 11; Verio: 9; MAGNETOM Free.Max: 9; SIGNA HDx: 7; Intera: 7; Ingenia: 7; MAGNETOM_ESSENZA: 6; Optima MR450w: 4; DISCOVERY MR750: 4; SymphonyTim: 3; Panorama HFO: 3; OPTIMA MR360: 2; MAGNETOM Skyra: 2; <blank>: 1; SIGNA Explorer: 1; DISCOVERY MR450: 1; Achieva dStream: 1; Skyra3T: 1; MAGNETOM Lumina: 1; SIGNA Voyager: 1; Ingenia Elition X: 1; MAGNETOM Vida Fit: 1
- **scanning_sequence**: SE: 335; GR: 186; RM: 25; ['GR', 'IR']: 22; ['SE', 'IR']: 22; unkown: 15; EP\SE: 6; IR: 3; <blank>: 1; EP\RM: 1
- **magnetic_field_strength**: 1.50: 322; 3.00: 266; <blank>: 16; 0.55: 9; 1.00: 3
- **gender**: m: 258; f: 242; <blank>: 116
- **slice_thickness**: n_reported=600, min=0.4, Q1=3, median=3, Q3=4, max=15
- **repetition_time**: n_reported=600, min=0, Q1=4, median=675, Q3=3820, max=13810
- **echo_time**: n_reported=600, min=0, Q1=1.29, median=11, Q3=78, max=159
- **age**: n_reported=500, min=17, Q1=50, median=61, Q3=73, max=99

### source = <blank> (n = 1)

- **split**: train: 1
- **source**: <blank>: 1
- **institute**: <blank>: 1
- **study_type**: <blank>: 1
- **manufacturer**: <blank>: 1
- **scanner_model**: <blank>: 1
- **scanning_sequence**: <blank>: 1
- **magnetic_field_strength**: <blank>: 1
- **gender**: <blank>: 1
- **slice_thickness**: none reported
- **repetition_time**: none reported
- **echo_time**: none reported
- **age**: none reported

### source = idc (n = 127)

- **split**: train: 111; test: 16
- **source**: idc: 127
- **institute**: C: 116; B: 11
- **study_type**: unkown: 115; mri heart: 7; mri lumbar spine: 2; mri spine: 2; mri cervical spine: 1
- **manufacturer**: ge: 94; philips: 18; unkown: 15
- **scanner_model**: SIGNA EXCITE: 40; GENESIS_SIGNA: 21; unkown: 15; Signa HDxt: 14; Achieva: 10; SIGNA HDx: 7; Intera: 6; Optima MR450w: 4; DISCOVERY MR750: 4; OPTIMA MR360: 2; Ingenia: 2; SIGNA Explorer: 1; DISCOVERY MR450: 1
- **scanning_sequence**: GR: 58; RM: 24; SE: 22; unkown: 15; EP\SE: 6; EP\RM: 1; IR: 1
- **magnetic_field_strength**: 1.50: 103; <blank>: 15; 3.00: 9
- **gender**: <blank>: 115; f: 6; m: 6
- **slice_thickness**: n_reported=112, min=2, Q1=4.55, median=5, Q3=8, max=15
- **repetition_time**: n_reported=112, min=0, Q1=0, median=0.07, Q3=0.5425, max=16.55
- **echo_time**: n_reported=112, min=0, Q1=0, median=0, Q3=0.01, max=0.16
- **age**: n_reported=12, min=44, Q1=56.5, median=60, Q3=70.5, max=82

### source = usb (n = 488)

- **split**: train: 449; test: 39
- **source**: usb: 488
- **institute**: B: 328; A: 71; D: 61; C: 28
- **study_type**: mri abdomen: 57; mri knee: 46; mri cervical spine: 36; mri head: 35; mri heart: 33; mri pelvis: 30; mri breast: 28; mri spine: 28; mri lumbar spine: 17; mri thoracic spine: 17; mri wrist: 12; mri shoulder: 12; mri leg: 11; mri pelvis hip: 10; mri lower limb: 9; mri abdomen-pelvis: 9; mri head-neck: 8; mri ankle: 7; mri whole body: 7; mri sacrum-isg: 6; mri upper leg: 6; mri chest: 6; mri elbow: 5; mri hip: 5; mri lower leg: 5; mri neck: 4; mri plexus lumbalis: 4; mri upper limb: 4; mri achilles tendon: 4; mri breast biopsy: 3; mri head ohne angio: 3; mri abdomen pelvis: 3; mri finger: 2; mri chest-abdomen: 2; mri lower limb both: 1; mri aorta: 1; mri upper leg both: 1; mri upper arm: 1; mri hand both: 1; dummy: 1; mri lower limbs bds: 1; mri jaw: 1; mri forearm: 1; mri head head-neck angio: 1; mri pelvis leg angio: 1; breast biopsy mri: 1; mri lower limbs: 1; mri upper extremität: 1
- **manufacturer**: siemens: 438; ge: 35; philips: 15
- **scanner_model**: Avanto_fit: 149; Skyra: 92; Skyra_fit: 58; MAGNETOM Vida: 40; DISCOVERY MR750w: 19; Espree: 18; Avanto: 14; SIGNA Pioneer: 14; Aera: 12; MAGNETOM Sola: 12; Prisma: 11; Verio: 9; MAGNETOM Free.Max: 9; MAGNETOM_ESSENZA: 6; Ingenia: 5; Achieva: 4; SymphonyTim: 3; Panorama HFO: 3; MAGNETOM Skyra: 2; SIGNA EXCITE: 1; Achieva dStream: 1; Intera: 1; Skyra3T: 1; MAGNETOM Lumina: 1; SIGNA Voyager: 1; Ingenia Elition X: 1; MAGNETOM Vida Fit: 1
- **scanning_sequence**: SE: 313; GR: 128; ['GR', 'IR']: 22; ['SE', 'IR']: 22; IR: 2; RM: 1
- **magnetic_field_strength**: 3.00: 257; 1.50: 219; 0.55: 9; 1.00: 3
- **gender**: m: 252; f: 236
- **slice_thickness**: n_reported=488, min=0.4, Q1=3, median=3, Q3=3.1, max=8
- **repetition_time**: n_reported=488, min=2.49, Q1=13.925, median=2300, Q3=4292.5, max=13810
- **echo_time**: n_reported=488, min=0.99, Q1=2.4825, median=30, Q3=88, max=159
- **age**: n_reported=488, min=17, Q1=50, median=61, Q3=73, max=99

### split = test (n = 55)

- **split**: test: 55
- **source**: usb: 39; idc: 16
- **institute**: B: 27; C: 18; A: 6; D: 4
- **study_type**: unkown: 16; mri heart: 4; mri knee: 3; mri head: 3; mri whole body: 3; mri abdomen: 3; mri spine: 2; mri shoulder: 2; mri upper leg: 2; mri lumbar spine: 2; mri lower limb: 2; mri neck: 1; mri hand both: 1; mri ankle: 1; mri sacrum-isg: 1; mri finger: 1; mri cervical spine: 1; mri leg: 1; mri head-neck: 1; mri thoracic spine: 1; mri abdomen pelvis: 1; mri wrist: 1; mri head ohne angio: 1; mri pelvis: 1
- **manufacturer**: siemens: 34; ge: 14; philips: 5; unkown: 2
- **scanner_model**: Skyra: 10; Avanto_fit: 7; Skyra_fit: 5; SIGNA EXCITE: 4; Achieva: 3; Prisma: 3; DISCOVERY MR750w: 3; Signa HDxt: 2; GENESIS_SIGNA: 2; unkown: 2; Avanto: 2; Espree: 2; MAGNETOM Vida: 2; SIGNA HDx: 1; OPTIMA MR360: 1; Ingenia: 1; Intera: 1; Aera: 1; SIGNA Pioneer: 1; MAGNETOM Sola: 1; MAGNETOM Vida Fit: 1
- **scanning_sequence**: SE: 25; GR: 21; ['SE', 'IR']: 4; unkown: 2; RM: 2; ['GR', 'IR']: 1
- **magnetic_field_strength**: 1.50: 28; 3.00: 25; <blank>: 2
- **gender**: m: 20; f: 19; <blank>: 16
- **slice_thickness**: n_reported=53, min=0.55, Q1=3, median=3, Q3=4.5, max=10
- **repetition_time**: n_reported=53, min=0, Q1=3.025, median=400, Q3=3800, max=6502
- **echo_time**: n_reported=53, min=0, Q1=0.12, median=4.77, Q3=55.5, max=146.66
- **age**: n_reported=39, min=17, Q1=45, median=57, Q3=67, max=84

### split = train (n = 561)

- **split**: train: 561
- **source**: usb: 449; idc: 111; <blank>: 1
- **institute**: B: 312; C: 126; A: 65; D: 57; <blank>: 1
- **study_type**: unkown: 99; mri abdomen: 54; mri knee: 43; mri cervical spine: 36; mri heart: 36; mri head: 32; mri pelvis: 29; mri breast: 28; mri spine: 28; mri lumbar spine: 17; mri thoracic spine: 16; mri wrist: 11; mri leg: 10; mri shoulder: 10; mri pelvis hip: 10; mri abdomen-pelvis: 9; mri lower limb: 7; mri head-neck: 7; mri ankle: 6; mri chest: 6; mri elbow: 5; mri sacrum-isg: 5; mri hip: 5; mri lower leg: 5; mri plexus lumbalis: 4; mri upper limb: 4; mri achilles tendon: 4; mri upper leg: 4; mri whole body: 4; mri neck: 3; mri breast biopsy: 3; mri head ohne angio: 2; mri abdomen pelvis: 2; mri chest-abdomen: 2; <blank>: 1; mri lower limb both: 1; mri aorta: 1; mri upper leg both: 1; mri upper arm: 1; dummy: 1; mri finger: 1; mri lower limbs bds: 1; mri jaw: 1; mri forearm: 1; mri head head-neck angio: 1; mri pelvis leg angio: 1; breast biopsy mri: 1; mri lower limbs: 1; mri upper extremität: 1
- **manufacturer**: siemens: 404; ge: 115; philips: 28; unkown: 13; <blank>: 1
- **scanner_model**: Avanto_fit: 142; Skyra: 82; Skyra_fit: 53; MAGNETOM Vida: 38; SIGNA EXCITE: 37; GENESIS_SIGNA: 19; Espree: 16; DISCOVERY MR750w: 16; unkown: 13; SIGNA Pioneer: 13; Signa HDxt: 12; Avanto: 12; Achieva: 11; Aera: 11; MAGNETOM Sola: 11; Verio: 9; MAGNETOM Free.Max: 9; Prisma: 8; SIGNA HDx: 6; Intera: 6; Ingenia: 6; MAGNETOM_ESSENZA: 6; Optima MR450w: 4; DISCOVERY MR750: 4; SymphonyTim: 3; Panorama HFO: 3; MAGNETOM Skyra: 2; <blank>: 1; SIGNA Explorer: 1; OPTIMA MR360: 1; DISCOVERY MR450: 1; Achieva dStream: 1; Skyra3T: 1; MAGNETOM Lumina: 1; SIGNA Voyager: 1; Ingenia Elition X: 1
- **scanning_sequence**: SE: 310; GR: 165; RM: 23; ['GR', 'IR']: 21; ['SE', 'IR']: 18; unkown: 13; EP\SE: 6; IR: 3; <blank>: 1; EP\RM: 1
- **magnetic_field_strength**: 1.50: 294; 3.00: 241; <blank>: 14; 0.55: 9; 1.00: 3
- **gender**: m: 238; f: 223; <blank>: 100
- **slice_thickness**: n_reported=547, min=0.4, Q1=3, median=3, Q3=4, max=15
- **repetition_time**: n_reported=547, min=0, Q1=4.1, median=701, Q3=3820, max=13810
- **echo_time**: n_reported=547, min=0, Q1=1.29, median=11, Q3=81, max=159
- **age**: n_reported=461, min=20, Q1=50, median=61, Q3=73, max=99

### split x source

- test / idc: 16
- test / usb: 39
- train / <blank>: 1
- train / idc: 111
- train / usb: 449
