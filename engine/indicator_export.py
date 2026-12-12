"""Split indicators JSON: summary without sparkline points + per-group lazy-load files."""
import copy
import json
import os


def _pop_sparklines_from_box(box):
    """Remove sparkline arrays from windows; return {window: points}."""
    out = {}
    for wk, w in (box.get("windows") or {}).items():
        if isinstance(w, dict) and w.get("sparkline"):
            out[wk] = w.pop("sparkline")
    top = box.pop("sparkline", None)
    if top and "5y" not in out:
        out.setdefault("5y", top)
    return out


def export_indicator_payload(data, data_dir):
    """
    Write indicators.json (summary) and indicators/sparklines/{group_id}.json.
    Mutates data in place (strips sparklines).
    """
    spark_dir = os.path.join(data_dir, "indicators", "sparklines")
    os.makedirs(spark_dir, exist_ok=True)
    by_group = {}
    home_ids = set(data.get("home_strip_ids") or [])
    home_sparklines = {}
    total_spark_bytes = 0
    for box in data.get("indicators", []):
        for k in [k for k in box if k.startswith("_")]:
            del box[k]
        gid = box.get("group_id", "other")
        pts = _pop_sparklines_from_box(box)
        if pts:
            by_group.setdefault(gid, {})[box["id"]] = pts
            if box["id"] in home_ids:
                home_sparklines[box["id"]] = pts
        box["sparklines_url"] = f"/data/indicators/sparklines/{gid}.json"
    if home_sparklines:
        data["home_sparklines"] = home_sparklines

    for gid, content in by_group.items():
        path = os.path.join(spark_dir, f"{gid}.json")
        raw = json.dumps(content, separators=(",", ":"))
        total_spark_bytes += len(raw.encode())
        with open(path, "w") as f:
            f.write(raw)

    summary_path = os.path.join(data_dir, "indicators.json")
    summary_raw = json.dumps(data, indent=1)
    summary_bytes = len(summary_raw.encode())
    with open(summary_path, "w") as f:
        f.write(summary_raw)
    return dict(
        summary_bytes=summary_bytes,
        sparkline_bytes=total_spark_bytes,
        sparkline_files=len(by_group),
    )