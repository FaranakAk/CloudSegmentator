"""Rebuild the reference tables from their public sources (network needed; run once).

1. DICOM PS3.16 'current' Annex L, tables L-1 to L-3: body part term, SNOMED CT code, meaning.
2. IDC curation SQL at a fixed commit: raw BodyPartExamined strings and the value IDC maps them to.
Writes to a folder given on the command line, so the saved copies in reference/ are not overwritten silently.
"""
import html, re, sys, urllib.request
from pathlib import Path
import pandas as pd

URL_L = "https://dicom.nema.org/medical/dicom/current/output/chtml/part16/chapter_L.html"
SHA = "791aa679a15b1dbc0d9a9e4be0878f21aef3b9c3"
URL_S = f"https://raw.githubusercontent.com/ImagingDataCommons/etl_flow/{SHA}/bq/generate_tables_and_views/derived_tables/BQ_Table_Building/derived_data_views/sql/dicom_metadata_curated.sql"
out = Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True)
get = lambda u: urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"}), timeout=120).read().decode("utf-8")
txt = lambda s: re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", s))).strip()

h = get(URL_L).replace("\xa0", " ").replace("&nbsp;", " ")
rows = []
for m in re.finditer(r"(Table L-[123])\.[^<]*<.*?<table(.*?)</table>", h, flags=re.S):
    t, body = m.group(1), m.group(2)
    for r in re.findall(r"<tr.*?</tr>", body, flags=re.S):
        c = [txt(x) for x in re.findall(r"<td.*?</td>", r, flags=re.S)]
        if len(c) >= 4 and re.fullmatch(r"[A-Z]?\d*", c[1]): rows.append([t, c[1], c[2], c[3]])
        elif len(c) == 3 and re.fullmatch(r"\d+", c[0]): rows.append([t, *c])
pd.DataFrame(rows, columns=["table", "snomed_ct", "code_meaning", "body_part_examined"]).to_csv(out / "dicom_ps3_16_annex_L_body_part_terms.csv", index=False, lineterminator="\n")
s = get(URL_S); (out / f"idc_dicom_metadata_curated_{SHA[:8]}.sql").write_text(s, encoding="utf-8", newline="")
m = [(a, v) for lst, v in re.findall(r"IN\s*\((.*?)\)\s*THEN\s*'([^']+)'", re.sub(r"\(THORAX\)", "<<THORAX>>", s), flags=re.S) for a in re.findall(r"'([^']*)'", lst)]
pd.DataFrame([(a.replace("<<THORAX>>", "(THORAX)"), v) for a, v in m], columns=["raw_value", "curated_value"]).to_csv(out / "idc_bodypart_curation_map.csv", index=False, lineterminator="\n")
print("wrote", out, len(rows), "terms,", len(m), "curation entries")
