<!-- Template of the Docker Hub overview. The published text replaces <DOCS_COMMIT_SHA> with the commit that added this folder. -->
# faranakak/cloudsegmentator-mri

Research and technical-validation images for running MRI segmentation models in the CloudSegmentator workflow.
**Not medical devices, not clinically validated, not for clinical use.** Published independently by the
account `faranakak`. Not endorsed by, affiliated with or published by NCI Imaging Data Commons (IDC), NVIDIA or the
model authors. Labels inherited from the base images (`MAINTAINER=IDC …`, `maintainer=NVIDIA …`) do not mean they
maintain or endorse these images.

## impact-seg-r5-efc1592-run9472bfd-v1

IMPACT-Seg 1.9.0 (`fine-3d`, five folds) for MRI, a technical-validation artifact.

| | |
|---|---|
| Pull by digest | `docker.io/faranakak/cloudsegmentator-mri@sha256:cd231b7922b1665aeb0eb2875969d50d90dc7b62b7e175f0edd13451a0234892` |
| Image build source | `FaranakAk/CloudSegmentator` @ `efc159279ee70629eccb77f344c32346d1f801d7` |
| Runtime Git commit | `9472bfdf20d5815ab4efa4f303ffde4cef87e174` |
| Model | Hugging Face `HCedric/IMPACTSeg` @ `21c630b7987c70fac1bd5dd4613f5b3bab56a3d8` |

**Full release documentation, licences and notices** (versioned):
https://github.com/FaranakAk/CloudSegmentator/tree/<DOCS_COMMIT_SHA>/workflows/models/impact_seg/release/impact-seg-r5-v1

**Cite:** C. Hémon, V. Boussot, M. McCormick, L. Zimmermann, C. Kurz, G. Landry, *IMPACT-Seg: Consistent
Anatomical Segmentation and Representation Learning Across CT, CBCT, and MRI*, arXiv:2611.32903 (2026).
Upstream links:
- Model: https://huggingface.co/HCedric/IMPACTSeg
- Code: https://github.com/HEMONCedric/IMPACTSeg
- Engine: https://github.com/fideus-labs/KonfAI

**Licences:**
- **IMPACT-Seg model files:** Apache-2.0. The upstream NOTICE, reproduced in full:

  > IMPACTSeg / IMPACT-Seg
  > Copyright 2026 IMPACTSeg contributors.
  > Project code is distributed under the Apache License, Version 2.0.
  >
  > Scientific attribution (draft manuscript): Cédric Hémon, Valentin Boussot,
  > Christopher Kurz and Guillaume Landry.
  >
  > IMPACTSeg uses KonfAI (https://github.com/fideus-labs/KonfAI), PyTorch,
  > nnU-Net-style residual encoder architectures, SimpleITK and other separately
  > licensed dependencies. Dependency copyrights and licenses remain their own.
  >
  > This NOTICE is informational and does not replace the original dataset terms
  > or authorize redistribution of third-party data or model binaries.

- **NVIDIA components** (CUDA, cuDNN, cuSPARSELt, NCCL, NVSHMEM, the CUDA container base): redistributed
  unmodified under NVIDIA's licence terms, which also bind recipients. Their texts are in the image and in the
  release documentation.
- **Everything else:** each component's own licence, shipped inside the image.
- **Training data:** several training datasets are non-commercial. See the dataset card at
  https://huggingface.co/datasets/HCedric/IMPACTSeg.
