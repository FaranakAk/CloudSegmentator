# IMPACT-Seg snapshot (build context, git-ignored)

The image build copies `weights/hf/hub/models--HCedric--IMPACTSeg/snapshots/21c630b7987c70fac1bd5dd4613f5b3bab56a3d8/`
and verifies every file against [`snapshot_sha256.txt`](snapshot_sha256.txt) (17 files: the `fine-3d` application
files and `fold1..5.safetensors`); a missing, changed or additional file fails the build.

Supply it from the validated local snapshot (no download), for example:

```
mkdir -p weights/hf/hub/models--HCedric--IMPACTSeg/snapshots
cp -r <validated HF_HOME>/hub/models--HCedric--IMPACTSeg/snapshots/21c630b7987c70fac1bd5dd4613f5b3bab56a3d8 \
      weights/hf/hub/models--HCedric--IMPACTSeg/snapshots/
```

Copy the files themselves, not symlinks into `blobs/` (Docker does not follow symlinks out of the build context).
