"""Downloads the series of a manifest from IDC with idc-index and checks every file against the source listing (size and MD5 ETag).
Run: .venvs/cohortchar-idc25/Scripts/python.exe -I -B 01_retrieve.py [manifest.csv]"""
import sys; from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from paths import *
import re, datetime, urllib.request, xml.etree.ElementTree as ET
import idc_index; from idc_index import IDCClient
man = read(Path(sys.argv[1]) if len(sys.argv) > 1 else SEL / "initial_selection_manifest.csv"); c = IDCClient(); assert c.get_idc_version() == "v25", c.get_idc_version()
todo = [r for r in man if not (RAW / r["SeriesInstanceUID"]).exists()]; t0 = datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"); RAW.mkdir(parents=True, exist_ok=True)
if todo: c.download_from_selection(downloadDir=str(RAW), seriesInstanceUID=[r["SeriesInstanceUID"] for r in todo], dirTemplate="%SeriesInstanceUID", quiet=True)
t1 = datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"); N = {"s": "http://s3.amazonaws.com/doc/2006-03-01/"}; files, series = [], []
for r in man:
    uuid, uid = r["crdc_series_uuid"], r["SeriesInstanceUID"]; assert re.fullmatch(r"[0-9a-f-]{36}", uuid) and r["series_aws_url"] == f"s3://idc-open-data/{uuid}/*"; remote, tok = {}, None
    while True:
        u = f"https://idc-open-data.s3.amazonaws.com/?list-type=2&prefix={uuid}/" + (f"&continuation-token={urllib.parse.quote(tok)}" if tok else "")
        x = ET.fromstring(urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "idc-cohort-check/1"}), timeout=60).read())
        for i in x.findall("s:Contents", N):
            if int(i.findtext("s:Size", namespaces=N)): remote[i.findtext("s:Key", namespaces=N).split("/")[-1]] = (int(i.findtext("s:Size", namespaces=N)), i.findtext("s:ETag", namespaces=N).strip('"'))
        if x.findtext("s:IsTruncated", namespaces=N) != "true": break
        tok = x.findtext("s:NextContinuationToken", namespaces=N)
    local = {p.name: p for p in (RAW / uid).rglob("*") if p.is_file()}; bad = []; md5n = 0
    for n, p in sorted(local.items()):
        b = p.read_bytes(); size, tag = remote.get(n, (None, "")); md = hashlib.md5(b).hexdigest(); full = re.fullmatch(r"[0-9a-f]{32}", tag) is not None; md5n += full
        if len(b) != size or (full and md != tag): bad.append(n)
        files.append(dict(SeriesInstanceUID=uid, file=p.relative_to(PROJECT).as_posix(), source_url=f"https://idc-open-data.s3.amazonaws.com/{uuid}/{n}", bytes=len(b), sha256=hashlib.sha256(b).hexdigest(), source_etag=tag, size_matches=len(b) == size, md5_matches=(md == tag) if full else "not available"))
    series.append(dict(volume_code=r.get("volume_code", ""), SeriesInstanceUID=uid, crdc_series_uuid=uuid, n_index=int(r["instance_count"]), n_source=len(remote), n_local=len(local), n_md5_checked=md5n, bytes=sum(p.stat().st_size for p in local.values()), status="pass" if not bad and set(local) == set(remote) and len(local) == int(r["instance_count"]) else "fail: " + ";".join(bad or ["file set or count"])))
tag = Path(sys.argv[1]).stem if len(sys.argv) > 1 else "initial"; write(STEP / f"retrieval/download_files_{tag}.csv", files); write(STEP / f"retrieval/download_series_{tag}.csv", series)
write(STEP / f"retrieval/download_record_{tag}.csv", [dict(started_utc=t0, finished_utc=t1, idc_version="v25", idc_index=idc_index.__version__, tool="idc-index download_from_selection (s5cmd), AWS bucket idc-open-data, anonymous", series_requested=len(man), series_downloaded_now=len(todo), files=len(files), bytes=sum(f["bytes"] for f in files), series_passed=sum(s["status"] == "pass" for s in series))])
print(read(STEP / f"retrieval/download_record_{tag}.csv")[0]); print([s for s in series if s["status"] != "pass"])
