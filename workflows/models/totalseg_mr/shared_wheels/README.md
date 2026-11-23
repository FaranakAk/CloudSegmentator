# Shared MRI-layer wheels (decision D-T3-U = U2)

`Dockerfile` installs `uharfbuzz==0.56.0` from a wheel placed here, verified against
`UHARFBUZZ_WHEEL_SHA256`, with `pip install --no-deps --no-index`. The build fails unless the only change in
`pip freeze` is the added `uharfbuzz==0.56.0` line.

Why: TotalSegmentator commit c59be95b (the T3 variant A′) declares `uharfbuzz<0.56.1,>=0.52`. Installing it in
the shared layer of image B gives B and A′ (built FROM B) identical, satisfied dependencies. TotalSegmentator
does not import uharfbuzz on the inference path.

The wheel is not committed (`*.whl` is git-ignored). It is obtained once in Stage 1B-2b (approval required),
and its file name and SHA-256 are recorded in the Stage 1B-2b record before image B is built.
