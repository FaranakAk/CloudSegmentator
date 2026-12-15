"""Paths, inputs and helpers. Run scripts with .venvs/cohortchar-idc25/Scripts/python.exe -I -B <script>."""
import hashlib
from pathlib import Path
import duckdb, pandas as pd

STEP = Path(__file__).resolve().parents[1]; ROOT = STEP.parent
POP = ROOT / "02A_population_inventory/idc_mri_population.parquet"
ANAT = ROOT / "02B1b_anatomical_classification/idc_mri_anatomical_classification_provisional.parquet"
OUT = STEP / "idc_mri_integrated_characterization.parquet"
SHA = {POP: "329c2a2c1f0515ed0ff192225d51dfb81c3a23c159d7af8e10c536dbe8df410b",
       ANAT: "1e9b23356d86ff3087b1eb36fdbaa6df32ae88463b7f56996c9efeaab97e4713"}


def sha256(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def load_inputs():
    for p, s in SHA.items(): assert sha256(p) == s, f"approved input changed: {p.name}"
    pop, an = pd.read_parquet(POP), pd.read_parquet(ANAT)
    assert (pop.SeriesInstanceUID.values == an.SeriesInstanceUID.values).all() and pop.SeriesInstanceUID.is_unique
    return pop, an
