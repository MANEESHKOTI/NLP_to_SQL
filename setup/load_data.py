"""
Fetches World Bank indicator data directly via the REST API (no wbdata library)
and stores it in worldbank.db as two tables: indicators and country_metadata.
"""
import requests
import sqlite3
import os
import time

DB_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), "worldbank.db")

INDICATORS = {
    "NY.GDP.MKTP.CD":    "gdp_current_usd",
    "NY.GDP.PCAP.CD":    "gdp_per_capita_usd",
    "NY.GDP.MKTP.KD.ZG": "gdp_growth_pct",
    "SP.POP.TOTL":        "population",
    "SH.XPD.CHEX.GD.ZS": "health_expenditure_pct_gdp",
    "SP.DYN.LE00.IN":     "life_expectancy",
    "SE.XPD.TOTL.GD.ZS": "education_expenditure_pct_gdp",
    "EN.ATM.CO2E.PC":     "co2_emissions_per_capita",
    "SL.UEM.TOTL.ZS":     "unemployment_pct",
    "SI.POV.GINI":        "gini_index",
}

BASE_URL = "https://api.worldbank.org/v2"


def fetch_indicator(wb_code: str, col_name: str) -> list[dict]:
    """Fetches all countries × all years for one indicator."""
    print(f"  Fetching {col_name} ({wb_code})...")
    rows = []
    page = 1
    while True:
        url = f"{BASE_URL}/country/all/indicator/{wb_code}?format=json&per_page=1000&page={page}&mrv=15"
        res = requests.get(url, timeout=30)
        res.raise_for_status()
        data = res.json()
        if len(data) < 2 or not data[1]:
            break
        for item in data[1]:
            rows.append({
                "country": item["countryiso3code"],
                "date":    item["date"],
                col_name:  item["value"],
            })
        meta = data[0]
        if page >= meta.get("pages", 1):
            break
        page += 1
        time.sleep(0.1)
    return rows


def fetch_country_metadata() -> list[dict]:
    """Fetches country metadata (region, income group, etc.)."""
    print("  Fetching country metadata...")
    url = f"{BASE_URL}/country?format=json&per_page=300"
    res = requests.get(url, timeout=30)
    res.raise_for_status()
    data = res.json()
    countries = data[1]
    meta = []
    for c in countries:
        if c.get("region", {}).get("id") not in ("NA", "", None):
            meta.append({
                "country_code": c["id"],
                "country_name": c["name"],
                "region":       c["region"]["value"],
                "income_group": c["incomeLevel"]["value"],
                "lending_type": c["lendingType"]["value"],
            })
    return meta


def load_data():
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()

    # ── indicators table ──────────────────────────────────────────────────────
    cur.execute("""
        CREATE TABLE IF NOT EXISTS indicators (
            country TEXT,
            date    TEXT,
            gdp_current_usd               REAL,
            gdp_per_capita_usd            REAL,
            gdp_growth_pct                REAL,
            population                    REAL,
            health_expenditure_pct_gdp    REAL,
            life_expectancy               REAL,
            education_expenditure_pct_gdp REAL,
            co2_emissions_per_capita      REAL,
            unemployment_pct              REAL,
            gini_index                    REAL,
            PRIMARY KEY (country, date)
        )
    """)
    conn.commit()

    # Fetch each indicator and upsert into the table
    for wb_code, col_name in INDICATORS.items():
        rows = fetch_indicator(wb_code, col_name)
        for row in rows:
            if not row["country"]:
                continue
            cur.execute(f"""
                INSERT INTO indicators (country, date, {col_name})
                VALUES (?, ?, ?)
                ON CONFLICT(country, date) DO UPDATE SET {col_name} = excluded.{col_name}
            """, (row["country"], row["date"], row[col_name]))
        conn.commit()
        print(f"    ✅ {col_name}: {len(rows):,} values")

    # ── country_metadata table ────────────────────────────────────────────────
    cur.execute("DROP TABLE IF EXISTS country_metadata")
    cur.execute("""
        CREATE TABLE country_metadata (
            country_code TEXT PRIMARY KEY,
            country_name TEXT,
            region       TEXT,
            income_group TEXT,
            lending_type TEXT
        )
    """)
    meta = fetch_country_metadata()
    cur.executemany(
        "INSERT OR REPLACE INTO country_metadata VALUES (?,?,?,?,?)",
        [(m["country_code"], m["country_name"], m["region"], m["income_group"], m["lending_type"]) for m in meta]
    )
    conn.commit()
    print(f"    ✅ country_metadata: {len(meta)} countries")

    # Verify
    cur.execute("SELECT COUNT(*) FROM indicators")
    n = cur.fetchone()[0]
    print(f"\n✅ Database ready: {n:,} rows in indicators, {len(meta)} countries in metadata")
    conn.close()


if __name__ == "__main__":
    print(f"Loading World Bank data into {DB_PATH} ...")
    load_data()
