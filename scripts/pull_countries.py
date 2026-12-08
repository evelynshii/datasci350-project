from pathlib import Path

import requests

RAW_DIR = Path(__file__).resolve().parent.parent / "data" / "raw"
RAW_DIR.mkdir(parents=True, exist_ok=True)

r = requests.get("https://api.worldbank.org/v2/country",
                 params={"format": "json", "per_page": 400}, timeout=60)
r.raise_for_status()
(RAW_DIR / "countries.json").write_bytes(r.content)
