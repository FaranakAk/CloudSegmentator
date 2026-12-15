"""Compare a Hugging Face model subfolder between two revisions (file blob / LFS oids).

Read-only metadata via the Hugging Face API; no weights are downloaded.

Usage:
    python -I compare_hf_revisions.py <repo> <subfolder> <rev_a> <rev_b> <output_json>
Example:
    python -I compare_hf_revisions.py HCedric/IMPACTSeg fine-3d \
        21c630b7987c70fac1bd5dd4613f5b3bab56a3d8 main out.json
"""
import json
import sys
import urllib.request
from datetime import datetime, timezone


def get_json(url):
    req = urllib.request.Request(url, headers={"User-Agent": "research-metadata-script"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)


def tree(repo, rev, sub):
    items = get_json(f"https://huggingface.co/api/models/{repo}/tree/{rev}/{sub}")
    return {i["path"]: {"oid": i.get("oid"), "lfs_sha256": (i.get("lfs") or {}).get("oid"),
                        "size": i.get("size")} for i in items}


def main():
    repo, sub, rev_a, rev_b, out = sys.argv[1:6]
    a, b = tree(repo, rev_a, sub), tree(repo, rev_b, sub)
    head = get_json(f"https://huggingface.co/api/models/{repo}")
    commits = get_json(f"https://huggingface.co/api/models/{repo}/commits/main")
    diffs = [{"path": p, rev_a: a.get(p), rev_b: b.get(p)}
             for p in sorted(set(a) | set(b)) if a.get(p) != b.get(p)]
    res = {
        "queried_at_utc": datetime.now(timezone.utc).isoformat(),
        "repo": repo, "subfolder": sub, "rev_a": rev_a, "rev_b": rev_b,
        "head_sha": head.get("sha"),
        "n_files": {rev_a: len(a), rev_b: len(b)},
        "differences": diffs,
        "commit_history": [{"id": c["id"], "date": c["date"], "title": c["title"]} for c in commits],
    }
    with open(out, "w", encoding="utf-8") as f:
        json.dump(res, f, indent=2)
    print(f"{len(diffs)} differing paths; wrote {out}")


if __name__ == "__main__":
    main()
