# IMPACT-Seg x TotalSegmentator-MRI v2.0.0 cross-link

- IMPACT-Seg TS-MRI case IDs found in split files: 374
- Of these, present in TS-MRI v2.0.0 meta.csv: 374
- By TS-MRI source: {'idc': 95, 'usb': 278, '<blank/absent>': 1}
- By (TS-MRI split, source): {('train', 'idc'): 84, ('test', 'idc'): 11, ('train', 'usb'): 255, ('test', 'usb'): 23, ('train', ''): 1}
- TS-MRI meta.csv IDC-sourced images in total: 127; used by IMPACT-Seg: 95
- Partition patterns across IMPACT-Seg folds for IDC-sourced cases: {('train', 'train', 'train', 'train', 'validation'): 62, ('test', 'train', 'train', 'train', 'train'): 33}

Caveat: linkage by dataset case ID (sNNNN), not by file hash or DICOM UID.
