"""Statistics Sweden (PxWeb API v2) — CPIF 12-month change."""
import json
import re
import urllib.request

SCB_CPIF_TABLE = "TAB6590"
SCB_CPIF_ANNUAL_CHANGE_CODE = "000007ZM"  # CPIF, 12-month / annual change, 2020=100
SCB_CPIF_PAGE = (
    "https://www.statistikdatabasen.scb.se/pxweb/en/ssd/START__PR__PR0101__PR0101G/KPIF2020/"
)
SCB_DATA_API = f"https://api.scb.se/OV0104/v2beta/api/v2/tables/{SCB_CPIF_TABLE}/data?lang=en"


def _scb_period_to_ym(code: str) -> str:
    """2026M10 -> 2026-10."""
    m = re.match(r"^(\d{4})M(\d{1,2})$", code.strip())
    if not m:
        raise ValueError(f"unexpected SCB period code: {code!r}")
    return f"{m.group(1)}-{int(m.group(2)):02d}"


def _parse_px_monthly_values(px_text: str) -> list[tuple[str, float]]:
    values_m = re.search(r'VALUES\("month"\)=([^;]+);', px_text)
    data_m = re.search(r"^DATA=\s*(.+?)\s*;$", px_text, re.MULTILINE | re.DOTALL)
    if not values_m or not data_m:
        raise ValueError("could not parse SCB PX response")
    months = [x.strip().strip('"') for x in values_m.group(1).split(",")]
    raw_vals = data_m.group(1).split()
    if len(raw_vals) != len(months):
        raise ValueError(f"SCB DATA length {len(raw_vals)} != months {len(months)}")
    out: list[tuple[str, float]] = []
    for m, x in zip(months, raw_vals):
        x = x.strip().strip('"')
        if x in ("..", ".", ""):
            continue
        out.append((_scb_period_to_ym(m), float(x)))
    return out


def fetch_scb_cpif_yoy_history():
    """Return sorted (YYYY-MM, yoy_percent) from SCB KPIF/CPIF 12-month change."""
    payload = json.dumps(
        {
            "selection": [
                {"variableCode": "ContentsCode", "valueCodes": [SCB_CPIF_ANNUAL_CHANGE_CODE]},
                {"variableCode": "Tid", "valueCodes": ["*"]},
            ],
            "response": {"format": "px"},
        }
    ).encode("utf-8")
    req = urllib.request.Request(
        SCB_DATA_API,
        data=payload,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=120) as r:
        px = r.read().decode("utf-8", errors="replace")
    hist = _parse_px_monthly_values(px)
    return hist, SCB_CPIF_PAGE, SCB_DATA_API