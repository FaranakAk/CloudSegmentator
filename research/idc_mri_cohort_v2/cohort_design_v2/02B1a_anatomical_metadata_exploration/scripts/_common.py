"""Shared helpers for Step 2B.1a (exploration of anatomical metadata; no labels are assigned).

Run with: .venvs/cohortchar-idc25/Scripts/python.exe -I <script>
Input: the approved Step 2A parquet (read only) and packaged idc-index-data 25.1.1 tables.

The lexicon records which anatomical WORDS occur in a text. A match means "this word is
present", never "this region was imaged". `MENTION_GROUPS` are provisional, coarse groups used
only to compare fields with each other; they are not proposed anatomical categories.
"""
from __future__ import annotations

import re
import sys
import unicodedata
from pathlib import Path

sys.dont_write_bytecode = True
import duckdb
import pandas as pd

OUT = Path(__file__).resolve().parents[1]
STEP2A = OUT.parent / "02A_population_inventory"
PARQUET = STEP2A / "idc_mri_population.parquet"
PARQUET_SHA256 = "329c2a2c1f0515ed0ff192225d51dfb81c3a23c159d7af8e10c536dbe8df410b"
SUP, FIG, REF = OUT / "supporting", OUT / "figures", OUT / "reference"

# (concept, mention group, regex on normalised text, note)
LEXICON = [
    ("brain", "head", r"brain|cerebr|crani|\bgbm\b|\bk ?9 srs\b|temporal lobe", ""),
    ("head", "head", r"\b(aa)?head(?! coil)|\bskull\b(?! ?mid)|\bhd wow\b", "'HEAD COIL' is excluded"),
    ("inner ear / IAC", "head", r"\bi ?a ?c\b|\biams?\b|\biam s\b|\bear\b|trigeminal|optic ?canal|orbit", ""),
    ("neck", "neck", r"\bneck\b(?! spine)|headneck|thyroid|brachial ?plexus", ""),
    ("spine", "spine", r"spine(?!cho)|spinal|\b[ctl] ?spi?n?e?\b|\blumbar|\bsacr|lumbosacr|\bcervical\b(?! cancer)|\bmyelo",
     "'cervical' alone is ambiguous (spine or uterine cervix)"),
    ("breast", "breast", r"breas|brea\b|breat\b|breamr|bresast|greast|\bbre\b|\bbrst|\b(uni|bil)br\b|\bbr\b|mamm|\bmrm\b|\bmrmam\b|\bbrca\b",
     "includes misspellings and the abbreviations BR, BRST, MRM"),
    ("axilla", "chest", r"axill", ""),
    ("chest / thorax", "chest", r"\bchest|thorax|\bthoracic\b(?! spine)|\blungs?\b|cardiac|\bheart\b|mediast|thymus",
     "'thoracic' alone is ambiguous (thorax or thoracic spine)"),
    ("esophagus", "chest", r"o?esophag", ""),
    ("abdomen", "abdomen", r"\babd(?!uct)|abdom|abpel|brzusz|brzuch|retroperit|periton|chabd", ""),
    ("liver / biliary", "abdomen", r"\bliver|hepat|mrcp|\bcholan|billiary|biliary|billary|portal vein|\bcbd\b|eovist", ""),
    ("kidney / urinary", "abdomen", r"kidney|\brenals?\b|\bkid\b|adrenal|urogra", ""),
    ("pancreas", "abdomen", r"pancr|\bpanc\b", ""),
    ("stomach / colon", "abdomen", r"stomach|\bcolon\b|gastric|bowel|enterogr", ""),
    ("pelvis", "pelvis", r"pelv|\bpel\b|abpel|miednic|malyi taz|buttock|abdome inferior", ""),
    ("prostate", "pelvis", r"prosta", ""),
    ("bladder", "pelvis", r"(?<!gall)(?<!gall )bladder", ""),
    ("rectum / anus", "pelvis", r"rectum|rectal\b(?! coil)|\banal\b", ""),
    ("uterus / cervix / ovary", "pelvis", r"uterus(?! removed)|uterine|uteri\b|\bcervix|endometr|\bovar(y|ian|ies)|myometr|cervical cancer", ""),
    ("shoulder", "upper limb", r"shoulder|epaule|scapula", ""),
    ("arm / hand", "upper limb", r"\barms?\b|\bbras\b|humer|elbow|forearm|\bwrist|\bhand\b|upper ?(extrem|limb)", ""),
    ("hip", "lower limb", r"\bhips?\b|hanche", "'hip' may lie in a pelvic field of view"),
    ("thigh / femur", "lower limb", r"thigh|cuisse|femur|femor|\bskull ?mid ?thigh", ""),
    ("knee", "lower limb", r"\bknees?\b|genou", ""),
    ("lower leg / foot", "lower limb", r"\blegs?\b|\bcalf\b|jambe|\btibi?a?\b|ankle|\bfoot\b|\bfeet\b|lower ?(extrem|limb)|lwr extr", ""),
    ("extremity (unspecified)", "limb unspecified", r"(?<!upper )(?<!lower )(?<!lwr )extrem|\bextru 00c9mit|\blimb\b(?<!upper limb)(?<!lower limb)|os longs", ""),
    ("whole body", "whole body", r"whole ?body|total ?body|skull ?mid ?thigh|\bcadaver\b", ""),
    ("phantom", "phantom", r"phantom|\bdro\b", ""),
]
_LEX = [(c, g, re.compile(p)) for c, g, p, _ in LEXICON]
GROUP_ORDER = ["head", "neck", "spine", "chest", "breast", "abdomen", "pelvis", "upper limb", "lower limb",
               "limb unspecified", "whole body", "phantom"]

# Pairs that can be true together or that differ only in level of detail
ADJACENT = {frozenset(p) for p in [("chest", "breast"), ("abdomen", "pelvis"), ("head", "neck"), ("neck", "spine"),
                                   ("chest", "abdomen"), ("pelvis", "lower limb"), ("limb unspecified", "upper limb"),
                                   ("limb unspecified", "lower limb"), ("chest", "upper limb")]}

ACQ = re.compile(r"\bt ?[12]|\bt2|tse|fse|\bse\b|spgr|flair|stir|tirm|dwi|diff|\badc|bval|\bb ?\d{2,4}\b|dti|dce|dyn|perf|vibe|vibrant|lava|"
                 r"thrive|fl[23]d|tfl|flash|ffe|fame|haste|ssfse|space|\bspc|mprage|bravo|fiesta|trufi|ciss|dixon|ideal|"
                 r"water|\bfat|\bfs\b|spair|\bax|axial|\btra|\bcor|\bsag|obl|plane|localiz|localis|\bloc\b|scout|survey|"
                 r"\bpre\b|\bpost|gad|contrast|\bcm\b|\bsub|mip|mpr|recon|reform|calib|asset|\bph ?\d|phase|map|\bser\b|"
                 r"\bpe ?\d|\bgre\b|grass|rodeo|epi|ep2d|\b[23] ?d\b|twist|tricks|proc?essed|mask|bolus|\bcad\b|\bpd\b|\bpjn\b|"
                 r"mrsi|csi|spectro|field ?map|average|\biso|\bir\b|average|views|fov|\bmr\b|\bmri\b|w wo|collection|\bref")
LAT = [("bilateral", re.compile(r"bilat|\bbil?\b|both")), ("left", re.compile(r"left|\blt\b|gauche|links|\bl\b")),
       ("right", re.compile(r"right|\brt\b|droite|rechts|\br\b"))]
LANG = [("Dutch", re.compile(r"prostaat|kanker|detectie|kliniek|stadiering|diffusie|perfusie|spoelen|dynamisch")),
        ("Polish", re.compile(r"miednic|brzusz|brzuch|jamy|wielofazowo|dynamiczna|cholangiografia|kontrastem")),
        ("Portuguese", re.compile(r"ressonancia|abdome\b|\bpelve\b|difusao|subtracao|linfonodos")),
        ("French", re.compile(r"\birm\b|cuisse|hanche|gauche|droite|epaule|jambe|\bbras\b|extremite")),
        ("Russian (transliterated)", re.compile(r"malyi taz"))]


def norm(s) -> str:
    if s is None or (isinstance(s, float) and s != s):
        return ""
    s = unicodedata.normalize("NFKD", str(s)).encode("ascii", "ignore").decode().lower()
    return re.sub(r"\s+", " ", re.sub(r"[^a-z0-9]+", " ", s)).strip()


def concepts(s) -> list[str]:
    t = norm(s)
    return [c for c, _, rx in _LEX if t and rx.search(t)]


def groups(s) -> list[str]:
    t = norm(s)
    g = {g for _, g, rx in _LEX if t and rx.search(t)}
    return [x for x in GROUP_ORDER if x in g]


def content_type(s) -> str:
    t = norm(s)
    if not t:
        return "missing"
    if concepts(s):
        return "anatomical term"
    return "acquisition or processing terms only" if ACQ.search(t) else "no recognised term"


def relation(a, b) -> str:
    """Compare two lists of mention groups."""
    a, b = set(a), set(b)
    if not a or not b:
        return "not comparable"
    if a == b:
        return "same groups"
    if a & b:
        return "partial overlap"
    if "whole body" in a | b or any(frozenset((x, y)) in ADJACENT for x in a for y in b):
        return "different but adjacent or nested"
    return "no overlap"


def load() -> pd.DataFrame:
    import hashlib
    assert hashlib.sha256(PARQUET.read_bytes()).hexdigest() == PARQUET_SHA256, "Step 2A parquet changed"
    df = duckdb.sql(f"""SELECT collection_id, PatientID, collection_id||'/'||PatientID AS patient_key, StudyInstanceUID,
        SeriesInstanceUID, nullif(trim(BodyPartExamined),'') AS bpe, nullif(trim(StudyDescription),'') AS study_desc,
        nullif(trim(SeriesDescription),'') AS series_desc, BodyPartExamined, StudyDescription, SeriesDescription,
        instanceCount, regularly_spaced_3d_volume AS regular, ImageOrientationPatient AS iop, slice_spacing_mm,
        PixelSpacing_row_mm, PixelSpacing_col_mm, "Rows" AS n_rows, "Columns" AS n_cols, sop_class_name
        FROM read_parquet('{PARQUET.as_posix()}')""").df()
    assert len(df) == 127798
    for f, c in [("bpe", "b"), ("study_desc", "s"), ("series_desc", "d")]:
        u = df[f].drop_duplicates()
        m = {v: tuple(groups(v)) for v in u}
        k = {v: content_type(v) for v in u}
        df[c + "_grp"], df[c + "_type"] = df[f].map(m), df[f].map(k)
        df.loc[df[f].isna(), c + "_type"] = "missing"
        df[c + "_grp"] = df[c + "_grp"].map(lambda x: x if isinstance(x, tuple) else ())
    ci = collections()
    df = df.merge(ci[["collection_id", "species", "tumor_locations"]], on="collection_id", how="left")
    return df


def collections() -> pd.DataFrame:
    import idc_index_data
    assert idc_index_data.__version__ == "25.1.1"
    p = Path(idc_index_data.__file__).parent / "collections_index.parquet"
    return pd.read_parquet(p)


def save(df: pd.DataFrame, path: Path) -> None:
    df.to_csv(path, index=False, lineterminator="\n", encoding="utf-8")
    print(f"wrote {path.relative_to(OUT)} ({len(df)} rows)")


def pct(a, b, d=2):
    return round(100 * a / b, d) if b else None


def join(g) -> str:
    return " + ".join(g) if len(g) else ""
