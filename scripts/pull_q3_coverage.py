import pandas as pd
from pathlib import Path

RAW = Path(__file__).resolve().parents[1] / "data" / "raw"

health = pd.read_csv(RAW / "health_wdi_2000_2023.csv")

health_2019 = health.loc[health["year"] == 2019,["iso3", "country", "year", "health_exp_pc", "life_exp"]].copy()

import requests

# Get the World Bank's list of countries, economies, and groups
response = requests.get("https://api.worldbank.org/v2/country", params={"format": "json", "per_page": 400}, timeout=60)

response.raise_for_status()
entries = response.json()[1]

# Keep codes for individual countries and economies
country_codes = {entry["id"] for entry in entries if entry["region"]["id"] != "NA"}

countries_2019 = health_2019[health_2019["iso3"].isin(country_codes)].copy()

print("2019 rows before filtering:", len(health_2019))
print("2019 rows after filtering:", len(countries_2019))

url = "https://api.worldbank.org/v2/country/all/indicator/SH_UHC_SCI"
response = requests.get(url, params={"date": 2019, "format": "json", "per_page": 400}, timeout=60)
response.raise_for_status()
payload = response.json()

if len(payload) != 2 or not payload[1]:
    raise ValueError(f"No 2019 coverage records returned: {payload[0]}")

(RAW / "SH_UHC_SCI_2019.json").write_bytes(response.content)

coverage_2019 = pd.DataFrame([
    {
        "iso3": row["countryiso3code"],
        "year": int(row["date"]),
        "uhc_score": row["value"]
    }
    for row in payload[1]
    if row["countryiso3code"] in set(countries_2019["iso3"])
])

print("Countries and economies with a 2019 score:", coverage_2019["uhc_score"].count())

# Save the coverage data you just downloaded
coverage_2019.to_csv(RAW / "uhc_coverage_2019.csv", index=False)

# Match each coverage score to the same country and year
merged_2019 = countries_2019.merge(coverage_2019, on=["iso3", "year"], how="left", validate="one_to_one")
merged_2019.to_csv(RAW / "q3_coverage_2019.csv", index=False)