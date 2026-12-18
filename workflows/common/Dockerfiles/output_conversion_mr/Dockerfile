# syntax=docker/dockerfile:1
# ============================================================================
# cloudsegmentator-output-conversion-mr
# ----------------------------------------------------------------------------
# Output-conversion image (nb3) for MRI models: the pinned CT image with a newer
# IDC index. CT workflows keep their own image.
#
# idc-index 0.13.7 requires exactly idc-index-data 25.1.1 (IDC v25) and
# pandas >= 2.2.2, so pandas moves from 1.5.3 to 2.2.3 here. nb3 uses pandas only
# through idc-index. Every other package keeps its version (checked below).
#
# Build: docker build --build-arg GIT_HASH=$(git rev-parse HEAD) -t <tag> .
# ============================================================================
FROM imagingdatacommons/cloudsegmentator-output-conversion@sha256:c3f0ffa716776df66cecb56e6534d88a223a8fe09bf8297e2ac84cfc7b609a14

ARG GIT_HASH
LABEL GIT_HASH=${GIT_HASH} \
      PATH_TO_DOCKERFILE="workflows/common/Dockerfiles/output_conversion_mr/Dockerfile" \
      IMAGE_NAME_ON_DOCKERHUB="none (unpublished)"

RUN set -eu; \
    list() { python3 -m pip list --format=freeze | grep -Ev '^(idc[-_]index([-_]data)?|pandas)=='; }; \
    list > /tmp/before.txt; \
    python3 -m pip install --no-cache-dir idc-index==0.13.7 idc-index-data==25.1.1 pandas==2.2.3; \
    list > /tmp/after.txt; cmp /tmp/before.txt /tmp/after.txt; rm /tmp/before.txt /tmp/after.txt; \
    python3 -m pip check; \
    python3 -c "from idc_index import IDCClient; assert IDCClient().get_idc_version() == 'v25'"
