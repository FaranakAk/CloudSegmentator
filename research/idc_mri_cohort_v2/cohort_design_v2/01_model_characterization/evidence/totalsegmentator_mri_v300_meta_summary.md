# TotalSegmentator MRI dataset v2.0.0 — meta.csv summary

Source file: `evidence/raw/totalsegmentator_mri_dataset_v300/meta.csv` (Zenodo record 14710732, member meta.csv, CRC-verified).
Columns: image_id, institute, study_type, manufacturer, scanner_model, slice_thickness, scanning_sequence, repetition_time, echo_time, magnetic_field_strength, source, split, age, gender

Blank values are reported as `<blank>`; the file does not contain DICOM UIDs.

### All images (n = 1296)

- **split**: train: 1184; test: 112
- **source**: usb: 915; idc: 381
- **institute**: h: 588; p: 368; f: 191; G: 71; E: 12; N: 8; m: 5; Q: 3; H: 3; k: 2; i: 2; `: 2; P: 2; _: 2; W: 2; d: 2; Z: 2; T: 1; n: 1; F: 1; j: 1; B: 1; I: 1; D: 1; L: 1; e: 1; O: 1; J: 1; o: 1; ]: 1; c: 1; ^: 1; b: 1; S: 1; a: 1; M: 1; R: 1; A: 1; C: 1; g: 1; l: 1; U: 1; V: 1; [: 1; K: 1; Y: 1; X: 1; \: 1
- **study_type**: unkown: 299; mri whole body: 286; mri abdomen: 115; mri knee: 67; mri pelvis: 53; mri chest: 47; mri heart: 43; mri head: 38; mri cervical spine: 37; mri spine: 35; mri breast: 28; mri lumbar spine: 20; mri thoracic spine: 17; mri leg: 14; mri shoulder: 14; mri wrist: 12; mri head_k: 12; mri lower leg: 10; mri ankle: 10; mri pelvis hip: 10; mri lower limb: 9; mri abdomen-pelvis: 9; mri abdomen pelvis: 8; mri head-neck: 8; mri elbow: 7; mri sacrum-isg: 7; mri hip: 7; mri upper leg: 7; mri whole body_k: 5; mri neck: 4; mri plexus lumbalis: 4; mri upper limb: 4; mri achilles tendon: 4; mri breast biopsy: 3; mri hand inks: 3; mri head ohne angio: 3; mri hand: 2; mri  aorta: 2; mri forearm: 2; mri neuromuskulaer: 2; mri finger: 2; mri lower limbs bds: 2; mri hypophyse: 2; mri chest-abdomen: 2; mri upper extremität: 2; mri ganzkörper_k: 2; unspecified mr spine: 1; mri  lower limb both: 1; mri upper leg both: 1; mri upper arm: 1; mri hand both: 1; mri lower leg both: 1; dummy: 1; mri jaw: 1; mri neuromuskulaer lower limbs: 1; mri plexus brachialis: 1; mri head head-neck angio: 1; mri pelvis leg angio: 1; mri pelvis_k: 1; mri  abdomen: 1;  breast biopsy mri: 1; mri lower limbs: 1; mri hip _k: 1
- **manufacturer**: siemens: 701; unkown: 427; ge: 131; philips: 35; uih: 1; viewray, inc.: 1
- **scanner_model**: unkown: 427; Skyra: 273; Avanto_fit: 156; Skyra_fit: 58; SIGNA EXCITE: 42; MAGNETOM Vida: 41; MAGNETOM Vida Fit: 32; MAGNETOM Vida fit: 29; GENESIS_SIGNA: 21; DISCOVERY MR750w: 19; Espree: 18; Avanto: 16; Achieva: 15; Signa HDxt: 14; SIGNA Pioneer: 14; Prisma: 13; MAGNETOM Sola: 13; Aera: 12; MAGNETOM Free.Max: 10; Verio: 9; Ingenia: 8; SIGNA HDx: 7; Intera: 7; MAGNETOM_ESSENZA: 6; Optima MR450w: 4; DISCOVERY MR750: 4; SymphonyTim: 4; Panorama HFO: 3; SIGNA Voyager: 2; OPTIMA MR360: 2; MAGNETOM Skyra: 2; MAGNETOM Aera: 2; MAGNETOM Altea: 1; SIGNA Explorer: 1; DISCOVERY MR450: 1; Symphony: 1; Achieva dStream: 1; Skyra3T: 1; MAGNETOM Lumina: 1; Ingenia Elition X: 1; uPMR  790: 1; ViewRay System: 1; MAGNETOM Prisma Fit: 1; MAGNETOM Amira: 1; MAGNETOM Sempra: 1
- **scanning_sequence**: SE: 461; unkown: 427; GR: 298; ['SE', 'IR']: 44; RM: 25; ['GR', 'IR']: 25; EP\SE: 6; Not available: 5; IR: 3; EP\RM: 1; ['IR', 'SE']: 1
- **magnetic_field_strength**: 1.5: 532; 3: 520; <blank>: 207; 15000: 21; 0.55: 10; 1: 3; 3.000000: 1; 3.0: 1; Not available: 1
- **gender**: m: 564; f: 456; <blank>: 276
- **slice_thickness**: n_reported=1085, min=0.4, Q1=3, median=3, Q3=4.8, max=15
- **repetition_time**: n_reported=1083, min=0.002868, Q1=6.64, median=630, Q3=3500, max=52500
- **echo_time**: n_reported=1083, min=0.000768, Q1=2.31, median=11, Q3=66, max=159
- **age**: n_reported=1020, min=0, Q1=20, median=51, Q3=66, max=93

### source = idc (n = 381)

- **split**: train: 344; test: 37
- **source**: idc: 381
- **institute**: h: 252; p: 117; i: 2; N: 2; n: 1; I: 1; D: 1; L: 1; m: 1; `: 1; R: 1; W: 1
- **study_type**: mri whole body: 254; unkown: 115; mri heart: 7; mri lumbar spine: 2; mri spine: 2; mri cervical spine: 1
- **manufacturer**: unkown: 269; ge: 94; philips: 18
- **scanner_model**: unkown: 269; SIGNA EXCITE: 40; GENESIS_SIGNA: 21; Signa HDxt: 14; Achieva: 10; SIGNA HDx: 7; Intera: 6; Optima MR450w: 4; DISCOVERY MR750: 4; OPTIMA MR360: 2; Ingenia: 2; SIGNA Explorer: 1; DISCOVERY MR450: 1
- **scanning_sequence**: unkown: 269; GR: 58; RM: 24; SE: 22; EP\SE: 6; EP\RM: 1; IR: 1
- **magnetic_field_strength**: 1.5: 294; <blank>: 48; 15000: 21; 3: 18
- **gender**: m: 165; <blank>: 115; f: 101
- **slice_thickness**: n_reported=333, min=1.6, Q1=3, median=5, Q3=6, max=15
- **repetition_time**: n_reported=333, min=0.002868, Q1=0.5115, median=13.9, Q3=682, max=11740
- **echo_time**: n_reported=333, min=0.000768, Q1=0.013, median=2.39, Q3=11, max=105
- **age**: n_reported=266, min=20, Q1=51, median=62, Q3=72, max=90

### source = usb (n = 915)

- **split**: train: 840; test: 75
- **source**: usb: 915
- **institute**: h: 336; p: 251; f: 191; G: 71; E: 12; N: 6; m: 4; Q: 3; H: 3; k: 2; P: 2; _: 2; d: 2; Z: 2; T: 1; F: 1; j: 1; B: 1; e: 1; O: 1; J: 1; o: 1; ]: 1; `: 1; c: 1; ^: 1; b: 1; S: 1; a: 1; M: 1; A: 1; C: 1; g: 1; l: 1; U: 1; V: 1; [: 1; K: 1; Y: 1; X: 1; W: 1; \: 1
- **study_type**: unkown: 184; mri abdomen: 115; mri knee: 67; mri pelvis: 53; mri chest: 47; mri head: 38; mri cervical spine: 36; mri heart: 36; mri spine: 33; mri whole body: 32; mri breast: 28; mri lumbar spine: 18; mri thoracic spine: 17; mri leg: 14; mri shoulder: 14; mri wrist: 12; mri head_k: 12; mri lower leg: 10; mri ankle: 10; mri pelvis hip: 10; mri lower limb: 9; mri abdomen-pelvis: 9; mri abdomen pelvis: 8; mri head-neck: 8; mri elbow: 7; mri sacrum-isg: 7; mri hip: 7; mri upper leg: 7; mri whole body_k: 5; mri neck: 4; mri plexus lumbalis: 4; mri upper limb: 4; mri achilles tendon: 4; mri breast biopsy: 3; mri hand inks: 3; mri head ohne angio: 3; mri hand: 2; mri  aorta: 2; mri forearm: 2; mri neuromuskulaer: 2; mri finger: 2; mri lower limbs bds: 2; mri hypophyse: 2; mri chest-abdomen: 2; mri upper extremität: 2; mri ganzkörper_k: 2; unspecified mr spine: 1; mri  lower limb both: 1; mri upper leg both: 1; mri upper arm: 1; mri hand both: 1; mri lower leg both: 1; dummy: 1; mri jaw: 1; mri neuromuskulaer lower limbs: 1; mri plexus brachialis: 1; mri head head-neck angio: 1; mri pelvis leg angio: 1; mri pelvis_k: 1; mri  abdomen: 1;  breast biopsy mri: 1; mri lower limbs: 1; mri hip _k: 1
- **manufacturer**: siemens: 701; unkown: 158; ge: 37; philips: 17; uih: 1; viewray, inc.: 1
- **scanner_model**: Skyra: 273; unkown: 158; Avanto_fit: 156; Skyra_fit: 58; MAGNETOM Vida: 41; MAGNETOM Vida Fit: 32; MAGNETOM Vida fit: 29; DISCOVERY MR750w: 19; Espree: 18; Avanto: 16; SIGNA Pioneer: 14; Prisma: 13; MAGNETOM Sola: 13; Aera: 12; MAGNETOM Free.Max: 10; Verio: 9; MAGNETOM_ESSENZA: 6; Ingenia: 6; Achieva: 5; SymphonyTim: 4; Panorama HFO: 3; SIGNA EXCITE: 2; SIGNA Voyager: 2; MAGNETOM Skyra: 2; MAGNETOM Aera: 2; MAGNETOM Altea: 1; Symphony: 1; Achieva dStream: 1; Intera: 1; Skyra3T: 1; MAGNETOM Lumina: 1; Ingenia Elition X: 1; uPMR  790: 1; ViewRay System: 1; MAGNETOM Prisma Fit: 1; MAGNETOM Amira: 1; MAGNETOM Sempra: 1
- **scanning_sequence**: SE: 439; GR: 240; unkown: 158; ['SE', 'IR']: 44; ['GR', 'IR']: 25; Not available: 5; IR: 2; ['IR', 'SE']: 1; RM: 1
- **magnetic_field_strength**: 3: 502; 1.5: 238; <blank>: 159; 0.55: 10; 1: 3; 3.000000: 1; 3.0: 1; Not available: 1
- **gender**: m: 399; f: 355; <blank>: 161
- **slice_thickness**: n_reported=752, min=0.4, Q1=3, median=3, Q3=3, max=8
- **repetition_time**: n_reported=750, min=2.4, Q1=6.68, median=1100, Q3=4000, max=52500
- **echo_time**: n_reported=750, min=0.99, Q1=2.39, median=15.18, Q3=78.25, max=159
- **age**: n_reported=754, min=0, Q1=9, median=43, Q3=62, max=93

### split = test (n = 112)

- **split**: test: 112
- **source**: usb: 75; idc: 37
- **institute**: h: 46; p: 36; f: 19; G: 6; ]: 1; E: 1; S: 1; N: 1; d: 1
- **study_type**: unkown: 30; mri whole body: 28; mri abdomen: 11; mri knee: 4; mri heart: 4; mri head: 3; mri spine: 2; mri shoulder: 2; mri upper leg: 2; mri chest: 2; mri lumbar spine: 2; mri abdomen pelvis: 2; mri lower limb: 2; mri whole body_k: 2; mri neck: 1; mri hand both: 1; mri neuromuskulaer: 1; mri ankle: 1; mri sacrum-isg: 1; mri finger: 1; mri cervical spine: 1; mri leg: 1; mri head-neck: 1; mri thoracic spine: 1; mri head_k: 1; mri wrist: 1; mri lower limbs bds: 1; mri head ohne angio: 1; mri pelvis_k: 1; mri pelvis: 1
- **manufacturer**: siemens: 57; unkown: 35; ge: 14; philips: 5; uih: 1
- **scanner_model**: unkown: 35; Skyra: 27; Avanto_fit: 7; Skyra_fit: 5; MAGNETOM Vida fit: 5; SIGNA EXCITE: 4; Achieva: 3; Prisma: 3; DISCOVERY MR750w: 3; Signa HDxt: 2; GENESIS_SIGNA: 2; Avanto: 2; Espree: 2; MAGNETOM Vida: 2; SIGNA HDx: 1; OPTIMA MR360: 1; Ingenia: 1; Intera: 1; Aera: 1; SIGNA Pioneer: 1; MAGNETOM Sola: 1; MAGNETOM Vida Fit: 1; uPMR  790: 1; MAGNETOM Prisma Fit: 1
- **scanning_sequence**: unkown: 35; SE: 34; GR: 34; ['SE', 'IR']: 5; RM: 2; ['GR', 'IR']: 1; Not available: 1
- **magnetic_field_strength**: 3: 50; 1.5: 44; <blank>: 15; 15000: 2; 3.0: 1
- **gender**: m: 50; f: 34; <blank>: 28
- **slice_thickness**: n_reported=96, min=0.5469, Q1=3, median=3, Q3=5, max=10
- **repetition_time**: n_reported=96, min=0.003896, Q1=4.03, median=400, Q3=3427.5, max=52500
- **echo_time**: n_reported=96, min=0.001032, Q1=1.33, median=6.385, Q3=52.5, max=146.656
- **age**: n_reported=84, min=2, Q1=16, median=45.5, Q3=64, max=83

### split = train (n = 1184)

- **split**: train: 1184
- **source**: usb: 840; idc: 344
- **institute**: h: 542; p: 332; f: 172; G: 65; E: 11; N: 7; m: 5; Q: 3; H: 3; k: 2; i: 2; `: 2; P: 2; _: 2; W: 2; Z: 2; T: 1; n: 1; F: 1; j: 1; B: 1; I: 1; D: 1; L: 1; e: 1; O: 1; J: 1; o: 1; c: 1; ^: 1; b: 1; a: 1; M: 1; R: 1; A: 1; C: 1; g: 1; l: 1; U: 1; V: 1; [: 1; d: 1; K: 1; Y: 1; X: 1; \: 1
- **study_type**: unkown: 269; mri whole body: 258; mri abdomen: 104; mri knee: 63; mri pelvis: 52; mri chest: 45; mri heart: 39; mri cervical spine: 36; mri head: 35; mri spine: 33; mri breast: 28; mri lumbar spine: 18; mri thoracic spine: 16; mri leg: 13; mri shoulder: 12; mri wrist: 11; mri head_k: 11; mri lower leg: 10; mri pelvis hip: 10; mri ankle: 9; mri abdomen-pelvis: 9; mri elbow: 7; mri hip: 7; mri lower limb: 7; mri head-neck: 7; mri sacrum-isg: 6; mri abdomen pelvis: 6; mri upper leg: 5; mri plexus lumbalis: 4; mri upper limb: 4; mri achilles tendon: 4; mri neck: 3; mri breast biopsy: 3; mri hand inks: 3; mri whole body_k: 3; mri hand: 2; mri  aorta: 2; mri forearm: 2; mri head ohne angio: 2; mri hypophyse: 2; mri chest-abdomen: 2; mri upper extremität: 2; mri ganzkörper_k: 2; unspecified mr spine: 1; mri  lower limb both: 1; mri upper leg both: 1; mri upper arm: 1; mri neuromuskulaer: 1; mri lower leg both: 1; dummy: 1; mri finger: 1; mri lower limbs bds: 1; mri jaw: 1; mri neuromuskulaer lower limbs: 1; mri plexus brachialis: 1; mri head head-neck angio: 1; mri pelvis leg angio: 1; mri  abdomen: 1;  breast biopsy mri: 1; mri lower limbs: 1; mri hip _k: 1
- **manufacturer**: siemens: 644; unkown: 392; ge: 117; philips: 30; viewray, inc.: 1
- **scanner_model**: unkown: 392; Skyra: 246; Avanto_fit: 149; Skyra_fit: 53; MAGNETOM Vida: 39; SIGNA EXCITE: 38; MAGNETOM Vida Fit: 31; MAGNETOM Vida fit: 24; GENESIS_SIGNA: 19; Espree: 16; DISCOVERY MR750w: 16; Avanto: 14; SIGNA Pioneer: 13; Achieva: 12; Signa HDxt: 12; MAGNETOM Sola: 12; Aera: 11; Prisma: 10; MAGNETOM Free.Max: 10; Verio: 9; Ingenia: 7; SIGNA HDx: 6; Intera: 6; MAGNETOM_ESSENZA: 6; Optima MR450w: 4; DISCOVERY MR750: 4; SymphonyTim: 4; Panorama HFO: 3; SIGNA Voyager: 2; MAGNETOM Skyra: 2; MAGNETOM Aera: 2; MAGNETOM Altea: 1; SIGNA Explorer: 1; OPTIMA MR360: 1; DISCOVERY MR450: 1; Symphony: 1; Achieva dStream: 1; Skyra3T: 1; MAGNETOM Lumina: 1; Ingenia Elition X: 1; ViewRay System: 1; MAGNETOM Amira: 1; MAGNETOM Sempra: 1
- **scanning_sequence**: SE: 427; unkown: 392; GR: 264; ['SE', 'IR']: 39; ['GR', 'IR']: 24; RM: 23; EP\SE: 6; Not available: 4; IR: 3; EP\RM: 1; ['IR', 'SE']: 1
- **magnetic_field_strength**: 1.5: 488; 3: 470; <blank>: 192; 15000: 19; 0.55: 10; 1: 3; 3.000000: 1; Not available: 1
- **gender**: m: 514; f: 422; <blank>: 248
- **slice_thickness**: n_reported=989, min=0.4, Q1=3, median=3, Q3=4.45, max=15
- **repetition_time**: n_reported=987, min=0.002868, Q1=6.68, median=647, Q3=3500, max=45930
- **echo_time**: n_reported=987, min=0.000768, Q1=2.39, median=11, Q3=68, max=159
- **age**: n_reported=936, min=0, Q1=20, median=51, Q3=66, max=93

### split x source

- test / idc: 37
- test / usb: 75
- train / idc: 344
- train / usb: 840
