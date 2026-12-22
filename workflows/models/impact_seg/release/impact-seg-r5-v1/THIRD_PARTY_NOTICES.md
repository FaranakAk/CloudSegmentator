# Third-party components and notices: impact-seg-r5-efc1592-run9472bfd-v1

Every component is redistributed **unmodified**. The licence of each component governs that component; nothing here
grants broader rights. `SP` = `/opt/impact_seg/venv-inference/lib/python3.12/site-packages`.

## Model
| Component | Licence | Text |
|---|---|---|
| IMPACT-Seg `fine-3d` (HF `HCedric/IMPACTSeg` @ `21c630b7…`): five fold weights, `model.py`, `fusion.py`, `impactseg.wasm`, YAML, `app.json`, `extension/` | Apache-2.0 | `licenses/IMPACTSeg-LICENSE-Apache-2.0.txt`; NOTICE in `licenses/IMPACTSeg-NOTICE.txt` (upstream, unchanged) |
| Training data (not distributed) | Per source; several non-commercial | https://huggingface.co/datasets/HCedric/IMPACTSeg |

## NVIDIA software (proprietary unless stated; redistributed unmodified, subject to NVIDIA's terms)
| Component (version) | Location in image | Terms |
|---|---|---|
| CUDA container base (`nvidia/cuda:12.5.1-base-ubuntu24.04`): CUDA runtime 12.5, `cuda-compat-12-5` 555.42.06 | `/usr/local/cuda-12.5/` | NVIDIA Deep Learning Container License, `/NGC-DL-CONTAINER-LICENSE` (`licenses/nvidia/NGC-DL-CONTAINER-LICENSE.txt`). CUDA EULA (last updated 2024-01-12) in `/usr/share/doc/cuda-cudart-12-5/copyright` |
| cuBLAS 12.6.4.1, CUPTI 12.6.80, NVRTC 12.6.85, CUDA runtime 12.6.77, cuFFT 11.3.0.4, cuFile 1.11.1.6, cuRAND 10.3.7.77, cuSOLVER 11.7.1.2, cuSPARSE 12.5.4.2, nvJitLink 12.9.86 (`nvidia-*-cu12` wheels) | `SP/nvidia/<lib>/`, terms in `SP/nvidia_*.dist-info/` | CUDA Toolkit EULA (`licenses/nvidia/CUDA-EULA_as-shipped-in-nvidia-cu12-wheels.txt`; official 12.6.3 text: https://docs.nvidia.com/cuda/archive/12.6.3/eula/index.html) |
| NVSHMEM 3.4.5 (`nvidia-nvshmem-cu12`) | `SP/nvidia/nvshmem/` | Wheel ships the CUDA EULA text. NVSHMEM SLA: https://docs.nvidia.com/nvshmem/api/latest/sla.html |
| cuDNN 9.10.2.21 | `SP/nvidia/cudnn/` | cuDNN SLA (`licenses/nvidia/cuDNN-SLA.txt`) |
| cuSPARSELt 0.7.1 | `SP/nvidia/cusparselt/` | NVIDIA SDK licence (`licenses/nvidia/cuSPARSELt-SLA.txt`) |
| NCCL 2.29.3 | `SP/nvidia/nccl/` | BSD-3-Clause, copyright NVIDIA (`licenses/nvidia/NCCL-LICENSE.txt`, reproduced as its terms require) |
| NVTX 12.6.77 | `SP/nvidia/nvtx/` | Apache-2.0 |
| cuda-bindings 12.9.11, cuda-pathfinder 1.10.0 | `SP/cuda/` | Apache-2.0, copyright NVIDIA |
| nvidia-ml-py 13.615.71 (`pynvml`) | `SP/pynvml.py` | BSD-3-Clause (`licenses/nvidia/nvidia-ml-py-pynvml-BSD-notice.txt`, reproduced as its terms require) |
| NVIDIA tools bundled **inside Triton 3.8.0**: `ptxas`, `ptxas-blackwell`, `nvdisasm`, `cuobjdump`, CUPTI and nvperf static libraries, CUDA headers | `SP/triton/backends/nvidia/` | NVIDIA's terms. The Triton package holds no NVIDIA licence text of its own. IMPACT-Seg does not use these tools |
| `cuda-toolkit` 12.6.3 | metadata only | Installs no files |

## Engine and Python packages
| Component | Licence |
|---|---|
| impact-seg-konfai, konfai, konfai-apps 1.9.0 | Apache-2.0 (`SP/*konfai*-1.9.0.dist-info/licenses/LICENSE`) |
| torch 2.14.0+cu126 | Apache-2.0 AND BSD-2/3-Clause AND MIT AND BSL-1.0 (and LLVM exception); third-party texts in `SP/torch-2.14.0+cu126.dist-info/licenses/` |
| triton 3.8.0 | MIT (except the NVIDIA tools above) |
| SimpleITK 2.5.8 | Apache-2.0, with NOTICE (`*/SimpleITK-2.5.8.dist-info/`) |
| requests 2.34.2 | Apache-2.0, with NOTICE |
| numpy, scipy, huggingface_hub, safetensors and the other locked packages | Permissive (Apache-2.0, BSD, MIT, MPL-2.0, PSF-2.0), each text in its `*.dist-info/` |
| System Python (138 distributions: the public `imagingdatacommons/cloudsegmentator-base`, plus SimpleITK 2.5.8 (Apache-2.0) and idc-index 0.13.7 / idc-index-data 25.1.1 (MIT)) | Each text in `/usr/local/lib/python3.12/dist-packages/*.dist-info/` |
| Ubuntu 24.04 packages (205) | `/usr/share/doc/<package>/copyright` |

## CloudSegmentator
CloudSegmentator code (`/opt/impact_seg/*.py`, `vendor/`, the Dockerfile): Apache-2.0,
https://github.com/FaranakAk/CloudSegmentator/blob/efc159279ee70629eccb77f344c32346d1f801d7/LICENSE
