"""Record pinned vs. current upstream versions of the four models' primary sources.

Read-only metadata queries (GitHub REST API, PyPI JSON API, Hugging Face API).
No model weights or images are downloaded.

Usage:
    python -I capture_source_versions.py <output_json_path>

Writes a JSON document with, for each source: the commit/version pinned in this
project's environments, the upstream HEAD/latest version at query time, and the
UTC query timestamp. Set GITHUB_TOKEN to avoid unauthenticated rate limits.
"""
import json
import os
import sys
import urllib.error
import urllib.request
from datetime import datetime, timezone

PINNED = {
    "totalsegmentator": {
        "github": "wasserth/TotalSegmentator",
        "pinned_commit": "c59be95b839252dd993e1e32ff3369168d9f4eab",
        "pypi": "totalsegmentator",
        "pinned_pypi_version": "2.18.0",
    },
    "mrsegmentator": {
        "github": "hhaentze/MRSegmentator",
        "pinned_commit": "96585773261ce149e743aff5ccf65ee29522e335",
        "pypi": "mrsegmentator",
        "pinned_pypi_version": "2.0.0",
        "pinned_weights": "v1.2.0 (weights.zip, from packaged registry 'base')",
    },
    "vibesegmentator": {
        "github": "robert-graf/VIBESegmentator",
        "pinned_commit": "d72826eddb5cc4ce3cd84195aeb5fd708941a3ce",
    },
    "tptbox": {
        "github": "Hendrik-code/TPTBox",
        "pinned_commit": "72c00d7e0b35afac619839acae8878dc9ea9457e",
        "pypi": "TPTBox",
        "pinned_pypi_version": "1.1.0",
    },
    "impactseg": {
        "github": "HEMONCedric/IMPACTSeg",
        "pypi": "impact-seg-konfai",
        "pinned_pypi_version": "1.9.0",
        "huggingface": "HCedric/IMPACTSeg",
        "pinned_hf_commit": "21c630b7987c70fac1bd5dd4613f5b3bab56a3d8",
    },
    "konfai": {
        "pypi": "konfai",
        "pinned_pypi_version": "1.9.0",
    },
}


def get_json(url):
    headers = {"User-Agent": "research-metadata-script", "Accept": "application/json"}
    token = os.environ.get("GITHUB_TOKEN")
    if token and "api.github.com" in url:
        headers["Authorization"] = f"Bearer {token}"
    req = urllib.request.Request(url, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return {"ok": True, "data": json.load(r)}
    except urllib.error.HTTPError as e:
        return {"ok": False, "error": f"HTTP {e.code}"}
    except Exception as e:  # noqa: BLE001 - record any failure verbatim
        return {"ok": False, "error": repr(e)}


def github_info(repo, pinned):
    out = {}
    head = get_json(f"https://api.github.com/repos/{repo}/commits?per_page=1")
    if head["ok"] and head["data"]:
        c = head["data"][0]
        out["head_commit"] = c["sha"]
        out["head_commit_date"] = c["commit"]["committer"]["date"]
    else:
        out["head_error"] = head.get("error")
    if pinned:
        p = get_json(f"https://api.github.com/repos/{repo}/commits/{pinned}")
        if p["ok"]:
            out["pinned_commit_date"] = p["data"]["commit"]["committer"]["date"]
            out["pinned_commit_message_first_line"] = p["data"]["commit"]["message"].splitlines()[0]
        else:
            out["pinned_lookup_error"] = p.get("error")
        cmp = get_json(f"https://api.github.com/repos/{repo}/compare/{pinned}...HEAD")
        if cmp["ok"]:
            out["commits_pinned_to_head"] = cmp["data"].get("ahead_by")
    rel = get_json(f"https://api.github.com/repos/{repo}/releases?per_page=100")
    if rel["ok"]:
        out["releases"] = [
            {"tag": r["tag_name"], "published_at": r["published_at"],
             "assets": [a["name"] for a in r.get("assets", [])]}
            for r in rel["data"]
        ]
    else:
        out["releases_error"] = rel.get("error")
    return out


def pypi_info(pkg):
    r = get_json(f"https://pypi.org/pypi/{pkg}/json")
    if not r["ok"]:
        return {"pypi_error": r.get("error")}
    d = r["data"]
    return {
        "pypi_latest_version": d["info"]["version"],
        "pypi_project_urls": d["info"].get("project_urls"),
        "pypi_license": d["info"].get("license"),
        "pypi_release_dates": {
            v: (files[0]["upload_time_iso_8601"] if files else None)
            for v, files in d["releases"].items()
        },
    }


def hf_info(repo):
    r = get_json(f"https://huggingface.co/api/models/{repo}")
    if not r["ok"]:
        return {"hf_error": r.get("error")}
    d = r["data"]
    return {
        "hf_head_sha": d.get("sha"),
        "hf_last_modified": d.get("lastModified"),
        "hf_license": (d.get("cardData") or {}).get("license"),
        "hf_files": sorted(s["rfilename"] for s in d.get("siblings", [])),
    }


def main():
    out_path = sys.argv[1]
    result = {"queried_at_utc": datetime.now(timezone.utc).isoformat(), "sources": {}}
    for name, cfg in PINNED.items():
        rec = dict(cfg)
        if "github" in cfg:
            rec.update(github_info(cfg["github"], cfg.get("pinned_commit")))
        if "pypi" in cfg:
            rec.update(pypi_info(cfg["pypi"]))
        if "huggingface" in cfg:
            rec.update(hf_info(cfg["huggingface"]))
        result["sources"][name] = rec
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(result, f, indent=2, sort_keys=False)
    print(f"wrote {out_path}")


if __name__ == "__main__":
    main()
