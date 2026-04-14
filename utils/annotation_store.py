"""
annotation_store.py — persist and query user annotations.
Stores in: data/annotations.json  +  data/annotations.csv
"""
import os
import json
import csv
import pandas as pd
from pathlib import Path

DATA_DIR = Path(__file__).parent.parent / "data"
JSON_PATH = DATA_DIR / "annotations.json"
CSV_PATH  = DATA_DIR / "annotations.csv"

CSV_COLUMNS = ["file_name", "label", "value", "x", "y", "width", "height"]


def _ensure_data_dir():
    DATA_DIR.mkdir(exist_ok=True)


def load_all_annotations() -> list[dict]:
    """Return all stored annotations as a list of file-annotation dicts."""
    _ensure_data_dir()
    if not JSON_PATH.exists():
        return []
    with open(JSON_PATH, "r", encoding="utf-8") as f:
        return json.load(f)


def save_annotations(file_name: str, annotations: list[dict]):
    """
    Save/update annotations for a specific file.
    annotations = [{"label": str, "value": str, "bbox": [x,y,w,h]}, ...]
    """
    _ensure_data_dir()
    all_data = load_all_annotations()

    # Remove existing entry for this file, then append updated one
    all_data = [d for d in all_data if d.get("file_name") != file_name]
    all_data.append({"file_name": file_name, "annotations": annotations})

    # Write JSON
    with open(JSON_PATH, "w", encoding="utf-8") as f:
        json.dump(all_data, f, indent=2, ensure_ascii=False)

    # Rebuild full CSV from all annotations
    rows = []
    for file_entry in all_data:
        fname = file_entry["file_name"]
        for ann in file_entry.get("annotations", []):
            bbox = ann.get("bbox", [0, 0, 0, 0])
            rows.append({
                "file_name": fname,
                "label":     ann.get("label", ""),
                "value":     ann.get("value", ""),
                "x":         bbox[0] if len(bbox) > 0 else 0,
                "y":         bbox[1] if len(bbox) > 1 else 0,
                "width":     bbox[2] if len(bbox) > 2 else 0,
                "height":    bbox[3] if len(bbox) > 3 else 0,
            })

    with open(CSV_PATH, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=CSV_COLUMNS)
        writer.writeheader()
        writer.writerows(rows)


def get_annotations_for_file(file_name: str) -> list[dict]:
    """Return annotations list for a specific file, or empty list."""
    all_data = load_all_annotations()
    for entry in all_data:
        if entry.get("file_name") == file_name:
            return entry.get("annotations", [])
    return []


def load_as_dataframe() -> pd.DataFrame:
    """Return all annotations as a flat DataFrame."""
    _ensure_data_dir()
    if not CSV_PATH.exists():
        return pd.DataFrame(columns=CSV_COLUMNS)
    return pd.read_csv(CSV_PATH)


def delete_annotations(file_name: str):
    """Remove all annotations for a file."""
    all_data = load_all_annotations()
    all_data = [d for d in all_data if d.get("file_name") != file_name]
    with open(JSON_PATH, "w", encoding="utf-8") as f:
        json.dump(all_data, f, indent=2, ensure_ascii=False)