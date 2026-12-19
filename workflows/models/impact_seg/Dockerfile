# syntax=docker/dockerfile:1@sha256:572cebbc2b15e6f84c077742952674889cb63cd5e9b80abdffcbe587b6f19183
# (BuildKit Dockerfile frontend pinned by digest, as workflows/models/totalseg_mr/Dockerfile.)
# ============================================================================
# cloudsegmentator-inference-impact-seg  --  INTERNAL VALIDATION ONLY
# ----------------------------------------------------------------------------
# IMPACT-Seg 1.9.0 (KonfAI 1.9.0, HF HCedric/IMPACTSeg@21c630b7, app fine-3d) for the harmonized workflow.
# FROM the shared CUDA base (Python 3.12, nb1 tooling, papermill) and adds only:
#   * /opt/impact_seg/venv-inference: the validated engine environment, from a hashed Linux lock
#     (lock/inference.linux.lock.txt; --no-deps --require-hashes --only-binary :all:, then pip check);
#   * /opt/impact_seg/venv-analysis: numpy / scipy / SimpleITK for the downstream CPU fold agreement
#     (impact_seg_analysis.py -> impact_seg_derive.py); nb2 never runs it;
#   * SimpleITK in the system Python (nb2 and the shared segmentator_mri checks), from lock/system.linux.lock.txt;
#   * idc-index 0.13.7, which requires exactly idc-index-data 25.1.1 (IDC v25), as in totalseg_mr;
#   * the HF snapshot (application files and the five fold checkpoints), every file verified against
#     weights/snapshot_sha256.txt; nothing is downloaded at build or run time (HF_HUB_OFFLINE in the launcher);
#   * the launcher, restoration module, nb2 module, the downstream analysis entry point and derivation script, the
#     byte-identical vendored research modules, and this Dockerfile;
#   * the SNOMED mapping from snomed_mappings/ when the operator supplies one (optional; same rules as totalseg_mr);
#   * /opt/impact_seg/image_build.json. Its inference part (C.INFERENCE_BUILD_KEYS) is bound into every output
#     identity; its 'analysis' section (downstream code, its vendored module and lock) is fingerprinted and checked
#     but not bound, so an analysis-only change does not invalidate inference results.
#
# Not published. It cannot be built without:
#   --build-arg BASE_DIGEST=sha256:<digest of imagingdatacommons/cloudsegmentator-base>   (no default)
#   lock/{inference,analysis,system}.linux.lock.txt     (lock/build_linux_lock.py; needs network, not committed yet)
#   weights/hf/hub/models--HCedric--IMPACTSeg/snapshots/21c630b7987c70fac1bd5dd4613f5b3bab56a3d8/fine-3d/...
#                                                       (operator-supplied, git-ignored; see weights/README.md)
# Internal images go to $SEGMENTATOR_REGISTRY only; publishing an image with these weights needs the release gate.
#
# Build (from this directory):
#   docker build --build-arg BASE_DIGEST=sha256:<digest> \
#     --build-arg GIT_HASH=$(git rev-parse HEAD) --build-arg SOURCE_STATE=<clean|uncommitted> \
#     --build-arg SOURCE_TREE_SHA256=<required when uncommitted; computed as in totalseg_mr/Dockerfile> \
#     -t <local tag, or $SEGMENTATOR_REGISTRY/cloudsegmentator-inference-impact-seg:<tag>> .
# ============================================================================
ARG BASE_IMAGE=imagingdatacommons/cloudsegmentator-base
# Deliberately no default: the build fails unless the base image is pinned by digest.
ARG BASE_DIGEST
FROM ${BASE_IMAGE}@${BASE_DIGEST}

ARG GIT_HASH
ARG SOURCE_STATE
ARG SOURCE_TREE_SHA256=""
LABEL GIT_HASH=${GIT_HASH} \
      GIT_SOURCE_STATE=${SOURCE_STATE} \
      SOURCE_TREE_SHA256=${SOURCE_TREE_SHA256} \
      PATH_TO_DOCKERFILE="workflows/models/impact_seg/Dockerfile" \
      IMAGE_NAME_ON_DOCKERHUB="none (unpublished internal validation image)" \
      IMAGE_PURPOSE="internal-validation-only"

RUN set -eu; \
    echo "${GIT_HASH}" | grep -Eq '^[0-9a-f]{40}$' || { echo "GIT_HASH must be the 40-hex base commit"; exit 1; }; \
    case "${SOURCE_STATE}" in \
      clean) [ -z "${SOURCE_TREE_SHA256}" ] || echo "${SOURCE_TREE_SHA256}" | grep -Eq '^[0-9a-f]{64}$';; \
      uncommitted) echo "${SOURCE_TREE_SHA256}" | grep -Eq '^[0-9a-f]{64}$' || { echo "SOURCE_TREE_SHA256 required"; exit 1; };; \
      *) echo "SOURCE_STATE must be clean or uncommitted"; exit 1;; \
    esac

ENV IMPACT_SEG_HOME=/opt/impact_seg
COPY lock/ /opt/impact_seg/lock/

# Engine and analysis venvs: no pip inside them (python3 -m venv --without-pip needs no ensurepip); the system pip
# installs into each with --python. Hash-checked wheels only, no dependency resolution, then pip check.
RUN set -eu; cd /opt/impact_seg; \
    for v in inference analysis; do \
      test -s "lock/${v}.linux.lock.txt" || { echo "lock/${v}.linux.lock.txt missing: run lock/build_linux_lock.py"; exit 1; }; \
      python3 -m venv --without-pip "venv-${v}"; \
      python3 -m pip --python "venv-${v}/bin/python" install --no-cache-dir --no-deps --require-hashes \
        --only-binary :all: -r "lock/${v}.linux.lock.txt"; \
      python3 -m pip --python "venv-${v}/bin/python" check; \
      python3 -m pip --python "venv-${v}/bin/python" list --format=freeze | sort > "lock/${v}.installed.txt"; \
    done

# System Python: SimpleITK only (hash-checked); nothing else may change.
RUN set -eu; cd /opt/impact_seg; \
    test -s lock/system.linux.lock.txt || { echo "lock/system.linux.lock.txt missing"; exit 1; }; \
    python3 -m pip list --format=freeze | sort > /tmp/before.txt; \
    python3 -m pip install --no-cache-dir --no-deps --require-hashes --only-binary :all: -r lock/system.linux.lock.txt; \
    python3 -m pip list --format=freeze | sort > /tmp/after.txt; \
    test "$(comm -13 /tmp/before.txt /tmp/after.txt | grep -iv '^simpleitk==2.5.8$' || true)" = ""; \
    test -z "$(comm -23 /tmp/before.txt /tmp/after.txt)"; \
    python3 -c "import SimpleITK, nibabel; assert SimpleITK.Version_VersionString() == '2.5.8'"; \
    rm /tmp/before.txt /tmp/after.txt

# IDC index (as totalseg_mr): idc-index 0.13.7 requires exactly idc-index-data 25.1.1; nothing else may change.
RUN set -eu; \
    list() { python3 -m pip list --format=freeze | grep -Ev '^idc[-_]index([-_]data)?=='; }; \
    list > /tmp/before.txt; python3 -m pip check > /tmp/check_before.txt || true; \
    python3 -m pip install --no-cache-dir idc-index==0.13.7 idc-index-data==25.1.1; \
    list > /tmp/after.txt; cmp /tmp/before.txt /tmp/after.txt; \
    python3 -m pip check > /tmp/check_after.txt || true; cmp /tmp/check_before.txt /tmp/check_after.txt; \
    python3 -c "from idc_index import IDCClient; assert IDCClient().get_idc_version() == 'v25'"; \
    rm /tmp/before.txt /tmp/after.txt /tmp/check_before.txt /tmp/check_after.txt; \
    python3 -m pip list --format=freeze | sort > /opt/impact_seg/lock/system.installed.txt

# HF snapshot (operator-supplied build context). Every file must match the manifest and no other file may exist.
COPY weights/snapshot_sha256.txt /opt/impact_seg/weights/snapshot_sha256.txt
COPY weights/hf/hub/models--HCedric--IMPACTSeg/snapshots/ /opt/impact_seg/hf/hub/models--HCedric--IMPACTSeg/snapshots/
RUN set -eu; cd /opt/impact_seg/hf/hub/models--HCedric--IMPACTSeg/snapshots/21c630b7987c70fac1bd5dd4613f5b3bab56a3d8; \
    grep -v '^#' /opt/impact_seg/weights/snapshot_sha256.txt | sha256sum -c --quiet -; \
    test "$(find . -type f | wc -l)" = "$(grep -vc '^#' /opt/impact_seg/weights/snapshot_sha256.txt)"; \
    test "$(ls /opt/impact_seg/hf/hub/models--HCedric--IMPACTSeg/snapshots)" = "21c630b7987c70fac1bd5dd4613f5b3bab56a3d8"

# Code. vendor/ must be byte-identical to the validated research modules.
COPY impact_seg_common.py impact_seg_launcher.py impact_seg_restore.py impact_seg_nb2.py \
     impact_seg_analysis.py impact_seg_derive.py Dockerfile /opt/impact_seg/
COPY vendor/ /opt/impact_seg/vendor/
RUN set -eu; cd /opt/impact_seg/vendor && grep -v '^#' SOURCES.sha256 | sha256sum -c -; \
    cd /opt/impact_seg; \
    venv-inference/bin/python -B -I impact_seg_launcher.py verify-install --hf-home /opt/impact_seg/hf \
      --manifest weights/snapshot_sha256.txt --provenance /tmp/install.json || { cat /tmp/install.json; exit 1; }
RUN python3 - <<'PY'
# CPU self-test of the coverage path (KonfAI transforms only, no model): an oblique synthetic image.
import json, subprocess, numpy as np, nibabel as nib
a = np.eye(4); c, s = np.cos(np.radians(5)), np.sin(np.radians(5))
a[:3, :3] = np.array([[1.2 * c, 0, 3 * s], [0, 1.2, 0], [-1.2 * s, 0, 3 * c]])
nib.save(nib.Nifti1Image(np.random.default_rng(0).normal(100, 20, (48, 40, 20)).astype(np.int16), a), '/tmp/t.nii.gz')
subprocess.run(['/opt/impact_seg/venv-inference/bin/python', '-B', '-I', '/opt/impact_seg/impact_seg_launcher.py',
                'coverage', '--input', '/tmp/t.nii.gz', '--output', '/tmp/t_cov.mha', '--record', '/tmp/t_cov.json'],
               check=True)
r = json.load(open('/tmp/t_cov.json'))
assert r['status'] == 'OK' and r['uncovered'] > 0 and not r['canonical_is_signed_permutation'], r
print('coverage self-test OK:', r['uncovered'], 'uncovered of', r['voxels'], '| reconstruction disagreement',
      r['reconstruction']['disagreement_voxels'])
PY
RUN rm -f /tmp/t.nii.gz /tmp/t_cov.mha /tmp/t_cov.json

# SNOMED mapping (optional; never stored in this repository). If a CSV is supplied: exactly one
# snomed_mapping_impact_seg*.csv, a status file declaring its SHA-256, MappingStatus on every row, and an approval
# record if and only if the status is APPROVED (nb3 verifies the approval against the effective mapping).
COPY snomed_mappings/ /opt/impact_seg/snomed/
RUN python3 - <<'PY'
import csv, glob, hashlib, json, os
d = '/opt/impact_seg/snomed/'
csvs = glob.glob(d + 'snomed_mapping_impact_seg*.csv')
if not csvs:
    print('No SNOMED mapping baked: nb3 delivery needs snomedMappingPath plus an approval record')
    raise SystemExit(0)
assert len(csvs) == 1, csvs
st = json.load(open(d + 'snomed_mapping_status.json'))
sha = hashlib.sha256(open(csvs[0], 'rb').read()).hexdigest()
assert st.get('sha256') == sha, (st.get('sha256'), sha)
rows = list(csv.DictReader(open(csvs[0], encoding='utf-8-sig')))
assert rows and all((r.get('MappingStatus') or '').strip() for r in rows), 'MappingStatus missing'
assert st.get('status') in ('PROVISIONAL', 'APPROVED'), st.get('status')
assert os.path.exists(d + 'snomed_mapping_approval.json') == (st['status'] == 'APPROVED'), 'approval iff APPROVED'
print(f"SNOMED mapping OK: {os.path.basename(csvs[0])}, {len(rows)} rows, status {st['status']}, sha256 {sha}")
PY

# Image build record. The inference part is bound into every output identity (C.inference_build_sha256); the
# 'analysis' section is checked by nb2 but not bound.
ARG BASE_IMAGE
ARG BASE_DIGEST
ARG GIT_HASH
ARG SOURCE_STATE
ARG SOURCE_TREE_SHA256
RUN python3 - <<PY
import hashlib, json, os
h = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
home = '/opt/impact_seg'
inst = json.load(open('/tmp/install.json'))
locks = sorted(f for f in os.listdir(f'{home}/lock') if f.endswith('.txt'))
json.dump({'schema': 'cloudsegmentator.impact_seg_image_build/2', 'purpose': 'internal-validation-only',
           'base_image': '${BASE_IMAGE}', 'base_digest': '${BASE_DIGEST}', 'git_hash': '${GIT_HASH}',
           'source': {'base_commit': '${GIT_HASH}', 'state': '${SOURCE_STATE}',
                      'tree_sha256': '${SOURCE_TREE_SHA256}' or None,
                      'dockerfile': 'workflows/models/impact_seg/Dockerfile',
                      'note': 'Dockerfile is the one at base_commit only when state == clean'},
           'dockerfile_sha256': h(f'{home}/Dockerfile'),
           'locks_sha256': {f: h(f'{home}/lock/{f}') for f in locks if not f.startswith('analysis.')},
           'inference_distributions_sha256': inst['distributions_sha256'],
           'snapshot_manifest_sha256': h(f'{home}/weights/snapshot_sha256.txt'),
           'code_sha256': {f: h(f'{home}/{f}') for f in ('impact_seg_common.py', 'impact_seg_launcher.py',
                                                         'impact_seg_restore.py', 'impact_seg_nb2.py')},
           'vendor_sha256': {'ims_geometry.py': h(f'{home}/vendor/ims_geometry.py')},
           'analysis': {'code_sha256': {f: h(f'{home}/{f}') for f in ('impact_seg_analysis.py', 'impact_seg_derive.py')},
                        'vendor_sha256': {'ims_analysis.py': h(f'{home}/vendor/ims_analysis.py')},
                        'locks_sha256': {f: h(f'{home}/lock/{f}') for f in locks if f.startswith('analysis.')}}},
          open(f'{home}/image_build.json', 'w'), indent=2, sort_keys=True)
print(open(f'{home}/image_build.json').read())
PY
RUN rm -f /tmp/install.json
