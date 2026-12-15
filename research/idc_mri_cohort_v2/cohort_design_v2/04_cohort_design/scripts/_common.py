"""Paths, inputs and helpers. Run with .venvs/cohortchar-idc25/Scripts/python.exe -I -B <script>."""
import hashlib, tomllib
from pathlib import Path
import numpy as np, pandas as pd

STEP = Path(__file__).resolve().parents[1]; ROOT = STEP.parent
CHAR = ROOT / "03_integrated_characterization/idc_mri_integrated_characterization.parquet"
POP = ROOT / "02A_population_inventory/idc_mri_population.parquet"
PAIRS = ROOT / "03_integrated_characterization/tables/possible_duplicate_study_pairs.csv"
FRAME = STEP / "candidate_sampling_frame.parquet"; TAB = STEP / "tables"
SHA = {CHAR: "42ee48b9e3733293c25f574792c80584658c1d30ec9a9f2338ce2a7ec78537bd",
       POP: "329c2a2c1f0515ed0ff192225d51dfb81c3a23c159d7af8e10c536dbe8df410b"}
CFG = tomllib.loads((STEP / "config/design.toml").read_text(encoding="utf-8"))


def sha256(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def load_inputs():
    for p, s in SHA.items(): assert sha256(p) == s, f"approved input changed: {p.name}"
    o, pop = pd.read_parquet(CHAR), pd.read_parquet(POP)
    assert (o.SeriesInstanceUID.values == pop.SeriesInstanceUID.values).all()
    return o, pop


def count(d): return dict(n_series=len(d), n_studies=d.StudyInstanceUID.nunique(), n_patient_ids=d.patient_key.nunique(), n_collections=d.collection_id.nunique())
