"""Targeted DICOMweb (QIDO-RS) metadata sample. No pixel data. One request per series, hard cap MAX_REQ.
Mode A: all instances of failing series (structure of the failure). Mode B: one instance (ImageType, ScanOptions)."""
import sys, json, time, hashlib, urllib.request; from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from _common import *
MAX_REQ, MAX_INST, UA = 300, 400, {"Accept": "application/dicom+json"}
BASE = "https://proxy.imaging.datacommons.cancer.gov/current/viewer-only-no-downloads-see-tinyurl-dot-com-slash-3j3d9jyp/dicomWeb"
TAGS = "ImageType,ScanOptions,ScanningSequence,SequenceVariant,SequenceName,EchoTime,RepetitionTime,InversionTime,DiffusionBValue,ImagePositionPatient,ImageOrientationPatient,PixelSpacing,SliceThickness,SpacingBetweenSlices,AcquisitionNumber,InstanceNumber,TemporalPositionIdentifier,AcquisitionTime,ContentTime,TriggerTime,EchoNumbers,StackID,ContrastBolusAgent,ProtocolName,DerivationDescription,BitsStored".split(",")
if (STEP / 'dicomweb/request_log.csv').exists(): raise SystemExit('sample is frozen (dicomweb/request_log.csv exists)')
o = pd.read_parquet(OUT); o["h"] = [hashlib.sha256(("s3" + u).encode()).hexdigest() for u in o.SeriesInstanceUID]
p = o[o.domain_tier.eq("primary")].sort_values("h"); usable = ~p.image_object_class.isin(["localizer", "calibration", "timing", "secondary_capture_or_raw"])
def take(m, n, per=1): return p[m].groupby("patient_key", sort=False).head(per).sort_values("h").head(n)
V = p.volume_organization; rep = V.eq("repeated_positions_multi_volume_suspected"); ok = V.eq("regular_single_volume") & usable
plan = [("A", "repeated_with_indicator", take(usable & rep & p.multi_volume_indicator.notna(), 25)), ("A", "repeated_without_indicator", take(usable & rep & p.multi_volume_indicator.isna(), 35)),
        ("A", "irregular_spacing", take(usable & V.eq("irregular_spacing"), 30)), ("A", "orientation_differs_only", take(usable & V.eq("regular_positions_orientation_differs"), 20)),
        ("A", "several_orientations", take(usable & V.eq("several_orientations_or_stacks"), 20)), ("A", "mixed_grid", take(usable & V.eq("mixed_grid"), 10)),
        ("B", "pass_name_rules", take(ok & p.weighting_source.eq("name") & ~p.is_dixon_or_dual_echo, 50)), ("B", "pass_parameter_or_unknown", take(ok & p.weighting_source.isin(["parameters", "none"]), 35)),
        ("B", "pass_dixon", take(ok & p.is_dixon_or_dual_echo, 25)), ("B", "pass_reformat_projection_subtraction", take(ok & p.image_object_class.isin(["reformat", "projection", "subtraction"]), 15)),
        ("B", "no_geometry_record", take(V.eq("not_assessed") & usable, 12))]
seen, log, res = set(), [], []
for mode, stratum, rows in plan:
    for r in rows.itertuples():
        if r.SeriesInstanceUID in seen: continue
        seen.add(r.SeriesInstanceUID); assert len(log) < MAX_REQ
        u = f"{BASE}/studies/{r.StudyInstanceUID}/series/{r.SeriesInstanceUID}/instances?limit={MAX_INST if mode == 'A' else 1}&" + "&".join("includefield=" + t for t in TAGS)
        t0 = time.time(); st = err = None; b = b""
        try:
            with urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=90) as f: st, b = f.status, f.read()
        except Exception as e: err = repr(e)[:200]
        js = json.loads(b) if b else []
        log.append(dict(mode=mode, stratum=stratum, SeriesInstanceUID=r.SeriesInstanceUID, http_status=st, error=err, n_instances_returned=len(js), index_instance_count=r.instance_count, bytes=len(b), seconds=round(time.time() - t0, 2)))
        for i in js:
            g = {k: v.get("Value") for k, v in i.items() if k not in ("00081190", "00080005", "00080056") and v.get("Value") is not None}
            res.append(dict(stratum=stratum, SeriesInstanceUID=r.SeriesInstanceUID, meta=json.dumps(g)))
        if len(log) >= 5 and all(x["error"] for x in log[-5:]): raise SystemExit("five consecutive errors: stopped")
L = pd.DataFrame(log); L.to_csv(STEP / "dicomweb/request_log.csv", index=False)
pd.DataFrame(res).to_parquet(STEP / "dicomweb/instance_metadata.parquet", index=False, compression="zstd")
print(L.groupby("stratum").agg(n=("bytes", "size"), err=("error", "count"), inst=("n_instances_returned", "sum"), MB=("bytes", lambda x: x.sum() / 1e6)), len(L), L.seconds.sum())
