"""Extract inference-relevant settings from locally stored nnU-Net plans.json / dataset.json.

Reads only small JSON files that accompany checkpoints already present in this
project's models/ folder (no download, no weight loading). Records the SHA-256 of
each JSON read, labelled as current identity.

Usage:
    python -I extract_nnunet_plans.py <models_root> <output_json>
"""
import hashlib
import json
import os
import sys
from datetime import datetime, timezone


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def summarize(plans_path):
    d = os.path.dirname(plans_path)
    with open(plans_path, encoding="utf-8") as f:
        plans = json.load(f)
    ds_path = os.path.join(d, "dataset.json")
    ds = {}
    if os.path.exists(ds_path):
        with open(ds_path, encoding="utf-8") as f:
            ds = json.load(f)
    configs = {}
    for name, c in plans.get("configurations", {}).items():
        configs[name] = {k: c.get(k) for k in (
            "inherits_from", "spacing", "patch_size", "median_image_size_in_voxels",
            "normalization_schemes", "use_mask_for_norm", "resampling_fn_data",
            "resampling_fn_data_kwargs", "batch_size", "data_identifier") if k in c}
    labels = ds.get("labels", {})
    return {
        "plans_json": plans_path.replace("\\", "/"),
        "plans_json_sha256_current_identity": sha256(plans_path),
        "dataset_json_sha256_current_identity": sha256(ds_path) if ds else None,
        "dataset_name": plans.get("dataset_name"),
        "plans_name": plans.get("plans_name"),
        "original_median_spacing_after_transp": plans.get("original_median_spacing_after_transp"),
        "transpose_forward": plans.get("transpose_forward"),
        "foreground_intensity_properties_per_channel": plans.get("foreground_intensity_properties_per_channel"),
        "configurations": configs,
        "channel_names": ds.get("channel_names") or ds.get("modality"),
        "numTraining": ds.get("numTraining"),
        "file_ending": ds.get("file_ending"),
        "n_labels_including_background": len(labels),
        "labels": labels,
        "other_dataset_json_keys": sorted(k for k in ds if k not in (
            "labels", "channel_names", "modality", "numTraining", "file_ending")),
    }


def main():
    root, out = sys.argv[1], sys.argv[2]
    found = []
    for dirpath, _, files in os.walk(root):
        if "plans.json" in files:
            found.append(summarize(os.path.join(dirpath, "plans.json")))
    res = {"generated_at_utc": datetime.now(timezone.utc).isoformat(), "models_root": root,
           "n_plans": len(found), "plans": sorted(found, key=lambda x: x["plans_json"])}
    with open(out, "w", encoding="utf-8") as f:
        json.dump(res, f, indent=2)
    print(f"{len(found)} plans summarized; wrote {out}")


if __name__ == "__main__":
    main()
