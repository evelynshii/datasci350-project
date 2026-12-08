import requests
from pathlib import Path

url = "https://api.worldbank.org/v2/country"

response = requests.get(
    url,
    params={"format": "json", "per_page": 400},
    timeout=30
)

response.raise_for_status()

output_path = Path("data/raw/country_metadata.json")
output_path.write_bytes(response.content)

print("Country metadata saved to:", output_path)