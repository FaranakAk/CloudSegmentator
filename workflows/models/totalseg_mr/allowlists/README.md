# Reviewed torch `weights_only` allowlists for `total_mr` (decision N9)

| File | Status | Stack | Checkpoints |
|---|---|---|---|
| `total_mr_torch2.14.0+cu130_numpy2.5.3.REVIEWED.json` | REVIEWED 2026-11-20: N9 technical approval by the researcher (primary reviewer) for exactly four NumPy `(object, pickled_name)` pairs, one alias | torch 2.14.0+cu130, numpy 2.5.3 | Datasets 850/851 `checkpoint_final.pth` (SHA-256 in the file's `checkpoints`) |

An image built without `REVIEWED_ALLOWLIST` carries only `../allowlist.PENDING.json`, and
`ts_mr_restricted_launcher.py run` refuses every inference.

A reviewed allowlist may list `checkpoints` (`{relative .pth path: SHA-256}`). Then it applies to exactly those files:
`check-allowlist` refuses at build time unless the image's `weights_sha256.txt` lists exactly that set, and `run`
refuses unless the verified checkpoints are exactly that set.

## Entry format (schema `cloudsegmentator.torch_allowlist/2`)

Each entry is an explicitly reviewed pair:

```json
{"pickled_name": "numpy.core.multiarray.scalar", "object": "numpy._core.multiarray.scalar"}
```

- **`pickled_name`** is the global name the checkpoint pickle uses.
- **`object`** is the canonical `module.qualname` of the object that gets allowed.

The two differ for numpy aliases. A checkpoint written under numpy 1.x says `numpy.core.…`, while numpy 2.x defines the object in `numpy._core.…`. torch matches a plain allowlisted object only by its canonical name, so such checkpoints are refused unless the pair is explicit.

The launcher accepts a pair only if **all** of these hold:
- both names lie under the permitted `numpy` root;
- `object` is the canonical name of the object it resolves to;
- `pickled_name` resolves to the very same object.

It then passes `(object, pickled_name)` tuples to `torch.serialization.safe_globals`. Bare-name allowlists (schema `/1`) are refused.

## How a reviewed allowlist gets in

1. **Derive** a proposal inside the image that will run it:
   `python3 /opt/totalseg_mr/ts_mr_restricted_launcher.py inspect --weights-root $TOTALSEG_HOME_DIR --manifest /opt/totalseg_mr/weights_sha256.txt --allowlist /opt/totalseg_mr/allowlist.PENDING.json --proposal-out proposal.json`
   - This does restricted meta-device loads with no inference.
   - The output has status `PENDING_REVIEW` and records that image's torch/numpy versions.
   - Alias pairs are flagged in `review_notes`.
   - **Nothing is ever approved automatically.**
2. **Review** every entry and every alias.
   - Set `status: REVIEWED`, `reviewed_by` and `review_date`, and keep the recorded `stack`.
   - Commit it here as `total_mr_torch<ver>_numpy<ver>.REVIEWED.json`.
3. **Build** with `--build-arg REVIEWED_ALLOWLIST=<file name> --build-arg REVIEWED_ALLOWLIST_SHA256=<sha256 of the file>`.

The build runs `check-allowlist`, which refuses to install the file if:
- its hash differs from the pin;
- it is not REVIEWED, or has no reviewer or date;
- an entry is not a genuine `(object, pickled_name)` pair under the `numpy` root;
- its recorded torch/numpy differ from the image's.

**History.** Stage 1B-0 ran this procedure on the pinned CT image's own CT checkpoints (5 entries proposed; reference only). Stage 1B-2b ran it on the MRI checkpoints in the preliminary MRI image (4 entries proposed, one alias); Stage 1B-3 reviewed that proposal into the file above.

Allowlist entries name pickle globals, not data or mappings, so committing them publishes nothing sensitive.
