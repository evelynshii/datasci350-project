"""Collect Member 4 data once. Report rendering reads the saved CSV, not this script."""
from datetime import datetime, timezone
from pathlib import Path
import hashlib
import json
import duckdb
import pandas as pd
import requests

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / 'data' / 'raw'
OWN = RAW / 'member4'
CHECKS = ROOT / 'member4' / 'data_checks'
INDICATORS = {
    'gdp_pc_ppp': ('NY.GDP.PCAP.PP.CD', RAW / 'NY_GDP_PCAP_PP_CD.json'),
    'life_exp': ('SP.DYN.LE00.IN', RAW / 'SP_DYN_LE00_IN.json'),
    'health_exp_pc': ('SH.XPD.CHEX.PC.CD', RAW / 'SH_XPD_CHEX_PC_CD.json'),
    'infant_mortality': ('SP.DYN.IMRT.IN', OWN / 'SP_DYN_IMRT_IN.json'),
}


def save_snapshot(path, content):
    if path.exists() and path.read_bytes() != content:
        raise RuntimeError(f'{path} changed; review it before replacing any snapshot.')
    if not path.exists():
        path.write_bytes(content)


def main():
    OWN.mkdir(parents=True, exist_ok=True)
    CHECKS.mkdir(parents=True, exist_ok=True)
    manifest_path = OWN / 'manifest.json'
    manifest = json.loads(manifest_path.read_text()) if manifest_path.exists() else {}

    def fetch(path, endpoint, params):
        key = path.relative_to(ROOT).as_posix()
        if key in manifest and not path.exists():
            raise RuntimeError(f'Missing saved snapshot: {key}. Restore it from Git instead of replacing it with new API data.')
        if path.exists():
            content = path.read_bytes()
            if key not in manifest or hashlib.sha256(content).hexdigest() != manifest[key]['sha256']:
                raise RuntimeError(f'Missing provenance or changed checksum: {key}')
            payload = json.loads(content)
            print('Reused:', key)
        else:
            response = requests.get('https://api.worldbank.org/v2/' + endpoint,
                params={'format': 'json', 'per_page': 20000, **params}, timeout=60)
            response.raise_for_status()
            payload = response.json()
            if not isinstance(payload, list) or len(payload) != 2 or payload[1] is None:
                raise RuntimeError(f'API returned no data for {key}.')
            if int(payload[0]['pages']) != 1 or len(payload[1]) != int(payload[0]['total']):
                raise RuntimeError('Incomplete reply: handle pagination before saving.')
            path.write_bytes(response.content)
            manifest[key] = {'url': response.url, 'retrieved_utc': datetime.now(timezone.utc).isoformat(),
                'sha256': hashlib.sha256(response.content).hexdigest(), 'records': len(payload[1])}
            manifest_path.write_text(json.dumps(manifest, indent=2) + '\n')
            print('Downloaded:', key)
        if int(payload[0]['pages']) != 1 or len(payload[1]) != int(payload[0]['total']):
            raise RuntimeError(f'Incomplete saved reply: {key}')
        return payload[1]

    metadata = fetch(OWN / 'countries.json', 'country', {})
    countries = pd.DataFrame([{'iso3': c['id'], 'country': c['name']}
        for c in metadata if c['region']['id'] != 'NA'])
    records = []
    for name, (code, path) in INDICATORS.items():
        rows = fetch(path, f'country/all/indicator/{code}', {'date': '2000:2023'})
        if any(r['indicator']['id'] != code or not 2000 <= int(r['date']) <= 2023 for r in rows):
            raise RuntimeError(f'Wrong indicator or years in {path.name}.')
        records.extend({'iso3': r['countryiso3code'], 'year': int(r['date']),
                        'indicator': name, 'value': r['value']} for r in rows)
    values = pd.DataFrame(records)
    if values[values.iso3.ne('')].duplicated(['iso3', 'year', 'indicator']).any():
        raise RuntimeError('Duplicate country-year-indicator records.')
    con = duckdb.connect()
    con.register('countries', countries)
    con.register('values_table', values)
    data = con.sql('''SELECT c.iso3, c.country, v.year,
        MAX(value) FILTER (WHERE indicator = 'gdp_pc_ppp') AS gdp_pc_ppp,
        MAX(value) FILTER (WHERE indicator = 'life_exp') AS life_exp,
        MAX(value) FILTER (WHERE indicator = 'health_exp_pc') AS health_exp_pc,
        MAX(value) FILTER (WHERE indicator = 'infant_mortality') AS infant_mortality
        FROM values_table v JOIN countries c ON v.iso3 = c.iso3
        GROUP BY c.iso3, c.country, v.year ORDER BY c.iso3, v.year''').df()
    if len(data) != len(countries) * 24 or data.duplicated(['iso3', 'year']).any():
        raise RuntimeError('Unexpected country-year structure.')
    if not data.life_exp.dropna().between(0, 120).all() or not data.infant_mortality.dropna().between(0, 1000).all():
        raise RuntimeError('A health value is outside its possible range.')
    if (data[['gdp_pc_ppp', 'health_exp_pc']] < 0).any().any():
        raise RuntimeError('Negative GDP or spending value.')
    save_snapshot(OWN / 'country_year.csv', data.to_csv(index=False).encode())
    con.register('panel', data)
    coverage = con.sql('''SELECT year, COUNT(*) AS economies,
        COUNT(gdp_pc_ppp) AS gdp_available, COUNT(life_exp) AS life_available,
        COUNT(health_exp_pc) AS health_available, COUNT(infant_mortality) AS infant_available
        FROM panel GROUP BY year ORDER BY year''').df()
    save_snapshot(CHECKS / 'coverage.csv', coverage.to_csv(index=False).encode())
    review = con.sql('''SELECT iso3, country, year, life_exp, previous_life,
        life_exp - previous_life AS annual_change FROM (
        SELECT *, LAG(life_exp) OVER (PARTITION BY iso3 ORDER BY year) AS previous_life
        FROM panel) WHERE ABS(life_exp - previous_life) > 5 ORDER BY iso3, year''').df()
    save_snapshot(CHECKS / 'life_expectancy_review.csv', review.to_csv(index=False).encode())
    print(f'{len(data)} country-year rows; {len(countries)} economies; 2000–2023.')
    print(f'{len(review)} large lifespan changes flagged for review; no values altered.')
    print(coverage[coverage.year.isin([2000, 2019, 2023])].to_string(index=False))


if __name__ == '__main__':
    main()
