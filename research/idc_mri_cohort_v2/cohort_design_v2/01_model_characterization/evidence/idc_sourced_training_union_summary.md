# IDC-sourced TotalSegmentator-MRI v2 images used in training (TS MRI and/or IMPACT-Seg)

- Input meta.csv sha256 (current identity): `9652246d99057f6e0302edb7212544bb01d0040a7efa6040fcce31de07902824`
- Input crosslink sha256 (current identity): `b98beed8cf5975e3e371e5120f4f943699194eaeedee958dd7167f46a6e39e63`
- IDC-sourced dataset images (`source=idc`): 127 (TS-MRI train 111, internal test 16)
- Used in IMPACT-Seg training (>= 1 fold): 95; minimum train-fold count among them: 4 of 5
- Trained on by both models: 84
- IMPACT-Seg training only (TS-MRI internal-test images): 11
- **Union, trained on by at least one model: 122** (= 111 + 95 - 84)
- In neither training set (TS-MRI internal test, not used by IMPACT-Seg): 5

Caveat: linkage by dataset case ID (sNNNN) only, not by file hash or DICOM UID. No IDC SeriesInstanceUID is available for any image (see `evidence/idc_training_series_uid_mapping_search.md`).
