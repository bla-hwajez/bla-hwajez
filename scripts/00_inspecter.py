import geopandas as gpd

for nom in ["regions", "provinces"]:
    gdf = gpd.read_file(f"data/ref/{nom}_brut.geojson")
    gdf = gdf[gdf.geometry.type.isin(["Polygon", "MultiPolygon"])]
    print("=====", nom, "=====")
    print("Polygones :", len(gdf))
    print("Colonnes :", [c for c in gdf.columns if c.startswith("name") or c in ("admin_level", "ISO3166-2")])
    for c in ("name:fr", "name", "name:en"):
        if c in gdf.columns:
            print(c, ":", sorted(gdf[c].dropna().unique()))
            break