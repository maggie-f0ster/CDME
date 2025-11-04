import pandas as pd
import plotly.express as px
import json
import numpy as np
import os
import requests

geojson_path = "ohio-counties-wgs84.json"

if not os.path.exists(geojson_path):
    print("Downloading Ohio GeoJSON...")
    url = "https://raw.githubusercontent.com/plotly/datasets/master/geojson-counties-fips.json"  
    response = requests.get(url)
    response.raise_for_status()  
    us_geojson = response.json()
    ohio_features = [f for f in us_geojson["features"] if f["properties"]["STATE"] == "39"]
    ohio_geojson = {"type": "FeatureCollection", "features": ohio_features}
    with open(geojson_path, "w", encoding="utf-8") as f:
        json.dump(ohio_geojson, f)
    print("Ohio GeoJSON saved.")
else:
    with open(geojson_path, encoding="utf-8") as f:
        ohio_geojson = json.load(f)

geojson = ohio_geojson

print("Loading Excel data...")
df = pd.read_excel(r"organizations - 2025-10-30T092120.807.xlsx", sheet_name="ohio county data", header=1)

df.columns = df.columns.str.strip()
df = df.rename(columns={"region": "County", "Count of region": "Value"})
df["County"] = df["County"].str.strip()
df["County"] = df["County"].str.replace(r"\s+County$", "", regex=True)

df = df[~df["County"].str.contains("total|all|grand", case=False, na=False)]
df = df[df["County"].notna() & (df["County"] != "")]

df["Value"] = pd.to_numeric(df["Value"], errors="coerce")
df = df.dropna(subset=["Value"])

print(f"Loaded {len(df)} counties with valid data")
print(df[["County", "Value"]].head(10))

all_counties_geo = {feat["properties"]["NAME"] for feat in geojson["features"]}
all_counties_df = pd.DataFrame({"County": list(all_counties_geo)})

df_full = pd.merge(all_counties_df, df[["County", "Value"]], on="County", how="left")

df_full["Value"] = df_full["Value"].fillna(0)

print(f"Expanded to {len(df_full)} counties (all Ohio)")

p95 = np.percentile(df_full["Value"], 95)
upper_limit = max(10, p95)  

fig = px.choropleth(
    df_full,
    geojson=geojson,
    locations="County",
    featureidkey="properties.NAME",
    color="Value",
    color_continuous_scale="Plasma",
    range_color=(0, upper_limit),
    title="Ohio County Heat Map"
)

fig.update_geos(fitbounds="locations", visible=False)
fig.update_layout(
    coloraxis_colorbar=dict(
        title="Value",
        len=0.75,
        thickness=20
    )
)
fig.write_html("map.html", auto_open=True)