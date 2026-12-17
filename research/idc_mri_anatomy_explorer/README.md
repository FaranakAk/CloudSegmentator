# IDC MRI Anatomy Explorer v1.0.0: source package

The IDC MRI Anatomy Explorer is a static web dashboard (HTML, CSS and JavaScript, no libraries). It lets you explore all 127,798 MR series of NCI Imaging Data Commons (IDC) release v25 (idc-index-data 25.1.1) by their **metadata-derived** anatomical classification (classifier 0.3-provisional), and shows the cohort and QC records of the 70 series of the companion cohort package. You can filter, search, inspect the evidence for each series, open a series in the IDC viewer, and share a view.

**This is a source package, not a hosted dashboard.** It holds the application code, the build and validation scripts, provenance and validation records. It contains no dataset and no built dashboard, and no hosted copy is published with it. Build the dashboard locally from the companion cohort package [../idc_mri_cohort_v2/](../idc_mri_cohort_v2/), as described below; the result is byte-identical to the validated v1.0.0 release.

**Limits of what it shows:**
- Anatomy is inferred from metadata alone (DICOM fields and documented collection protocols). `verified_anatomical_coverage` stays "unknown".
- Image-based screening was performed for 69 of the 70 cohort-related series. MR052 was rejected at technical QC before visual screening. Screening consisted of AI-assisted research QC and researcher review, without expert anatomical validation.
- A missing QC record never means acceptance. The IDC viewer link form is provisional.

## Requirements

| For | Needs | Tested with |
|---|---|---|
| Regenerating the inputs and building | The cohort package's pinned environment `cohortchar-idc25` ([setup](../idc_mri_cohort_v2/README.md#setup); pins in `../idc_mri_cohort_v2/environment/cohortchar-idc25/pip_freeze.txt`). Network access once, for three IDC side tables (12.7 MB) | Windows 11 x64, CPython 3.12.10, an existing environment identical to the pins |
| The browser test | Node 22 or newer (no packages), Chrome or Edge | Node 26.13.0, Chrome 158 |
| Viewing | Chrome/Edge 80+, Firefox 113+ or Safari 16.4+. The launcher needs Python 3; the single-file edition needs nothing | Chrome 158 |

Other platforms are untested. On Linux or macOS, run the same scripts in the same order with `.venvs/cohortchar-idc25/bin/python`, and pass the browser to the test with `--chrome PATH`.

## Layout

```text
research/
  idc_mri_cohort_v2/              companion package: holds the 17 build inputs (cohort_design_v2/)
  idc_mri_anatomy_explorer/       this package
    app/                          the website: index.html, assets/app.js, assets/styles.css
      data/build_manifest.json    record of the validated v1.0.0 build (inputs, hashes, versions, exclusions)
    build/build.py                builds app/data/explorer_data.json.gz and standalone/ from the cohort package
    tools/serve.py                local web server used by the launcher (standard library only)
    tools/verify_package.py       package, input and output checks
    launch_explorer.bat           double-click launcher (Windows)
    validation/                   independent expected values, browser tests, results, six screenshots
```

## Build and validate from a clean checkout

Tested in Windows PowerShell 5.1. Run the blocks in one PowerShell session, starting at the repository root. `$py` holds the absolute path of the pinned Python, so it stays valid when the location changes; every step stops on a non-zero exit code. Keep the checkout and its sibling `route2` copy in short folders: the longest path in the cohort package is 154 characters, and Windows limits full paths to 260 unless long paths are enabled. Keep the checkout and its sibling `route2` copy in short folders: the longest path in the cohort package is 154 characters, and Windows limits full paths to 260 unless long paths are enabled.

```powershell
$py = (Resolve-Path research\idc_mri_cohort_v2\.venvs\cohortchar-idc25\Scripts\python.exe -ErrorAction Stop).Path
function Invoke-Py { & $py -I -B @args; if ($LASTEXITCODE -ne 0) { throw "exit ${LASTEXITCODE}: $args" } }
```

**1. Regenerate the three large inputs in a separate copy of the cohort package.** They are not stored in Git. Use a copy, because step 2A rewrites `extraction_provenance.json` (a timestamp and the local cache path). The dashboard records that file's SHA-256, so the committed version must stay in place.

```powershell
git archive --format=zip -o ..\route2.zip HEAD research/idc_mri_cohort_v2
Expand-Archive ..\route2.zip -DestinationPath ..\route2
Push-Location ..\route2\research\idc_mri_cohort_v2
Invoke-Py cohort_design_v2\02A_population_inventory\scripts\01_extract_population.py
Invoke-Py cohort_design_v2\02B1b_anatomical_classification\scripts\01_classify.py
```

Step 2A downloads `mr_index`, `volume_geometry_index` and `contrast_index` (12.7 MB) from IDC's public release assets into idc-index's per-user data folder, unless they are already there.

In a public checkout `test_classification.py` passes 56 of 57 tests. The other test, `test_only_the_98_planned_series_differ_from_v02`, needs the superseded v0.2 classification snapshot, which the cohort package omits (see its PACKAGE_CONTENTS.md). It stops with a `FileNotFoundError` for that file. The test does not affect the parquet files, which are checked by hash below. The next block accepts exactly that one error and stops on any other failure:

```powershell
$t = Start-Process $py -ArgumentList '-I -B cohort_design_v2\02B1b_anatomical_classification\tests\test_classification.py' -NoNewWindow -Wait -PassThru -RedirectStandardError test_classification.log
$log = Get-Content test_classification.log -Raw
$bad = [regex]::Matches($log, '(?m)^(ERROR|FAIL): .*$')
if ($t.ExitCode -eq 0) { 'All 57 tests passed.' }
elseif ($log -match 'Ran 57 tests' -and $log -match 'FAILED \(errors=1\)' -and $bad.Count -eq 1 -and
        $bad[0].Value -like 'ERROR: test_only_the_98_planned_series_differ_from_v02 *' -and
        $log -match 'FileNotFoundError: .*classification_v0\.2_snapshot') { '56 of 57 passed; only the documented v0.2-snapshot test could not run.' }
else { throw 'Unexpected test result: stop and inspect test_classification.log.' }
Invoke-Py cohort_design_v2\03_integrated_characterization\scripts\test_rules.py
Invoke-Py cohort_design_v2\03_integrated_characterization\scripts\01_characterize.py
Invoke-Py cohort_design_v2\03_integrated_characterization\scripts\04_duplicate_check.py
Pop-Location
```

Copy only the three parquet files back to the same paths in the repository, after checking their SHA-256:

```powershell
$expected = @{
  '02A_population_inventory\idc_mri_population.parquet' = '329c2a2c1f0515ed0ff192225d51dfb81c3a23c159d7af8e10c536dbe8df410b'
  '02B1b_anatomical_classification\idc_mri_anatomical_classification_provisional.parquet' = '1e9b23356d86ff3087b1eb36fdbaa6df32ae88463b7f56996c9efeaab97e4713'
  '03_integrated_characterization\idc_mri_integrated_characterization.parquet' = '42ee48b9e3733293c25f574792c80584658c1d30ec9a9f2338ce2a7ec78537bd'
}
foreach ($f in $expected.Keys) {
  $src = "..\route2\research\idc_mri_cohort_v2\cohort_design_v2\$f"
  if ((Get-FileHash $src -Algorithm SHA256).Hash -ne $expected[$f]) { throw "SHA-256 differs: $f" }
  Copy-Item $src "research\idc_mri_cohort_v2\cohort_design_v2\$f"
}
```

**2. Build and check:**

```powershell
Set-Location research\idc_mri_anatomy_explorer
Invoke-Py tools\verify_package.py                  # all 17 inputs must match (INP-01)
Invoke-Py build\build.py                           # writes app\data\explorer_data.json.gz, standalone\, app\data\build_manifest.json
Invoke-Py tools\verify_package.py --after-build    # OUT-01: data and standalone equal the v1.0.0 release
Invoke-Py validation\compute_expected.py           # recomputes validation\expected_results.json
git diff --exit-code -- validation/expected_results.json; if ($LASTEXITCODE -ne 0) { throw 'expected_results.json changed' }
node validation\browser_test.mjs; if ($LASTEXITCODE -ne 0) { throw 'browser test failed' }   # 228 checks
```

The build stops if a parquet file or the cohort lock differs from its recorded SHA-256, or a cohort record differs from `cohort_lock.json`. It writes the data deterministically.

Expected differences after these steps, none of them scientific:
- `app/data/build_manifest.json` is rewritten: build time, the hash of this package's `build.py`, the builder and output paths. Inputs, counts and output hashes stay the same.
- `validation/browser_results.json` and the six screenshots are rewritten: timings, memory and rendering vary by machine. The other screenshots are git-ignored.

## Use it

| Edition | How |
|---|---|
| Main app | Double-click `launch_explorer.bat`. It starts a local server on `127.0.0.1` and opens the browser. The app cannot be opened from `app/index.html` directly, because browsers block `fetch()` from `file://` |
| Single file | Open `standalone/idc_mri_anatomy_explorer_standalone.html` (4.4 MB; data, CSS and JavaScript inlined) |

- **Counts:** summary cards, charts and the table use every active filter; the sidebar option counts ignore that filter's own selection.
- **Sharing:** "Share" gives a normal link when `app/` is served from a web host. Inside another page or from a local copy, it gives a view code to paste under "Restore a view". A selected series outside the active filters is marked "Outside current filters".

## Records

- [PACKAGE_CONTENTS.md](PACKAGE_CONTENTS.md): source, adaptations, omissions and recorded hashes.
- [validation/VALIDATION_SUMMARY.md](validation/VALIDATION_SUMMARY.md): what was checked, and the results.
- [DATA_ATTRIBUTION.md](DATA_ATTRIBUTION.md): data terms. The repository's Apache-2.0 licence covers the code only.

## Use of AI assistance

AI tools assisted this work: Claude (Anthropic) helped implement the dashboard, the build and validation scripts and this package, and drafted documentation. The anatomical classification and the cohort QC shown by the dashboard come from the companion cohort package, whose report describes the AI assistance used there. The researcher directed the work, reviewed the AI output, made every scientific decision and takes responsibility for this contribution.
