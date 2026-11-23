# T3 engine wheel and its build provenance (Stage 1B-2b; empty until approved)

`Dockerfile.t3_c59be95b` installs a TotalSegmentator wheel built from commit
`c59be95b839252dd993e1e32ff3369168d9f4eab` into a copy of the final MRI image B, with
`pip install --no-deps --no-index`. Two files go here (both git-ignored):

- `<wheel>.whl`: verified against `ENGINE_WHEEL_SHA256`;
- `<wheel>.whl.provenance.json`: schema `cloudsegmentator.engine_wheel_provenance/1`, with `repository`,
  `commit` (40 hex), `wheel`, `wheel_sha256`, `package_files_sha256` (the launcher's package-file fingerprint of
  the wheel's `totalsegmentator/` files) and the build tool versions. It is written by
  `integration_planning/stage1b0_prefreeze/tools/make_wheel_provenance.py` when the wheel is built.

The image build refuses a provenance whose commit, repository, wheel name or hash differ, and an installed
package whose fingerprint differs from the provenance. The verified result becomes A′'s engine identity
(`git:<commit>`) in run manifests; the version string (2.18.0 for both engines) is never used to identify it.
