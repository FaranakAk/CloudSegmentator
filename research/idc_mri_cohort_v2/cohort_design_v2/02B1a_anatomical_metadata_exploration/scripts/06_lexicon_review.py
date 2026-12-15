"""Check of the mention lexicon on fresh random samples of DISTINCT descriptions (seed 4242, drawn after the last lexicon edit).

Each sampled text was read once by the analyst (Claude; single reviewer, not blinded, original text and collection shown).
This is internal, non-blinded lexical quality control, not independent validation.
The question was lexical only: does the text contain an anatomical word, and did the lexicon name it correctly?
ERRORS lists every sampled text judged wrong. The lexicon was not changed afterwards.
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from _common import *

ERRORS = {"Sag_STIR_C1_T6": "missed: spine levels C1-T6 written without the word spine"}
NOTES = {"HUP5 PROTOCOLS^NECK": "word read correctly, but it is a scanner protocol folder used for breast exams (ispy1)"}
def cp_upper(k, n):  # exact one-sided 97.5 % upper bound (Clopper-Pearson), by bisection
    from math import comb
    lo, hi = k / n, 1.0
    for _ in range(80):
        m = (lo + hi) / 2
        lo, hi = (m, hi) if sum(comb(n, i) * m**i * (1 - m)**(n - i) for i in range(k + 1)) > 0.025 else (lo, m)
    return round(100 * hi, 1)
rows, summ = [], []
for f, name in [("StudyDescription", "study"), ("SeriesDescription", "series")]:
    o = pd.read_csv(OUT / f"{name}_description_vocabulary.csv", keep_default_na=False)
    for lab, x in [("lexicon found a term", o[o.content_type == "anatomical term"]), ("lexicon found no term", o[o.content_type.str.contains("only|no rec")])]:
        full = len(x); x = x.sort_values(f)
        if not (f == "StudyDescription" and lab.endswith("no term")): x = x.sample(150, random_state=4242)
        else: continue  # all of these were read while the lexicon was built; see report
        e = x[f].map(lambda v: ERRORS.get(v, ""))
        rows.append(pd.DataFrame({"field": f, "stratum": lab, "description": x[f], "n_series": x.n_series, "lexicon_terms": x.anatomical_terms, "reviewer_judgement": e.map(lambda v: "wrong" if v else "correct"), "note": [a or NOTES.get(v, "") for a, v in zip(e, x[f])]}))
        k = int((e != "").sum()); summ.append({"field": f, "stratum": lab, "n_distinct_in_stratum": full, "n_reviewed": len(x), "n_wrong": k, "pct_wrong": pct(k, len(x)), "upper_95pct_bound": cp_upper(k, len(x))})
save(pd.concat(rows), SUP / "lexicon_review_sample.csv"); save(pd.DataFrame(summ), SUP / "lexicon_review_summary.csv")
print(pd.DataFrame(summ).to_string())
