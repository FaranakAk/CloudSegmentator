# IMPACT-Seg MRI inference image for CloudSegmentator: release impact-seg-r5-v1

**Status: technical-validation artifact.** This image was built and checked to show that the CloudSegmentator
workflow can run IMPACT-Seg on MRI. It is for research and technical evaluation only. It is **not a medical
device**, has **not been clinically validated** and must **not** be used for diagnosis, treatment or any clinical
decision. Its anatomical terminology (SNOMED CT) mapping is provisional and is **not** part of this image.

This release is published independently from the Docker Hub account `faranakak`. It is **not endorsed by, affiliated
with or published by** the IMPACT-Seg authors, NCI Imaging Data Commons (IDC), NVIDIA or any institution.

## 1. Identity

| Item | Value |
|---|---|
| Image repository and tag | `docker.io/faranakak/cloudsegmentator-mri:impact-seg-r5-efc1592-run9472bfd-v1` |
| **Registry index digest** (expected to equal the local index; confirmed after the image push) | `sha256:cd231b7922b1665aeb0eb2875969d50d90dc7b62b7e175f0edd13451a0234892` |
| Local image index (before publication) | `sha256:cd231b7922b1665aeb0eb2875969d50d90dc7b62b7e175f0edd13451a0234892` |
| Platform manifest (linux/amd64) | `sha256:e27a16fdf589d1db93db2c3c368644284846ec3fc2308e57417f5296228e4582` |
| Image config | `sha256:9581ecea4620ded555714e889028b0ef31055d5efc7b4046ca970b8908143819` |
| **Image build source** (Dockerfile and baked code) | `FaranakAk/CloudSegmentator` commit `efc159279ee70629eccb77f344c32346d1f801d7`, `workflows/models/impact_seg/Dockerfile` (clean tree) |
| **Runtime Git commit** (WDL and notebooks fetched by the workflow) | `9472bfdf20d5815ab4efa4f303ffde4cef87e174` (a descendant of `efc1592`; the files baked into the image are byte-identical at both commits) |
| Base image | `imagingdatacommons/cloudsegmentator-base@sha256:cc0babf7458c2664b1424bc637fa94dce280c83abad68a8cb9fc3af8cd56b889` (public), itself built `FROM nvidia/cuda:12.5.1-base-ubuntu24.04` |
| Model | IMPACT-Seg 1.9.0, app `fine-3d`, five folds, from Hugging Face `HCedric/IMPACTSeg` revision `21c630b7987c70fac1bd5dd4613f5b3bab56a3d8` |
| Fold weights SHA-256 | fold1 `737150d8…`, fold2 `f9db0070…`, fold3 `ec6b8ef7…`, fold4 `691f6cf3…`, fold5 `f1d6527a…` (full list: `workflows/models/impact_seg/weights/snapshot_sha256.txt`) |
| Engine | `impact-seg-konfai` / `konfai` / `konfai-apps` 1.9.0, torch 2.14.0+cu126 |
| Inference build identity (`inference_build_sha256`) | `c8c693c3…` (from `/opt/impact_seg/image_build.json`) |

The local index digest identifies the image as it was built and validated. The registry index digest is recorded
after the push and is expected to be the same. If it differs, the platform manifest and config digests above are
the authority.

**Image labels.** They are kept unchanged so the validated image stays byte-identical:
- `IMAGE_PURPOSE=internal-validation-only`, and `IMAGE_NAME_ON_DOCKERHUB=none (unpublished internal validation image)`
  from when the image was built. Read them as "technical-validation artifact". The second is out of date: the image
  is now on Docker Hub under the name above.
- `MAINTAINER=IDC <…>` and `maintainer=NVIDIA CORPORATION <…>` are inherited from the public base images. They do
  not mean IDC or NVIDIA maintain or endorse this image. Report issues to the CloudSegmentator fork
  (`FaranakAk/CloudSegmentator`), not to IDC or NVIDIA.

## 2. What was validated
- A local GPU run on one MRI series reproduced the earlier reference run bit for bit: native prediction,
  segmentation, coverage, all five folds and the derived uncertainty outputs.
- A DICOM-SEG was produced from it and audited frame by frame against its source images.
- No accuracy claim is made. For accuracy, see the IMPACT-Seg paper.

## 3. Citation and upstream
Please cite the model if you use it:

> C. Hémon, V. Boussot, M. McCormick, L. Zimmermann, C. Kurz, G. Landry. *IMPACT-Seg: Consistent Anatomical
> Segmentation and Representation Learning Across CT, CBCT, and MRI.* arXiv:2611.32903, 2026.
> https://arxiv.org/abs/2611.32903

- Model weights: https://huggingface.co/HCedric/IMPACTSeg (revision `21c630b7…`)
- Training code: https://github.com/HEMONCedric/IMPACTSeg
- Engine: https://github.com/fideus-labs/KonfAI
- Training dataset and source licences: https://huggingface.co/datasets/HCedric/IMPACTSeg. Several training sources
  are licensed for non-commercial use only. Check that your use is compatible.

## 4. Licences and notices
- **IMPACT-Seg model files** (weights, `model.py`, `fusion.py`, `impactseg.wasm`, configuration): Apache License 2.0.
  See `licenses/IMPACTSeg-LICENSE-Apache-2.0.txt` and the upstream NOTICE, reproduced unchanged in
  `licenses/IMPACTSeg-NOTICE.txt`.
  - **Not inside the image:** the model's own LICENSE and NOTICE files. The image holds only the `fine-3d/` folder.
  - **Not modified:** every model file is byte-identical to the upstream revision.
- **CloudSegmentator code** in the image: Apache License 2.0 (repository `LICENSE`).
- **NVIDIA software:** CUDA runtime and libraries, cuDNN, cuSPARSELt, NCCL, NVSHMEM, the CUDA compatibility
  libraries and the CUDA container base. It is redistributed unmodified and remains subject to NVIDIA's own licence
  terms, which also govern you as a recipient, and nothing here grants broader rights. Texts are in
  `licenses/nvidia/`. Inside the image they are at
  `/opt/impact_seg/venv-inference/lib/python3.12/site-packages/nvidia_*.dist-info/`, `…/nvidia/cusparselt/LICENSE.txt`,
  `/usr/share/doc/cuda-cudart-12-5/copyright` and `/NGC-DL-CONTAINER-LICENSE`. The NCCL and nvidia-ml-py BSD notices
  are reproduced in `licenses/nvidia/`.
- **Other Python and Debian packages:** their licences ship inside the image, in each package's `*.dist-info/` and
  in `/usr/share/doc/*/copyright`. See `THIRD_PARTY_NOTICES.md`.

## 5. Use with CloudSegmentator on Terra
Set `inferenceDocker` to the repository and **registry index digest** above. Set `gitRepo` to
`FaranakAk/CloudSegmentator` and `gitBranch` to the full runtime commit `9472bfdf…`. The model files are baked into
the image and are never downloaded at run time. The workflow downloads only its public IDC input data. Output
delivery to external DICOM stores is not part of this release.

## 6. Known content notes
- **Synthetic self-test files:** layer 20 holds `tmp/t.nii.gz`, `tmp/t_cov.json` and `tmp/t_cov.mha` from the build's
  CPU self-test (random noise). A later layer deletes them, but they stay in the published layer. They contain no
  patient data.
- **Internal path comments:** the comments in `weights/snapshot_sha256.txt` and `vendor/SOURCES.sha256` name internal
  research-folder paths. They are provenance notes only.
- **NVIDIA build tools in Triton:** the bundled Triton package carries NVIDIA developer tools (`ptxas`, `nvdisasm`,
  `cuobjdump`). IMPACT-Seg does not use them. See `THIRD_PARTY_NOTICES.md`.
