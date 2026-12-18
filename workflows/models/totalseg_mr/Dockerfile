# syntax=docker/dockerfile:1@sha256:572cebbc2b15e6f84c077742952674889cb63cd5e9b80abdffcbe587b6f19183
# (BuildKit Dockerfile frontend pinned by digest: verified 2026-11-20 as the index of docker/dockerfile:1.)
# ============================================================================
# cloudsegmentator-inference-totalseg-mr  --  INTERNAL VALIDATION ONLY
# ----------------------------------------------------------------------------
# TotalSegmentator MRI (task total_mr) for the harmonized Segmentator workflow.
# Derives FROM the pinned CT TotalSegmentator image (same PyPI TotalSegmentator
# 2.18.0 engine and stack) and adds only:
#   * the total_mr weights (v2.5.0-weights, Datasets 850/851), hash-verified;
#   * the restricted-loading launcher, its pending allowlist and, when a reviewed
#     allowlist exists (decision N9), that allowlist -- installed only if its
#     SHA-256 matches the pinned build argument and it validates for THIS image's
#     torch/numpy (ts_mr_restricted_launcher.py check-allowlist);
#   * the SNOMED mapping, copied from snomed_mappings/ (git-ignored, supplied by
#     the operator from outside the repository; decision N5): the mapping CSV, its
#     status file and -- only once approved -- its approval record;
#   * send_usage_stats=false in the inherited TotalSegmentator config.json (MRI layer
#     only; the launcher's in-process no-op and network block stay in force);
#   * a hash-pinned uharfbuzz==0.56.0 wheel from shared_wheels/ (decision D-T3-U = U2), so B and the
#     T3 variant A' share identical, satisfied dependencies;
#   * idc-index 0.13.7, which requires exactly idc-index-data 25.1.1 (IDC v25);
#   * /opt/totalseg_mr/image_build.json (variant B: base digest, allowlist, engine package fingerprint),
#     read into every run provenance.
# The T3 engine-build variant A' is a separate file (Dockerfile.t3_c59be95b) built
# FROM this image's digest; it never feeds this image.
#
# Not published: no CI job builds this image, and it cannot be built without
#   --build-arg BASE_DIGEST=sha256:<pinned CT TotalSegmentator image digest>
# and the operator-supplied snomed_mappings/ directory. Pushing an image that
# contains MRI weights to a public registry needs the separate release gate
# (G-REL); internal images go to $SEGMENTATOR_REGISTRY only.
#
# Build (from this directory):
#   docker build --build-arg BASE_DIGEST=sha256:<digest> \
#     --build-arg GIT_HASH=$(git rev-parse HEAD) --build-arg SOURCE_STATE=<clean|uncommitted> \
#     --build-arg SOURCE_TREE_SHA256=<working-tree hash, required when uncommitted; see below> \
#     --build-arg UHARFBUZZ_WHEEL=<uharfbuzz-0.56.0-*.whl in shared_wheels/> --build-arg UHARFBUZZ_WHEEL_SHA256=<sha256> \
#     [--build-arg REVIEWED_ALLOWLIST=<file in allowlists/> --build-arg REVIEWED_ALLOWLIST_SHA256=<sha256>] \
#     -t <local tag, or $SEGMENTATOR_REGISTRY/cloudsegmentator-inference-totalseg-mr:<tag>> .
# Source provenance: GIT_HASH is the commit the working tree is based on. SOURCE_STATE=clean only when
# `git status --porcelain` is empty; otherwise SOURCE_STATE=uncommitted and SOURCE_TREE_SHA256 is, from the repository
# root:  git ls-files -co --exclude-standard | LC_ALL=C sort > /tmp/p && git hash-object --stdin-paths < /tmp/p \
#          | paste -d' ' - /tmp/p | sha256sum | cut -c1-64
# (git blob IDs of every tracked and untracked, non-ignored file; nothing is written to the repository). The image
# then does not claim that its Dockerfile is the one at GIT_HASH.
# Image identity: Docker's `.Id` depends on the image store (with the containerd store it is the OCI index or manifest
# digest, not the config digest). Run manifests record the OCI index, platform manifest and config digests separately.
# Without REVIEWED_ALLOWLIST the image carries only allowlist.PENDING.json and
# every inference is refused (by design, until N9 is reviewed).
# ============================================================================
ARG BASE_IMAGE=imagingdatacommons/cloudsegmentator-inference-totalseg
# Deliberately no default: the build fails unless the CT image is pinned by digest.
ARG BASE_DIGEST
FROM ${BASE_IMAGE}@${BASE_DIGEST}

# Source provenance (see header). Deliberately no defaults.
ARG GIT_HASH
ARG SOURCE_STATE
ARG SOURCE_TREE_SHA256=""
ARG REVIEWED_ALLOWLIST=""
ARG REVIEWED_ALLOWLIST_SHA256=""
# Decision D-T3-U = U2 (2026-11-20): a hash-pinned uharfbuzz==0.56.0 wheel in this shared MRI layer, so image B
# and the T3 variant A' (built FROM B) have identical, satisfied dependencies. Deliberately no defaults.
ARG UHARFBUZZ_WHEEL
ARG UHARFBUZZ_WHEEL_SHA256
# PATH_TO_DOCKERFILE is a repository path, not a commit URL: with SOURCE_STATE=uncommitted the file differs from the
# one at GIT_HASH. IMAGE_NAME_ON_DOCKERHUB overrides the CT base image's inherited label (this image is unpublished).
LABEL GIT_HASH=${GIT_HASH} \
      GIT_SOURCE_STATE=${SOURCE_STATE} \
      SOURCE_TREE_SHA256=${SOURCE_TREE_SHA256} \
      PATH_TO_DOCKERFILE="workflows/models/totalseg_mr/Dockerfile" \
      IMAGE_NAME_ON_DOCKERHUB="none (unpublished internal validation image)" \
      IMAGE_PURPOSE="internal-validation-only" \
      REVIEWED_ALLOWLIST="${REVIEWED_ALLOWLIST}" \
      REVIEWED_ALLOWLIST_SHA256="${REVIEWED_ALLOWLIST_SHA256}"

RUN set -eu; \
    echo "${GIT_HASH}" | grep -Eq '^[0-9a-f]{40}$' || { echo "GIT_HASH must be the 40-hex base commit"; exit 1; }; \
    case "${SOURCE_STATE}" in \
      clean) [ -z "${SOURCE_TREE_SHA256}" ] || echo "${SOURCE_TREE_SHA256}" | grep -Eq '^[0-9a-f]{64}$';; \
      uncommitted) echo "${SOURCE_TREE_SHA256}" | grep -Eq '^[0-9a-f]{64}$' || { echo "SOURCE_TREE_SHA256 required"; exit 1; };; \
      *) echo "SOURCE_STATE must be clean or uncommitted"; exit 1;; \
    esac

ENV TOTALSEG_MR_HOME=/opt/totalseg_mr
COPY weights_sha256.txt ts_mr_restricted_launcher.py allowlist.PENDING.json /opt/totalseg_mr/
COPY allowlists/ /opt/totalseg_mr/allowlists/

# uharfbuzz (U2): offline install of the pinned wheel only (no index, no dependency resolution); the
# build fails on a wrong hash, a wrong version, or any other distribution change. `pip list --format=freeze` always
# prints name==version (`pip freeze` prints a file-installed wheel as `name @ file://...`).
COPY shared_wheels/ /tmp/shared_wheels/
RUN set -eu; \
    echo "${UHARFBUZZ_WHEEL_SHA256}" | grep -Eq '^[0-9a-f]{64}$'; \
    case "${UHARFBUZZ_WHEEL}" in uharfbuzz-0.56.0-*.whl) ;; *) echo "UHARFBUZZ_WHEEL must be uharfbuzz-0.56.0-*.whl"; exit 1;; esac; \
    echo "${UHARFBUZZ_WHEEL_SHA256}  /tmp/shared_wheels/${UHARFBUZZ_WHEEL}" | sha256sum -c -; \
    python3 -m pip list --format=freeze | sort > /tmp/freeze_before.txt; \
    python3 -m pip install --no-deps --no-index "/tmp/shared_wheels/${UHARFBUZZ_WHEEL}"; \
    python3 -m pip list --format=freeze | sort > /tmp/freeze_after.txt; \
    test "$(comm -13 /tmp/freeze_before.txt /tmp/freeze_after.txt)" = "uharfbuzz==0.56.0"; \
    test -z "$(comm -23 /tmp/freeze_before.txt /tmp/freeze_after.txt)"; \
    rm -rf /tmp/shared_wheels /tmp/freeze_before.txt /tmp/freeze_after.txt

# IDC index: the CT image carries data release 24.2.2. idc-index 0.13.7 requires exactly idc-index-data 25.1.1; the
# build fails if anything else changes or a dependency conflict is added.
RUN set -eu; \
    list() { python3 -m pip list --format=freeze | grep -Ev '^idc[-_]index([-_]data)?=='; }; \
    list > /tmp/before.txt; python3 -m pip check > /tmp/check_before.txt || true; \
    python3 -m pip install --no-cache-dir idc-index==0.13.7 idc-index-data==25.1.1; \
    list > /tmp/after.txt; cmp /tmp/before.txt /tmp/after.txt; \
    python3 -m pip check > /tmp/check_after.txt || true; cmp /tmp/check_before.txt /tmp/check_after.txt; \
    python3 -c "from idc_index import IDCClient; assert IDCClient().get_idc_version() == 'v25'"; \
    rm /tmp/before.txt /tmp/after.txt /tmp/check_before.txt /tmp/check_after.txt

# total_mr weights (Datasets 850/851). TOTALSEG_HOME_DIR is inherited from the CT
# image. Every extracted file must match the manifest, or the build fails.
RUN totalseg_download_weights -t total_mr \
 && cd "$TOTALSEG_HOME_DIR" \
 && grep -v '^#' /opt/totalseg_mr/weights_sha256.txt | sha256sum -c -

# Telemetry (MRI-only layer; the CT image is untouched): the inherited config.json has
# send_usage_stats=true and a fixed totalseg_id shared by every run of the base image. Set it to
# false here. The launcher's in-process no-op of the usage senders and its outbound-network block
# remain the runtime safeguards; the launcher records the config value in every provenance.
RUN python3 - <<'PY'
import json, os
p = os.path.join(os.environ['TOTALSEG_HOME_DIR'], 'config.json')
cfg = json.load(open(p)) if os.path.exists(p) else {}
cfg['send_usage_stats'] = False
json.dump(cfg, open(p, 'w'), indent=4)
assert json.load(open(p))['send_usage_stats'] is False
print('telemetry disabled in', p)
PY

# Reviewed allowlist (N9), only when both build arguments are given; the launcher
# refuses a wrong hash, an unreviewed file, or a torch/numpy mismatch with this image.
RUN if [ -n "$REVIEWED_ALLOWLIST" ] || [ -n "$REVIEWED_ALLOWLIST_SHA256" ]; then \
      python3 /opt/totalseg_mr/ts_mr_restricted_launcher.py check-allowlist \
        --allowlist "/opt/totalseg_mr/allowlists/${REVIEWED_ALLOWLIST}" \
        --sha256 "${REVIEWED_ALLOWLIST_SHA256}" --install-to /opt/totalseg_mr/allowlist.json; \
    else echo "No reviewed allowlist (N9 pending): inference will be refused by the launcher"; fi

# SNOMED mapping (never stored in this repository). Rules checked here: exactly one
# snomed_mapping_total_mr*.csv; its status file declares its SHA-256; every row has
# MappingStatus; a PROVISIONAL status must not come with an approval record, and an
# APPROVED status requires one (nb3 verifies the approval against the effective mapping).
COPY snomed_mappings/ /opt/totalseg_mr/snomed/
RUN python3 - <<'PY'
import csv, glob, hashlib, json, os
d = '/opt/totalseg_mr/snomed/'
csvs = glob.glob(d + 'snomed_mapping_total_mr*.csv')
assert len(csvs) == 1, csvs
st = json.load(open(d + 'snomed_mapping_status.json'))
sha = hashlib.sha256(open(csvs[0], 'rb').read()).hexdigest()
assert st.get('sha256') == sha, (st.get('sha256'), sha)
rows = list(csv.DictReader(open(csvs[0], encoding='utf-8-sig')))
assert rows and all((r.get('MappingStatus') or '').strip() for r in rows), 'MappingStatus missing'
has_approval = os.path.exists(d + 'snomed_mapping_approval.json')
assert st.get('status') in ('PROVISIONAL', 'APPROVED'), st.get('status')
assert has_approval == (st.get('status') == 'APPROVED'), 'approval record must exist iff status is APPROVED'
print(f"SNOMED mapping OK: {os.path.basename(csvs[0])}, {len(rows)} rows, status {st['status']}, sha256 {sha}")
PY

# Image build record (read by the launcher into every provenance; the image digest itself is taken from
# the container runtime). Variant B = the MRI image; the T3 variant A' (Dockerfile.t3_c59be95b) rewrites it.
ARG BASE_IMAGE
ARG BASE_DIGEST
ARG GIT_HASH
ARG SOURCE_STATE
ARG SOURCE_TREE_SHA256
RUN python3 - <<PY
import hashlib, importlib.util, json, os
spec = importlib.util.spec_from_file_location('L', '/opt/totalseg_mr/ts_mr_restricted_launcher.py')
L = importlib.util.module_from_spec(spec); spec.loader.exec_module(L)
sw = L.software_fingerprint()
assert sw['engine'] and sw['engine']['version'] == '2.18.0', sw['engine']
allow = '/opt/totalseg_mr/allowlist.json'
json.dump({'schema': 'cloudsegmentator.ts_mr_image_build/1', 'variant': 'B', 'purpose': 'internal-validation-only',
           'base_image': '${BASE_IMAGE}', 'base_digest': '${BASE_DIGEST}', 'git_hash': '${GIT_HASH}',
           'source': {'base_commit': '${GIT_HASH}', 'state': '${SOURCE_STATE}',
                      'tree_sha256': '${SOURCE_TREE_SHA256}' or None,
                      'dockerfile': 'workflows/models/totalseg_mr/Dockerfile',
                      'note': 'Dockerfile is the one at base_commit only when state == clean'},
           'reviewed_allowlist': '${REVIEWED_ALLOWLIST}' or None,
           'allowlist_sha256': hashlib.sha256(open(allow, 'rb').read()).hexdigest() if os.path.exists(allow) else None,
           'shared_wheels': {'uharfbuzz': {'version': '0.56.0', 'wheel': '${UHARFBUZZ_WHEEL}',
                                           'wheel_sha256': '${UHARFBUZZ_WHEEL_SHA256}', 'decision': 'D-T3-U = U2'}},
           'distributions_sha256_excluding_engine': sw['distributions_sha256_excluding_engine'],
           'engine': {'source': 'pypi', 'package': 'TotalSegmentator==2.18.0',
                      'package_files_sha256': sw['engine']['package_files_sha256']}},
          open('/opt/totalseg_mr/image_build.json', 'w'), indent=2, sort_keys=True)
print(open('/opt/totalseg_mr/image_build.json').read())
PY
