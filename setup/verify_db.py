import sqlite3
import os

def verify_db():
    db_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), "worldbank.db")
    if not os.path.exists(db_path):
        print(f"Database not found at {db_path}")
        return False
        
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    total_rows = cur.execute("SELECT COUNT(*) FROM indicators").fetchone()[0]
    print(f"Total rows: {total_rows:,}")
    
    distinct_countries = cur.execute("SELECT COUNT(DISTINCT country) FROM indicators").fetchone()[0]
    print(f"Distinct countries: {distinct_countries}")
    
    min_year, max_year = cur.execute("SELECT MIN(date), MAX(date) FROM indicators").fetchone()
    print(f"Year range: {min_year} - {max_year}")
    
    metadata_rows = cur.execute("SELECT COUNT(*) FROM country_metadata").fetchone()[0]
    print(f"Metadata rows: {metadata_rows}")
    
    # Check null rates
    columns = [
        "gdp_current_usd", "gdp_per_capita_usd", "gdp_growth_pct", "population",
        "health_expenditure_pct_gdp", "life_expectancy", "education_expenditure_pct_gdp",
        "co2_emissions_per_capita", "unemployment_pct", "gini_index"
    ]
    
    valid_indicators = 0
    for col in columns:
        null_count = cur.execute(f"SELECT COUNT(*) FROM indicators WHERE {col} IS NULL").fetchone()[0]
        null_rate = null_count / total_rows
        if null_rate < 0.5:
            valid_indicators += 1
            
    print(f"Indicators with < 50% null rate: {valid_indicators} of 10")
    conn.close()
    
    # Assert requirements
    assert total_rows >= 5000, "Must have at least 5000 rows in indicators"
    assert distinct_countries >= 180, "Must have at least 180 distinct countries"
    assert int(max_year) - int(min_year) >= 20, "Must cover at least 20 years"
    assert metadata_rows >= 180, "Must have at least 180 rows in country_metadata"
    assert valid_indicators >= 7, "At least 7 indicators must have < 50% null rate"
    
    print("Database verification passed! ✅")
    return True

if __name__ == "__main__":
    verify_db()
