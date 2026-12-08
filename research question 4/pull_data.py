"""Save RQ4 data"""
import json
from pathlib import Path

import duckdb
import pandas as pd
import requests

HERE = Path(__file__).resolve().parent
RAW = HERE / 'data' / 'raw'
SHARED = HERE.parent / 'data' / 'raw'
CHECKS = HERE / 'checks'
INDICATORS = {
    'gdp_pc_ppp': 'NY.GDP.PCAP.PP.CD',
    'life_exp': 'SP.DYN.LE00.IN',
    'health_exp_pc': 'SH.XPD.CHEX.PC.CD',
    'infant_mortality': 'SP.DYN.IMRT.IN',
}


def read_reply(path, endpoint, params):
    if not path.exists():
        response = requests.get('https://api.worldbank.org/v2/' + endpoint,
            params={'format': 'json', 'per_page': 20000, **params}, timeout=60)
        response.raise_for_status()
        reply = response.json()
        assert len(reply) == 2 and reply[1] is not None, 'API returned no data'
        assert int(reply[0]['pages']) == 1, 'API needs pagination'
        path.write_bytes(response.content)
    reply = json.loads(path.read_bytes())
    assert len(reply) == 2 and reply[1] is not None, f'Invalid reply: {path.name}'
    assert int(reply[0]['pages']) == 1 and len(reply[1]) == int(reply[0]['total'])
    return reply[1]


def main():
    RAW.mkdir(parents=True, exist_ok=True)
    CHECKS.mkdir(parents=True, exist_ok=True)
    metadata = read_reply(RAW / 'countries.json', 'country', {})
    countries = pd.DataFrame([{'iso3': c['id'], 'country': c['name']}
        for c in metadata if c['region']['id'] != 'NA'])
    rows = []
    for name, code in INDICATORS.items():
        filename = code.replace('.', '_') + '.json'
        path = RAW / filename if name == 'infant_mortality' else SHARED / filename
        # The first three snapshots already belong to the shared project.
        if name != 'infant_mortality' and not path.exists():
            raise FileNotFoundError(f'Restore the shared snapshot: {path}')
        records = read_reply(path, f'country/all/indicator/{code}', {'date': '2000:2023'})
        assert all(r['indicator']['id'] == code and 2000 <= int(r['date']) <= 2023
                   for r in records), 'Unexpected indicator or year'
        rows.extend({'iso3': r['countryiso3code'], 'year': int(r['date']),
                     'indicator': name, 'value': r['value']} for r in records)
    values = pd.DataFrame(rows)
    assert not values[values.iso3.ne('')].duplicated(['iso3', 'year', 'indicator']).any()
    con = duckdb.connect()
    con.register('countries', countries)
    con.register('indicator_values', values)
    panel = con.sql('''SELECT c.iso3, c.country, v.year,
        MAX(value) FILTER (WHERE indicator = 'gdp_pc_ppp') AS gdp_pc_ppp,
        MAX(value) FILTER (WHERE indicator = 'life_exp') AS life_exp,
        MAX(value) FILTER (WHERE indicator = 'health_exp_pc') AS health_exp_pc,
        MAX(value) FILTER (WHERE indicator = 'infant_mortality') AS infant_mortality
        FROM indicator_values v JOIN countries c ON v.iso3 = c.iso3
        GROUP BY c.iso3, c.country, v.year ORDER BY c.iso3, v.year''').df()
    assert len(panel) == len(countries) * 24 and not panel.duplicated(['iso3', 'year']).any()
    assert panel.life_exp.dropna().between(0, 120).all()
    assert panel.infant_mortality.dropna().between(0, 1000).all()
    assert not (panel[['gdp_pc_ppp', 'health_exp_pc']] < 0).any().any()
    panel.to_csv(RAW / 'country_year.csv', index=False)
    con.register('panel', panel)
    coverage = con.sql('''SELECT year, COUNT(*) AS economies,
        COUNT(gdp_pc_ppp) AS gdp_available, COUNT(life_exp) AS life_available,
        COUNT(health_exp_pc) AS health_available, COUNT(infant_mortality) AS infant_available
        FROM panel GROUP BY year ORDER BY year''').df()
    coverage.to_csv(CHECKS / 'coverage.csv', index=False)
    review = con.sql('''SELECT iso3, country, year, life_exp, previous_life,
        life_exp - previous_life AS annual_change FROM (
        SELECT *, LAG(life_exp) OVER (PARTITION BY iso3 ORDER BY year) AS previous_life
        FROM panel) WHERE ABS(life_exp - previous_life) > 5 ORDER BY iso3, year''').df()
    review.to_csv(CHECKS / 'life_expectancy_review.csv', index=False)
    con.close()
    print(f'Saved {len(panel)} rows for {len(countries)} economies, 2000–2023.')
    print(f'{len(review)} large lifespan changes flagged; original values kept.')
    print(coverage.to_string(index=False))


if __name__ == '__main__':
    main()
